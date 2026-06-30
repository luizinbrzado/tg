import https from 'node:https';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { logger } from '../logger';

const URLSCAN_HOST = 'urlscan.io';
const URLSCAN_SCORE_MAX = 20;
const URLSCAN_TTL_HOURS = 48;
const REQUEST_TIMEOUT_MS = 10_000;

export interface UrlscanResult {
  score: number;
  status: 'ok' | 'not_found' | 'unavailable';
  rawScore: number;
  malicious: boolean;
  tags: string[];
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
    return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [] };
  }

  const cached = await getCached(url);
  if (cached) return cached;

  try {
    const query = encodeURIComponent(`page.url:"${url}"`);
    type SearchResponse = {
      statusCode?: number;
      results?: { verdicts?: { overall?: { score: number; malicious: boolean; tags: string[] } } }[];
    };
    const data = (await urlscanGet(
      `/api/v1/search/?q=${query}&size=1&sort=date:desc`,
      env.urlscanApiKey,
    )) as SearchResponse;

    if (data.statusCode === 429) {
      logger.warn({ url }, 'urlscan: rate limit atingido');
      return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [] };
    }

    const latest = data.results?.[0];
    if (!latest) {
      const result: UrlscanResult = { score: 0, status: 'not_found', rawScore: 0, malicious: false, tags: [] };
      await setCache(url, result);
      return result;
    }

    const verdict = latest.verdicts?.overall;
    const rawScore = verdict?.score ?? 0;
    const result: UrlscanResult = {
      score: mapScore(rawScore),
      status: 'ok',
      rawScore,
      malicious: verdict?.malicious ?? false,
      tags: verdict?.tags ?? [],
    };

    await setCache(url, result);
    if (result.malicious) {
      logger.warn({ url, rawScore, tags: result.tags }, 'urlscan: URL maliciosa detectada');
    }
    return result;
  } catch (err) {
    logger.error({ url, err }, 'Erro na API do urlscan');
    return { score: 0, status: 'unavailable', rawScore: 0, malicious: false, tags: [] };
  }
}
