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
};
