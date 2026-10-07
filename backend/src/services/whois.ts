import * as tls from 'tls';
import whoiser from 'whoiser';
import { pool } from '../db/pool';
import { logger } from '../logger';

export const WHOIS_SCORE_MAX = 10;
const WHOIS_TTL_HOURS = 24;

export interface WhoisResult {
  score: number;
  status: 'ok' | 'unavailable';
  domainAgeDays: number | null;
  createdAt: string | null;
  sslValid: boolean | null;
  country: string | null;
}

// Países com alta incidência de hospedagem de phishing
const HIGH_RISK_COUNTRIES = new Set(['RU', 'CN', 'NG', 'UA', 'KP', 'IR']);

async function getCached(domain: string): Promise<WhoisResult | null> {
  const r = await pool.query<{ resposta: WhoisResult }>(
    `SELECT resposta FROM cache_externo
     WHERE fonte = 'whois' AND chave_consulta = $1 AND expira_em > now()`,
    [domain],
  );
  return r.rows[0]?.resposta ?? null;
}

async function setCache(domain: string, data: WhoisResult): Promise<void> {
  await pool.query(
    `INSERT INTO cache_externo (fonte, chave_consulta, resposta, expira_em)
     VALUES ('whois', $1, $2, now() + interval '${WHOIS_TTL_HOURS} hours')
     ON CONFLICT (fonte, chave_consulta)
     DO UPDATE SET resposta = EXCLUDED.resposta, expira_em = EXCLUDED.expira_em`,
    [domain, JSON.stringify(data)],
  );
}

function parseCreatedDate(raw: unknown): Date | null {
  if (typeof raw === 'string' && raw.trim()) {
    const d = new Date(raw.trim());
    return isNaN(d.getTime()) ? null : d;
  }
  if (Array.isArray(raw) && raw.length > 0) {
    const d = new Date(String(raw[0]));
    return isNaN(d.getTime()) ? null : d;
  }
  return null;
}

function extractCountry(data: Record<string, unknown>): string | null {
  const COUNTRY_FIELDS = ['Registrant Country', 'country', 'Country', 'Registrant-Country'];
  for (const registrar of Object.values(data)) {
    const reg = registrar as Record<string, unknown>;
    for (const field of COUNTRY_FIELDS) {
      const val = reg[field];
      if (typeof val === 'string' && val.trim().length >= 2) {
        return val.trim().toUpperCase().slice(0, 2);
      }
    }
  }
  return null;
}

async function checkSsl(hostname: string): Promise<boolean> {
  return new Promise((resolve) => {
    const socket = tls.connect(
      { host: hostname, port: 443, timeout: 5_000, rejectUnauthorized: false },
      () => {
        const valid = socket.authorized;
        socket.destroy();
        resolve(valid);
      },
    );
    socket.on('error', () => resolve(false));
    socket.setTimeout(5_000, () => { socket.destroy(); resolve(false); });
  });
}

function calcScore(
  ageDays: number | null,
  isHttps: boolean,
  sslValid: boolean | null,
  country: string | null,
): number {
  let score = 0;

  // Idade do domínio — domínios novos são suspeitos (max 6 pts)
  if (ageDays !== null) {
    if (ageDays < 7)       score += 6;
    else if (ageDays < 30) score += 4;
    else if (ageDays < 90) score += 2;
  }

  // Validade do certificado SSL (max 3 pts)
  if (!isHttps) {
    score += 2; // sem HTTPS
  } else if (sslValid === false) {
    score += 3; // HTTPS com certificado inválido ou expirado
  }

  // País de hospedagem de alto risco (max 2 pts)
  if (country && HIGH_RISK_COUNTRIES.has(country)) {
    score += 2;
  }

  return Math.min(WHOIS_SCORE_MAX, score);
}

export async function analyzeWithWhois(domain: string, url?: string): Promise<WhoisResult> {
  const cached = await getCached(domain);
  if (cached) return cached;

  const isHttps = url ? url.startsWith('https') : true;

  try {
    const [whoisData, sslValid] = await Promise.all([
      whoiser(domain, { follow: 1, timeout: 10_000 }),
      isHttps ? checkSsl(domain) : Promise.resolve<boolean | null>(null),
    ]);

    let createdDate: Date | null = null;
    for (const registrar of Object.values(whoisData)) {
      const raw = (registrar as Record<string, unknown>)['Created Date']
        ?? (registrar as Record<string, unknown>)['Creation Date']
        ?? (registrar as Record<string, unknown>)['created'];
      createdDate = parseCreatedDate(raw);
      if (createdDate) break;
    }

    const ageDays = createdDate
      ? Math.floor((Date.now() - createdDate.getTime()) / 86_400_000)
      : null;

    const country = extractCountry(whoisData as Record<string, unknown>);

    const result: WhoisResult = {
      score: calcScore(ageDays, isHttps, sslValid, country),
      status: 'ok',
      domainAgeDays: ageDays,
      createdAt: createdDate?.toISOString() ?? null,
      sslValid,
      country,
    };

    await setCache(domain, result);
    if (result.score > 0) {
      logger.warn({ domain, ageDays, sslValid, country, score: result.score }, 'WHOIS: sinal detectado');
    }
    return result;
  } catch (err) {
    logger.error({ domain, err }, 'Erro no WHOIS');
    return { score: 0, status: 'unavailable', domainAgeDays: null, createdAt: null, sslValid: null, country: null };
  }
}
