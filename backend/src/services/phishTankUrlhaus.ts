import https from 'node:https';
import { pool } from '../db/pool';
import { logger } from '../logger';

export const PHISH_URLHAUS_SCORE_MAX = 15;
const TTL_HOURS_PHISHTANK = 6;
const TTL_HOURS_URLHAUS = 2;
const REQUEST_TIMEOUT_MS = 10_000;

// PhishTank anônimo: limite conservador de 1 req/20s para não ser bloqueado
const PHISHTANK_MIN_INTERVAL_MS = 20_000;
let lastPhishTankRequestAt = 0;

async function phishTankRateLimit(): Promise<void> {
  const elapsed = Date.now() - lastPhishTankRequestAt;
  if (elapsed < PHISHTANK_MIN_INTERVAL_MS) {
    await new Promise((r) => setTimeout(r, PHISHTANK_MIN_INTERVAL_MS - elapsed));
  }
  lastPhishTankRequestAt = Date.now();
}

export function _resetPhishTankRateLimitForTests(): void {
  lastPhishTankRequestAt = 0;
}

export interface PhishUrlhausResult {
  score: number;
  status: 'ok' | 'unavailable';
  phishTankFound: boolean;
  urlhausStatus: string | null;
}

// ── cache ────────────────────────────────────────────────────────────────────

async function getCached(fonte: string, url: string) {
  const r = await pool.query<{ resposta: PhishUrlhausResult }>(
    `SELECT resposta FROM cache_externo
     WHERE fonte = $1 AND chave_consulta = $2 AND expira_em > now()`,
    [fonte, url],
  );
  return r.rows[0]?.resposta ?? null;
}

async function setCache(fonte: string, url: string, ttlHours: number, data: unknown): Promise<void> {
  await pool.query(
    `INSERT INTO cache_externo (fonte, chave_consulta, resposta, expira_em)
     VALUES ($1, $2, $3, now() + interval '${ttlHours} hours')
     ON CONFLICT (fonte, chave_consulta)
     DO UPDATE SET resposta = EXCLUDED.resposta, expira_em = EXCLUDED.expira_em`,
    [fonte, url, JSON.stringify(data)],
  );
}

// ── PhishTank ─────────────────────────────────────────────────────────────────

async function checkPhishTank(url: string): Promise<boolean> {
  await phishTankRateLimit();
  return new Promise((resolve) => {
    const body = `url=${encodeURIComponent(url)}&format=json`;
    const req = https.request(
      {
        hostname: 'checkurl.phishtank.com',
        path: '/checkurl/',
        method: 'POST',
        headers: {
          'content-type': 'application/x-www-form-urlencoded',
          'content-length': Buffer.byteLength(body),
          'user-agent': 'phishtank/lupa-tg',
        },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          try {
            const data = JSON.parse(raw) as { results?: { in_database: boolean; verified: string } };
            resolve(data.results?.in_database === true && data.results.verified === 'yes');
          } catch {
            resolve(false);
          }
        });
        res.on('error', () => resolve(false));
      },
    );
    req.on('timeout', () => { req.destroy(); resolve(false); });
    req.on('error', () => resolve(false));
    req.write(body);
    req.end();
  });
}

// ── URLhaus ───────────────────────────────────────────────────────────────────

async function checkUrlhaus(url: string): Promise<string | null> {
  return new Promise((resolve) => {
    const body = `url=${encodeURIComponent(url)}`;
    const req = https.request(
      {
        hostname: 'urlhaus-api.abuse.ch',
        path: '/v1/url/',
        method: 'POST',
        headers: {
          'content-type': 'application/x-www-form-urlencoded',
          'content-length': Buffer.byteLength(body),
        },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          try {
            const data = JSON.parse(raw) as { query_status: string };
            resolve(data.query_status ?? null);
          } catch {
            resolve(null);
          }
        });
        res.on('error', () => resolve(null));
      },
    );
    req.on('timeout', () => { req.destroy(); resolve(null); });
    req.on('error', () => resolve(null));
    req.write(body);
    req.end();
  });
}

function calcScore(phishFound: boolean, urlhausStatus: string | null): number {
  if (phishFound) return PHISH_URLHAUS_SCORE_MAX;               // PhishTank verificado: max
  if (urlhausStatus === 'is_online') return 12;   // URLhaus ativo: alto
  if (urlhausStatus === 'is_offline') return 5;   // URLhaus inativo: registrado mas tirado do ar
  return 0;
}

// ── entry point ───────────────────────────────────────────────────────────────

export async function analyzeWithPhishTankUrlhaus(url: string): Promise<PhishUrlhausResult> {
  const cacheKey = `phishtank_urlhaus:${url}`;

  const cached = await getCached('phishtank_urlhaus', cacheKey);
  if (cached) return cached;

  try {
    const [phishFound, urlhausStatus] = await Promise.all([
      checkPhishTank(url),
      checkUrlhaus(url),
    ]);

    const result: PhishUrlhausResult = {
      score: calcScore(phishFound, urlhausStatus),
      status: 'ok',
      phishTankFound: phishFound,
      urlhausStatus,
    };

    const ttl = phishFound ? TTL_HOURS_PHISHTANK : TTL_HOURS_URLHAUS;
    await setCache('phishtank_urlhaus', cacheKey, ttl, result);

    if (result.score > 0) {
      logger.warn({ url, phishFound, urlhausStatus, score: result.score }, 'PhishTank/URLhaus: ameaca detectada');
    }
    return result;
  } catch (err) {
    logger.error({ url, err }, 'Erro em PhishTank/URLhaus');
    return { score: 0, status: 'unavailable', phishTankFound: false, urlhausStatus: null };
  }
}
