import https from 'node:https';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { logger } from '../logger';

const VT_API_BASE = 'www.virustotal.com';
const VT_TTL_HOURS = 24;
export const VT_SCORE_MAX = 25;
const REQUEST_TIMEOUT_MS = 15_000;

// 4 req/min = 1 req a cada 15s; serializado dentro do processo do worker
const VT_MIN_INTERVAL_MS = 15_000;
let lastVtRequestAt = 0;

export function _resetRateLimitForTests(): void {
  lastVtRequestAt = 0;
}

export interface VtResult {
  score: number;          // 0-25
  status: 'ok' | 'unavailable' | 'not_found';
  malicious: number;
  suspicious: number;
  total: number;
}

// ── cache helpers ────────────────────────────────────────────────────────────

async function getCached(url: string): Promise<VtResult | null> {
  const result = await pool.query<{ resposta: VtResult }>(
    `SELECT resposta FROM cache_externo
     WHERE fonte = 'virustotal' AND chave_consulta = $1 AND expira_em > now()`,
    [url],
  );
  return result.rows[0]?.resposta ?? null;
}

async function setCache(url: string, data: VtResult): Promise<void> {
  await pool.query(
    `INSERT INTO cache_externo (fonte, chave_consulta, resposta, expira_em)
     VALUES ('virustotal', $1, $2, now() + interval '${VT_TTL_HOURS} hours')
     ON CONFLICT (fonte, chave_consulta)
     DO UPDATE SET resposta = EXCLUDED.resposta, expira_em = EXCLUDED.expira_em`,
    [url, JSON.stringify(data)],
  );
}

// ── HTTP helpers ─────────────────────────────────────────────────────────────

function vtGet(path: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const req = https.get(
      {
        hostname: VT_API_BASE,
        path,
        headers: { 'x-apikey': env.virusTotalApiKey },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          if (res.statusCode === 404) {
            resolve(null); // URL nunca analisada pelo VT
            return;
          }
          if (res.statusCode !== 200) {
            reject(new Error(`VT API erro ${res.statusCode}: ${raw.slice(0, 200)}`));
            return;
          }
          try {
            resolve(JSON.parse(raw));
          } catch {
            reject(new Error('VT resposta nao e JSON valido'));
          }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout na API do VirusTotal')); });
    req.on('error', reject);
  });
}

function vtPost(path: string, body: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: VT_API_BASE,
        path,
        method: 'POST',
        headers: {
          'x-apikey': env.virusTotalApiKey,
          'content-type': 'application/x-www-form-urlencoded',
          'content-length': Buffer.byteLength(body),
        },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          if (res.statusCode !== 200) {
            reject(new Error(`VT POST erro ${res.statusCode}: ${raw.slice(0, 200)}`));
            return;
          }
          try { resolve(JSON.parse(raw)); } catch { reject(new Error('VT POST resposta invalida')); }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout no submit VT')); });
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}

// ── rate limiting ─────────────────────────────────────────────────────────────

async function waitForRateLimit(): Promise<void> {
  const elapsed = Date.now() - lastVtRequestAt;
  if (elapsed < VT_MIN_INTERVAL_MS) {
    await new Promise((r) => setTimeout(r, VT_MIN_INTERVAL_MS - elapsed));
  }
  lastVtRequestAt = Date.now();
}

// ── scoring ───────────────────────────────────────────────────────────────────

interface VtStats {
  malicious: number;
  suspicious: number;
  undetected: number;
  harmless: number;
  timeout: number;
}

function calcScore(stats: VtStats): number {
  const total = stats.malicious + stats.suspicious + stats.undetected + stats.harmless + stats.timeout;
  if (total === 0) return 0;
  // malicious conta inteiro; suspicious conta metade (confirmacao parcial)
  const weighted = stats.malicious + stats.suspicious * 0.5;
  return Math.min(VT_SCORE_MAX, Math.round((weighted / total) * VT_SCORE_MAX));
}

// ── ID de URL para VT ─────────────────────────────────────────────────────────

function urlId(url: string): string {
  // VT usa base64url sem padding da URL
  return Buffer.from(url).toString('base64url').replace(/=+$/, '');
}

// ── entry point ───────────────────────────────────────────────────────────────

export async function analyzeWithVirusTotal(url: string): Promise<VtResult> {
  if (!env.virusTotalApiKey) {
    logger.warn('VIRUSTOTAL_API_KEY nao configurada; fonte marcada como indisponivel');
    return { score: 0, status: 'unavailable', malicious: 0, suspicious: 0, total: 0 };
  }

  const cached = await getCached(url);
  if (cached) {
    logger.debug({ url }, 'VT cache hit');
    return cached;
  }

  await waitForRateLimit();

  try {
    // tenta pegar resultado ja existente no VT
    type VtResponse = { data: { attributes: { last_analysis_stats: VtStats } } } | null;
    let vtData = (await vtGet(`/api/v3/urls/${urlId(url)}`)) as VtResponse;

    if (!vtData) {
      // URL nunca vista pelo VT: submete para analise
      logger.debug({ url }, 'VT: URL nao encontrada, submetendo para analise');
      await waitForRateLimit();
      const submission = (await vtPost('/api/v3/urls', `url=${encodeURIComponent(url)}`)) as {
        data: { id: string };
      };

      // aguarda resultado (VT pode levar alguns segundos; tentamos uma vez apos 5s)
      await new Promise((r) => setTimeout(r, 5_000));
      await waitForRateLimit();
      vtData = (await vtGet(`/api/v3/analyses/${submission.data.id}`)) as VtResponse;
    }

    if (!vtData) {
      const result: VtResult = { score: 0, status: 'not_found', malicious: 0, suspicious: 0, total: 0 };
      await setCache(url, result);
      return result;
    }

    const stats = vtData.data.attributes.last_analysis_stats;
    const total = stats.malicious + stats.suspicious + stats.undetected + stats.harmless + stats.timeout;
    const result: VtResult = {
      score: calcScore(stats),
      status: 'ok',
      malicious: stats.malicious,
      suspicious: stats.suspicious,
      total,
    };

    await setCache(url, result);
    logger.info({ url, score: result.score, malicious: result.malicious, total }, 'VT analise concluida');
    return result;

  } catch (err) {
    logger.error({ url, err }, 'Erro na API do VirusTotal; fonte marcada como indisponivel');
    return { score: 0, status: 'unavailable', malicious: 0, suspicious: 0, total: 0 };
  }
}
