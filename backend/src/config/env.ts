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

export const env = {
  port: Number(process.env.PORT ?? 3000),
  databaseUrl: required('DATABASE_URL'),
  redisUrl: required('REDIS_URL'),
  baseUrl: process.env.BASE_URL ?? `http://localhost:${Number(process.env.PORT ?? 3000)}`,
  virusTotalApiKey: process.env.VIRUSTOTAL_API_KEY ?? '',
  googleSafeBrowsingApiKey: process.env.GOOGLE_SAFE_BROWSING_API_KEY ?? '',
  urlscanApiKey: process.env.URLSCAN_API_KEY ?? '',
  jwtSecret: process.env.JWT_SECRET ?? 'lupa-dev-secret-change-in-production',
  jwtExpiresIn: process.env.JWT_EXPIRES_IN ?? '7d',
  frontendUrl: process.env.FRONTEND_URL ?? 'http://localhost:5173',
  // Denúncias (docs/denuncias-responsabilidade.md)
  denunciaSessionSecret: process.env.DENUNCIA_SESSION_SECRET ?? process.env.JWT_SECRET ?? 'lupa-dev-secret-change-in-production',
  denunciaLimiarRevisao: Number(process.env.DENUNCIA_LIMIAR_REVISAO ?? 3),
  denunciaMaxPorHora: Number(process.env.DENUNCIA_MAX_POR_HORA ?? 10),
};
