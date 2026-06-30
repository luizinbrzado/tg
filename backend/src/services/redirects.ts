import http from 'node:http';
import https from 'node:https';
import { createHash } from 'node:crypto';

export const USER_AGENT = 'Lupa-Auditor/1.0 (TG-FATEC-Indaiatuba; analise-de-seguranca)';

const MAX_HOPS = 15;
const BODY_LIMIT = 4096;
const REQUEST_TIMEOUT_MS = 10_000;

export interface HopResult {
  sequencia: number;
  url: string;
  dominio: string;
  statusHttp: number;
  scoreParcial: number;
  analise?: Record<string, unknown>;  // populado pelo processor após análise das fontes
}

interface RawResponse {
  statusCode: number;
  headers: http.IncomingHttpHeaders;
  body: string;
}

export type HttpRequester = (url: string) => Promise<RawResponse>;

function defaultRequester(url: string): Promise<RawResponse> {
  return new Promise((resolve, reject) => {
    const parsed = new URL(url);
    const transport = parsed.protocol === 'https:' ? https : http;

    const req = transport.get(
      {
        hostname: parsed.hostname,
        path: parsed.pathname + parsed.search,
        port: parsed.port || (parsed.protocol === 'https:' ? 443 : 80),
        headers: { 'user-agent': USER_AGENT, accept: 'text/html,*/*' },
        timeout: REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let body = '';
        res.on('data', (chunk: Buffer) => {
          if (body.length < BODY_LIMIT) {
            body += chunk.toString('utf8', 0, BODY_LIMIT - body.length);
          } else {
            res.destroy(); // descarta o restante do body após o limite
          }
        });
        res.on('close', () =>
          resolve({ statusCode: res.statusCode ?? 0, headers: res.headers, body }),
        );
        res.on('error', reject);
      },
    );

    req.on('timeout', () => {
      req.destroy();
      reject(new Error(`Timeout ao acessar: ${url}`));
    });
    req.on('error', reject);
  });
}

const REDIRECT_CODES = new Set([301, 302, 303, 307, 308]);

// Extrai URL do <meta http-equiv="refresh" content="N; url=...">
function extractMetaRefresh(body: string): string | null {
  const match = body.match(
    /<meta[^>]+http-equiv=["']?refresh["']?[^>]+content=["'][^"']*url=([^"'\s>]+)/i,
  ) ?? body.match(
    /<meta[^>]+content=["'][^"']*url=([^"'\s>]+)[^>]+http-equiv=["']?refresh["']?/i,
  );
  return match ? match[1].trim() : null;
}

function hopHash(url: string, dominio: string): string {
  return createHash('md5').update(`${dominio}::${url}`).digest('hex');
}

export async function followRedirects(
  startUrl: string,
  requester: HttpRequester = defaultRequester,
): Promise<HopResult[]> {
  const hops: HopResult[] = [];
  const seen = new Set<string>();
  let currentUrl = startUrl;

  while (hops.length < MAX_HOPS) {
    const dominio = new URL(currentUrl).hostname;
    const hash = hopHash(currentUrl, dominio);

    if (seen.has(hash)) break; // loop detectado
    seen.add(hash);

    const res = await requester(currentUrl);
    const sequencia = hops.length;

    hops.push({
      sequencia,
      url: currentUrl,
      dominio,
      statusHttp: res.statusCode,
      scoreParcial: 0,
    });

    if (REDIRECT_CODES.has(res.statusCode)) {
      const location = res.headers.location;
      if (!location) break;
      // resolve URLs relativas contra a URL atual
      currentUrl = new URL(location, currentUrl).href;
      continue;
    }

    if (res.statusCode === 200) {
      const metaUrl = extractMetaRefresh(res.body);
      if (metaUrl) {
        currentUrl = new URL(metaUrl, currentUrl).href;
        continue;
      }
    }

    break; // destino final atingido
  }

  return hops;
}
