import https from 'node:https';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { logger } from '../logger';

const GSB_HOST = 'safebrowsing.googleapis.com';
export const GSB_SCORE_MAX = 20;
const GSB_TTL_HOURS = 1;
const REQUEST_TIMEOUT_MS = 10_000;

export interface GsbResult {
  score: number;
  status: 'ok' | 'unavailable';
  threats: string[];
}

async function getCached(url: string): Promise<GsbResult | null> {
  const r = await pool.query<{ resposta: GsbResult }>(
    `SELECT resposta FROM cache_externo
     WHERE fonte = 'safe_browsing' AND chave_consulta = $1 AND expira_em > now()`,
    [url],
  );
  return r.rows[0]?.resposta ?? null;
}

async function setCache(url: string, data: GsbResult): Promise<void> {
  await pool.query(
    `INSERT INTO cache_externo (fonte, chave_consulta, resposta, expira_em)
     VALUES ('safe_browsing', $1, $2, now() + interval '${GSB_TTL_HOURS} hours')
     ON CONFLICT (fonte, chave_consulta)
     DO UPDATE SET resposta = EXCLUDED.resposta, expira_em = EXCLUDED.expira_em`,
    [url, JSON.stringify(data)],
  );
}

function gsbPost(apiKey: string, body: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const path = `/v4/threatMatches:find?key=${apiKey}`;
    const req = https.request(
      {
        hostname: GSB_HOST,
        path,
        method: 'POST',
        headers: { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body) },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = '';
        res.on('data', (c: Buffer) => (raw += c.toString()));
        res.on('end', () => {
          if (res.statusCode !== 200) {
            reject(new Error(`Safe Browsing erro ${res.statusCode}`));
            return;
          }
          try { resolve(JSON.parse(raw)); } catch { reject(new Error('GSB resposta invalida')); }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout Safe Browsing')); });
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}

export async function analyzeWithSafeBrowsing(url: string): Promise<GsbResult> {
  if (!env.googleSafeBrowsingApiKey) {
    return { score: 0, status: 'unavailable', threats: [] };
  }

  const cached = await getCached(url);
  if (cached) return cached;

  try {
    const body = JSON.stringify({
      client: { clientId: 'lupa-tg', clientVersion: '1.0' },
      threatInfo: {
        threatTypes: ['MALWARE', 'SOCIAL_ENGINEERING', 'UNWANTED_SOFTWARE', 'POTENTIALLY_HARMFUL_APPLICATION'],
        platformTypes: ['ANY_PLATFORM'],
        threatEntryTypes: ['URL'],
        threatEntries: [{ url }],
      },
    });

    type GsbResponse = { matches?: { threatType: string }[] };
    const data = (await gsbPost(env.googleSafeBrowsingApiKey, body)) as GsbResponse;
    const threats = (data.matches ?? []).map((m) => m.threatType);

    // GSB é binário: qualquer ameaça encontrada → pontuação máxima
    const result: GsbResult = {
      score: threats.length > 0 ? GSB_SCORE_MAX : 0,
      status: 'ok',
      threats,
    };

    await setCache(url, result);
    if (threats.length > 0) {
      logger.warn({ url, threats }, 'Safe Browsing: ameaca detectada');
    }
    return result;
  } catch (err) {
    logger.error({ url, err }, 'Erro na API do Safe Browsing');
    return { score: 0, status: 'unavailable', threats: [] };
  }
}
