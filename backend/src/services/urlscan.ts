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
}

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

function mapScore(rawScore: number): number {
  // rawScore: -100 (benigno) a 100 (malicioso) → 0-20
  if (rawScore <= 0) return 0;
  return Math.min(URLSCAN_SCORE_MAX, Math.round((rawScore / 100) * URLSCAN_SCORE_MAX));
}

export async function analyzeWithUrlscan(url: string): Promise<UrlscanResult> {
  if (!env.urlscanApiKey) {
    return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [], screenshotUrl: null };
  }

  const cached = await getCached(url);
  if (cached) return cached;

  try {
    // free tier: page.url com exact match e sort customizado sao restritos ao plano pago.
    // Estrategia: search por page.domain para achar o scan mais recente,
    // depois retrieve do resultado completo para obter os verdicts.
    const domain = new URL(url).hostname;
    const query = encodeURIComponent(`page.domain:${domain}`);

    type SearchResponse = {
      statusCode?: number;
      results?: { _id: string; result: string; screenshot?: string }[];
    };
    type ResultResponse = {
      verdicts?: { overall?: { score: number; malicious: boolean; tags: string[] } };
    };

    const searchData = (await urlscanGet(
      `/api/v1/search/?q=${query}&size=1`,
      env.urlscanApiKey,
    )) as SearchResponse;

    if (searchData.statusCode === 429) {
      logger.warn({ url }, 'urlscan: rate limit atingido');
      return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [], screenshotUrl: null };
    }

    const latest = searchData.results?.[0];
    if (!latest) {
      const result: UrlscanResult = { score: 0, status: 'not_found', rawScore: 0, malicious: false, tags: [], screenshotUrl: null };
      await setCache(url, result);
      return result;
    }

    // screenshot disponível diretamente no search result (sem chamada extra)
    const screenshotUrl = latest.screenshot ?? null;

    // busca o resultado completo para obter verdicts
    const resultData = (await urlscanGet(
      `/api/v1/result/${latest._id}/`,
      env.urlscanApiKey,
    )) as ResultResponse;

    const verdict = resultData.verdicts?.overall;
    const rawScore = verdict?.score ?? 0;
    const result: UrlscanResult = {
      score: mapScore(rawScore),
      status: 'ok',
      rawScore,
      malicious: verdict?.malicious ?? false,
      tags: verdict?.tags ?? [],
      screenshotUrl,
    };

    await setCache(url, result);
    if (result.malicious) {
      logger.warn({ url, rawScore, tags: result.tags }, 'urlscan: URL maliciosa detectada');
    }
    return result;
  } catch (err) {
    logger.error({ url, err }, 'Erro na API do urlscan');
    return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [], screenshotUrl: null };
  }
}
