import https from 'node:https';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { logger } from '../logger';

const URLSCAN_HOST = 'urlscan.io';
export const URLSCAN_SCORE_MAX = 20;
const URLSCAN_TTL_HOURS = 48;
const REQUEST_TIMEOUT_MS = 10_000;

export interface UrlscanResult {
  score: number;
  status: 'ok' | 'not_found' | 'unavailable';
  rawScore: number;
  malicious: boolean;
  tags: string[];
  screenshotUrl: string | null;
  // De onde veio o veredito: scan já existente (busca) ou scan novo que o Lupa submeteu.
  origem?: 'busca' | 'submissao';
}

const EMPTY: Omit<UrlscanResult, 'status'> = { score: 0, rawScore: 0, malicious: false, tags: [], screenshotUrl: null };

async function getCached(url: string): Promise<UrlscanResult | null> {
  const r = await pool.query<{ resposta: UrlscanResult }>(
    `SELECT resposta FROM cache_externo
     WHERE fonte = 'urlscan' AND chave_consulta = $1 AND expira_em > now()`,
    [url],
  );
  return r.rows[0]?.resposta ?? null;
}

async function setCache(url: string, data: UrlscanResult): Promise<void> {
  await pool.query(
    `INSERT INTO cache_externo (fonte, chave_consulta, resposta, expira_em)
     VALUES ('urlscan', $1, $2, now() + interval '${URLSCAN_TTL_HOURS} hours')
     ON CONFLICT (fonte, chave_consulta)
     DO UPDATE SET resposta = EXCLUDED.resposta, expira_em = EXCLUDED.expira_em`,
    [url, JSON.stringify(data)],
  );
}

function urlscanGet(path: string, apiKey: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const req = https.get(
      {
        hostname: URLSCAN_HOST,
        path,
        headers: { 'API-Key': apiKey, 'Content-Type': 'application/json' },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          if (res.statusCode === 404 || res.statusCode === 429) {
            resolve({ statusCode: res.statusCode });
            return;
          }
          if (res.statusCode !== 200) {
            reject(new Error(`urlscan erro ${res.statusCode}`));
            return;
          }
          try { resolve(JSON.parse(raw)); } catch { reject(new Error('urlscan resposta invalida')); }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout urlscan')); });
    req.on('error', reject);
  });
}

// POST /api/v1/scan/ — devolve o status HTTP e o corpo (JSON) sem lançar para 4xx, para tratar caso a caso.
function urlscanPost(path: string, apiKey: string, payload: unknown): Promise<{ statusCode: number; body: Record<string, unknown> }> {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify(payload);
    const req = https.request(
      {
        hostname: URLSCAN_HOST,
        path,
        method: 'POST',
        headers: {
          'API-Key': apiKey,
          'Content-Type': 'application/json',
          'Content-Length': Buffer.byteLength(data),
        },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          let body: Record<string, unknown> = {};
          try { body = JSON.parse(raw); } catch { /* corpo não-JSON */ }
          resolve({ statusCode: res.statusCode ?? 0, body });
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout urlscan (submit)')); });
    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

function mapScore(rawScore: number): number {
  // rawScore: -100 (benigno) a 100 (malicioso) → 0-20
  if (rawScore <= 0) return 0;
  return Math.min(URLSCAN_SCORE_MAX, Math.round((rawScore / 100) * URLSCAN_SCORE_MAX));
}

type ResultResponse = {
  statusCode?: number;
  verdicts?: { overall?: { score: number; malicious: boolean; tags: string[] } };
};

function buildResult(data: ResultResponse, screenshotUrl: string | null, origem: 'busca' | 'submissao'): UrlscanResult {
  const verdict = data.verdicts?.overall;
  const rawScore = verdict?.score ?? 0;
  return {
    score: mapScore(rawScore),
    status: 'ok',
    rawScore,
    malicious: verdict?.malicious ?? false,
    tags: verdict?.tags ?? [],
    screenshotUrl,
    origem,
  };
}

/**
 * Submete a URL ao urlscan (scan em sandbox, como descreve a seção 3.1 do PTG) e aguarda o veredito.
 * O urlscan processa em ~10-30 s: espera inicial, depois polling até o prazo (env.urlscanScanTimeoutMs).
 * Retorna null se não conseguiu (limite de requisições, URL recusada ou prazo estourado).
 */
async function submitAndWait(url: string): Promise<UrlscanResult | null> {
  const post = await urlscanPost('/api/v1/scan/', env.urlscanApiKey, { url, visibility: env.urlscanVisibility });

  if (post.statusCode === 429) {
    logger.warn({ url }, 'urlscan: limite de submissoes atingido');
    return null;
  }
  const uuid = typeof post.body.uuid === 'string' ? post.body.uuid : null;
  if (post.statusCode !== 200 || !uuid) {
    // 400 costuma significar URL/host recusado pelo urlscan; 401/403 chave sem permissão de scan.
    logger.warn({ url, statusCode: post.statusCode, message: post.body.message }, 'urlscan: submissao recusada');
    return null;
  }

  const deadline = Date.now() + env.urlscanScanTimeoutMs;
  await sleep(env.urlscanFirstWaitMs);
  while (Date.now() < deadline) {
    const res = (await urlscanGet(`/api/v1/result/${uuid}/`, env.urlscanApiKey)) as ResultResponse;
    if (res.statusCode === 429) return null;
    if (res.statusCode !== 404) {
      return buildResult(res, `https://urlscan.io/screenshots/${uuid}.png`, 'submissao');
    }
    await sleep(env.urlscanPollMs);
  }
  logger.warn({ url, uuid }, 'urlscan: prazo esgotado aguardando o scan');
  return null;
}

function isFresh(taskTime: string | undefined): boolean {
  if (!taskTime) return true; // sem data para julgar: aceita o resultado
  const t = Date.parse(taskTime);
  if (Number.isNaN(t)) return true;
  return Date.now() - t <= env.urlscanMaxAgeDays * 86_400_000;
}

export async function analyzeWithUrlscan(url: string): Promise<UrlscanResult> {
  if (!env.urlscanApiKey) {
    return { ...EMPTY, status: 'unavailable' };
  }

  const cached = await getCached(url);
  if (cached) return cached;

  try {
    // free tier: page.url com exact match e sort customizado sao restritos ao plano pago.
    // Estrategia: search por page.domain para achar o scan mais recente; se existir e for recente,
    // reaproveita (rápido e sem gastar cota). Caso contrário, submete a URL e espera o veredito.
    const domain = new URL(url).hostname;
    const query = encodeURIComponent(`page.domain:${domain}`);

    type SearchResponse = {
      statusCode?: number;
      results?: { _id: string; result: string; screenshot?: string; task?: { time?: string } }[];
    };

    const searchData = (await urlscanGet(
      `/api/v1/search/?q=${query}&size=1`,
      env.urlscanApiKey,
    )) as SearchResponse;

    if (searchData.statusCode === 429) {
      logger.warn({ url }, 'urlscan: rate limit atingido');
      return { ...EMPTY, status: 'unavailable' };
    }

    const latest = searchData.results?.[0];

    // 1) scan existente e recente → reaproveita
    if (latest && isFresh(latest.task?.time)) {
      return await fromExistingScan(url, latest._id, latest.screenshot ?? null);
    }

    // 2) sem scan recente → submete (se habilitado)
    if (env.urlscanSubmit) {
      const submitted = await submitAndWait(url);
      if (submitted) {
        await setCache(url, submitted);
        if (submitted.malicious) {
          logger.warn({ url, rawScore: submitted.rawScore, tags: submitted.tags }, 'urlscan: URL maliciosa detectada (scan novo)');
        }
        return submitted;
      }
      // submissão falhou: se havia um scan antigo, usa-o em vez de ficar sem sinal
      if (latest) return await fromExistingScan(url, latest._id, latest.screenshot ?? null);
      return { ...EMPTY, status: 'unavailable' };
    }

    // 3) submissão desabilitada
    if (latest) return await fromExistingScan(url, latest._id, latest.screenshot ?? null);
    const notFound: UrlscanResult = { ...EMPTY, status: 'not_found' };
    await setCache(url, notFound);
    return notFound;
  } catch (err) {
    logger.error({ url, err }, 'Erro na API do urlscan');
    return { ...EMPTY, status: 'unavailable' };
  }
}

async function fromExistingScan(url: string, uuid: string, screenshotUrl: string | null): Promise<UrlscanResult> {
  const resultData = (await urlscanGet(`/api/v1/result/${uuid}/`, env.urlscanApiKey)) as ResultResponse;
  const result = buildResult(resultData, screenshotUrl, 'busca');
  await setCache(url, result);
  if (result.malicious) {
    logger.warn({ url, rawScore: result.rawScore, tags: result.tags }, 'urlscan: URL maliciosa detectada');
  }
  return result;
}
