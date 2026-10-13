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
  // true = certificado confiável OU cadeia incompleta (não penalizada); false = expirado, autoassinado, nome divergente
  // ou não confiável; null = não foi possível medir (tempo esgotado, erro de conexão) ou sem HTTPS
  sslValid: boolean | null;
  sslMotivo?: SslMotivo | null;
  country: string | null;
}

export type SslMotivo =
  | 'ok' | 'cadeia_incompleta' | 'expirado' | 'autoassinado' | 'nome_divergente' | 'nao_confiavel'
  | 'tempo_esgotado' | 'erro_conexao';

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

// O Node valida a cadeia só com as autoridades raiz embarcadas e NÃO baixa o certificado intermediário que falta (AIA), ao
// contrário dos navegadores. Cadeia incompleta é um defeito de configuração comum em sites legítimos, então não é penalizada;
// expirado, autoassinado e nome divergente são. Tempo esgotado e erro de conexão não dizem nada sobre o certificado (sem pontos).
// Ver docs/limitacoes-ssl-e-p95.md.
export function classifySslError(code: string | null | undefined): SslMotivo {
  switch (code) {
    case 'UNABLE_TO_VERIFY_LEAF_SIGNATURE':
    case 'UNABLE_TO_GET_ISSUER_CERT_LOCALLY':
    case 'UNABLE_TO_GET_ISSUER_CERT':
      return 'cadeia_incompleta';
    case 'CERT_HAS_EXPIRED':
    case 'CERT_NOT_YET_VALID':
      return 'expirado';
    case 'DEPTH_ZERO_SELF_SIGNED_CERT':
    case 'SELF_SIGNED_CERT_IN_CHAIN':
      return 'autoassinado';
    case 'ERR_TLS_CERT_ALTNAME_INVALID':
    case 'HOSTNAME_MISMATCH':
      return 'nome_divergente';
    default:
      return 'nao_confiavel';
  }
}

export function sslValidFromMotivo(motivo: SslMotivo): boolean | null {
  if (motivo === 'ok' || motivo === 'cadeia_incompleta') return true;
  if (motivo === 'tempo_esgotado' || motivo === 'erro_conexao') return null;
  return false;
}

async function checkSsl(hostname: string): Promise<{ valid: boolean | null; motivo: SslMotivo }> {
  return new Promise((resolve) => {
    const done = (motivo: SslMotivo) => resolve({ valid: sslValidFromMotivo(motivo), motivo });
    const socket = tls.connect(
      { host: hostname, port: 443, timeout: 5_000, rejectUnauthorized: false },
      () => {
        const err = socket.authorizationError as unknown;
        const code = typeof err === 'string' ? err : (err as { code?: string } | undefined)?.code;
        const ok = socket.authorized;
        socket.destroy();
        done(ok ? 'ok' : classifySslError(code));
      },
    );
    socket.on('error', () => done('erro_conexao'));
    socket.setTimeout(5_000, () => { socket.destroy(); done('tempo_esgotado'); });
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
    const [whoisData, ssl] = await Promise.all([
      whoiser(domain, { follow: 1, timeout: 10_000 }),
      isHttps ? checkSsl(domain) : Promise.resolve<{ valid: boolean | null; motivo: SslMotivo | null }>({ valid: null, motivo: null }),
    ]);
    const sslValid = ssl.valid;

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
      sslMotivo: ssl.motivo,
      country,
    };

    await setCache(domain, result);
    if (result.score > 0) {
      logger.warn({ domain, ageDays, sslValid, sslMotivo: ssl.motivo, country, score: result.score }, 'WHOIS: sinal detectado');
    }
    return result;
  } catch (err) {
    logger.error({ domain, err }, 'Erro no WHOIS');
    return { score: 0, status: 'unavailable', domainAgeDays: null, createdAt: null, sslValid: null, country: null };
  }
}
