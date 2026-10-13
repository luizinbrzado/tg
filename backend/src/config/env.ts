import dotenv from 'dotenv';
import path from 'path';

dotenv.config({ path: path.resolve(__dirname, '../../.env') });

function required(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Variavel de ambiente obrigatoria ausente: ${name}`);
  }
  return value;
}

export function parseTrustProxy(v: string | undefined): number | boolean | string | undefined {
  if (v === undefined || v === '' || v === 'false') return undefined;
  if (v === 'true') return true;
  return /^[0-9]+$/.test(v) ? Number(v) : v;
}

export const env = {
  port: Number(process.env.PORT ?? 3000),
  databaseUrl: required('DATABASE_URL'),
  redisUrl: required('REDIS_URL'),
  baseUrl: process.env.BASE_URL ?? `http://localhost:${Number(process.env.PORT ?? 3000)}`,
  virusTotalApiKey: process.env.VIRUSTOTAL_API_KEY ?? '',
  googleSafeBrowsingApiKey: process.env.GOOGLE_SAFE_BROWSING_API_KEY ?? '',
  urlscanApiKey: process.env.URLSCAN_API_KEY ?? '',
  // urlscan: submissão de URLs sem scan recente (docs/urlscan-submissao.md)
  urlscanSubmit: (process.env.URLSCAN_SUBMIT ?? 'true') !== 'false',
  urlscanVisibility: process.env.URLSCAN_VISIBILITY ?? 'unlisted',
  urlscanMaxAgeDays: Number(process.env.URLSCAN_MAX_AGE_DAYS ?? 7),
  urlscanScanTimeoutMs: Number(process.env.URLSCAN_SCAN_TIMEOUT_MS ?? 60_000),
  urlscanFirstWaitMs: Number(process.env.URLSCAN_FIRST_WAIT_MS ?? 10_000),
  urlscanPollMs: Number(process.env.URLSCAN_POLL_MS ?? 4_000),
  jwtSecret: process.env.JWT_SECRET ?? 'lupa-dev-secret-change-in-production',
  jwtExpiresIn: process.env.JWT_EXPIRES_IN ?? '7d',
  frontendUrl: process.env.FRONTEND_URL ?? 'http://localhost:5173',
  // Re-análise automática (reanalysis.ts): DESLIGADA por padrão. O PTG a lista como fora de escopo (seção 'Resultados esperados').
  // Só liga com REANALYSIS_ENABLED=true; o botão manual "Reanalisar" não depende disso.
  reanalysisEnabled: process.env.REANALYSIS_ENABLED === 'true',
  // Atrás de proxy reverso (nginx do docker-compose): ex. '1' = confiar em 1 salto. Vazio = desligado (acesso direto).
  trustProxy: parseTrustProxy(process.env.TRUST_PROXY),
  // Denúncias (docs/denuncias-responsabilidade.md)
  denunciaSessionSecret: process.env.DENUNCIA_SESSION_SECRET ?? process.env.JWT_SECRET ?? 'lupa-dev-secret-change-in-production',
  denunciaLimiarRevisao: Number(process.env.DENUNCIA_LIMIAR_REVISAO ?? 3),
  denunciaMaxPorHora: Number(process.env.DENUNCIA_MAX_POR_HORA ?? 10),
};
