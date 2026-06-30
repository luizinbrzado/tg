import whoiser from 'whoiser';
import { pool } from '../db/pool';
import { logger } from '../logger';

const WHOIS_SCORE_MAX = 10;
const WHOIS_TTL_HOURS = 24;

export interface WhoisResult {
  score: number;
  status: 'ok' | 'unavailable';
  domainAgeDays: number | null;
  createdAt: string | null;
}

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

function calcScore(ageDays: number): number {
  // Domínios muito novos são suspeitos: registradores de phishing frequentemente
  // criam domínios dias antes do ataque
  if (ageDays < 7) return WHOIS_SCORE_MAX;
  if (ageDays < 30) return 7;
  if (ageDays < 90) return 3;
  return 0;
}

export async function analyzeWithWhois(domain: string): Promise<WhoisResult> {
  const cached = await getCached(domain);
  if (cached) return cached;

  try {
    const data = await whoiser(domain, { follow: 1, timeout: 10_000 });

    // whoiser retorna objeto com múltiplos registradores; pega o primeiro com Created Date
    let createdDate: Date | null = null;
    for (const registrar of Object.values(data)) {
      const raw = (registrar as Record<string, unknown>)['Created Date']
        ?? (registrar as Record<string, unknown>)['Creation Date']
        ?? (registrar as Record<string, unknown>)['created'];
      createdDate = parseCreatedDate(raw);
      if (createdDate) break;
    }

    if (!createdDate) {
      const result: WhoisResult = { score: 0, status: 'ok', domainAgeDays: null, createdAt: null };
      await setCache(domain, result);
      return result;
    }

    const ageDays = Math.floor((Date.now() - createdDate.getTime()) / 86_400_000);
    const result: WhoisResult = {
      score: calcScore(ageDays),
      status: 'ok',
      domainAgeDays: ageDays,
      createdAt: createdDate.toISOString(),
    };

    await setCache(domain, result);
    if (result.score > 0) {
      logger.warn({ domain, ageDays, score: result.score }, 'WHOIS: dominio muito novo');
    }
    return result;
  } catch (err) {
    logger.error({ domain, err }, 'Erro no WHOIS');
    return { score: 0, status: 'unavailable', domainAgeDays: null, createdAt: null };
  }
}
