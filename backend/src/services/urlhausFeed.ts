import https from 'node:https';
import { logger } from '../logger';

/**
 * URLhaus via feed público em CSV (sem chave).
 *
 * Por que não a API por URL: desde a exigência de autenticação do abuse.ch, `POST /v1/url/` responde
 * `{"error": "Unauthorized"}` sem a chave. O código anterior lia só `query_status`, interpretava a resposta
 * como "sem registro" e gravava um resultado `ok` limpo: o URLhaus deixou de contribuir sem nenhum aviso.
 * O download de `csv_recent` (últimos 30 dias, entradas online e offline) continua público.
 *
 * O índice fica em memória e é renovado a cada hora; se a renovação falhar, mantém o último índice bom.
 */

const FEED_HOST = 'urlhaus.abuse.ch';
const FEED_PATH = '/downloads/csv_recent/';
const FEED_TTL_MS = 60 * 60 * 1000;
const FEED_TIMEOUT_MS = 60_000;

export type UrlhausStatus = 'is_online' | 'is_offline';

let index: Map<string, UrlhausStatus> | null = null;
let loadedAt = 0;
let loading: Promise<void> | null = null;

function normalize(url: string): string {
  return url.trim();
}

// Linha do CSV: "id","dateadded","url","url_status","last_online","threat","tags","urlhaus_link","reporter"
const ROW_RE = /^"\d+","[^"]*","([^"]*)","([^"]*)"/;

export function parseUrlhausCsv(text: string): Map<string, UrlhausStatus> {
  const map = new Map<string, UrlhausStatus>();
  for (const line of text.split('\n')) {
    if (!line || line.startsWith('#')) continue;
    const m = ROW_RE.exec(line);
    if (!m) continue;
    const [, url, status] = m;
    if (status === 'online') map.set(normalize(url), 'is_online');
    else if (status === 'offline' && !map.has(normalize(url))) map.set(normalize(url), 'is_offline');
  }
  return map;
}

function download(): Promise<string> {
  return new Promise((resolve, reject) => {
    const req = https.get({ hostname: FEED_HOST, path: FEED_PATH, timeout: FEED_TIMEOUT_MS }, (res) => {
      if (res.statusCode !== 200) {
        res.resume();
        reject(new Error(`URLhaus feed HTTP ${res.statusCode}`));
        return;
      }
      const chunks: Buffer[] = [];
      res.on('data', (c: Buffer) => chunks.push(c));
      res.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
      res.on('error', reject);
    });
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout no feed do URLhaus')); });
    req.on('error', reject);
  });
}

async function ensureLoaded(): Promise<void> {
  if (index && Date.now() - loadedAt < FEED_TTL_MS) return;
  if (!loading) {
    loading = (async () => {
      try {
        const map = parseUrlhausCsv(await download());
        if (map.size === 0) throw new Error('feed do URLhaus sem entradas');
        index = map;
        loadedAt = Date.now();
        logger.info({ entradas: map.size }, 'URLhaus: feed carregado');
      } catch (err) {
        logger.warn({ err }, 'URLhaus: falha ao atualizar o feed' + (index ? ' (mantendo o índice anterior)' : ''));
      } finally {
        loading = null;
      }
    })();
  }
  await loading;
}

/**
 * `disponivel = false` quando não há índice (nunca carregou): o chamador NÃO deve tratar isso como "sem registro".
 * `status = null` com `disponivel = true` significa "a URL não está no feed".
 */
export async function lookupUrlhaus(url: string): Promise<{ status: UrlhausStatus | null; disponivel: boolean }> {
  await ensureLoaded();
  if (!index) return { status: null, disponivel: false };
  const key = normalize(url);
  const hit = index.get(key) ?? index.get(key.endsWith('/') ? key.slice(0, -1) : `${key}/`) ?? null;
  return { status: hit, disponivel: true };
}

export function _setUrlhausIndexForTests(map: Map<string, UrlhausStatus> | null): void {
  index = map;
  loadedAt = map ? Date.now() : 0;
  loading = null;
}
