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
  // Certificado TLS não validou (ex.: cadeia incompleta, expirado, autoassinado). A cadeia é seguida mesmo assim.
  tlsInvalido?: boolean;
  tlsErro?: string;
  analise?: Record<string, unknown>;  // populado pelo processor após análise das fontes
}

interface RawResponse {
  statusCode: number;
  headers: http.IncomingHttpHeaders;
  body: string;
  tlsInvalido?: boolean;
  tlsErro?: string;
}

export type HttpRequester = (url: string) => Promise<RawResponse>;

function rawRequest(url: string, rejectUnauthorized: boolean): Promise<RawResponse> {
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
        ...(parsed.protocol === 'https:' ? { rejectUnauthorized } : {}),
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

// Códigos de erro de certificado TLS do Node/OpenSSL que justificam repetir a requisição sem validar.
const TLS_CERT_ERRORS = new Set([
  'UNABLE_TO_VERIFY_LEAF_SIGNATURE',
  'UNABLE_TO_GET_ISSUER_CERT_LOCALLY',
  'UNABLE_TO_GET_ISSUER_CERT',
  'DEPTH_ZERO_SELF_SIGNED_CERT',
  'SELF_SIGNED_CERT_IN_CHAIN',
  'CERT_HAS_EXPIRED',
  'CERT_NOT_YET_VALID',
  'CERT_UNTRUSTED',
  'ERR_TLS_CERT_ALTNAME_INVALID',
  'HOSTNAME_MISMATCH',
]);

export function tlsCertErrorCode(err: unknown): string | null {
  const code = (err as { code?: string } | null)?.code;
  return code && TLS_CERT_ERRORS.has(code) ? code : null;
}

/**
 * Requisição padrão: valida o certificado; se falhar por erro de certificado, repete SEM validar
 * apenas para continuar seguindo a cadeia (lê o texto, não executa nada) e devolve tlsInvalido.
 * Phishing com certificado ruim é comum e o certificado inválido é, em si, um sinal — derrubar a
 * análise por causa dele (como acontecia) tornava o sistema cego justamente nesses casos.
 */
async function defaultRequester(url: string): Promise<RawResponse> {
  try {
    return await rawRequest(url, true);
  } catch (err) {
    const code = tlsCertErrorCode(err);
    if (!code) throw err;
    const res = await rawRequest(url, false);
    return { ...res, tlsInvalido: true, tlsErro: code };
  }
}

const REDIRECT_CODES = new Set([301, 302, 303, 307, 308]);

// Decodifica as entidades HTML mais comuns. O valor de um atributo HTML chega escapado (ex.: "&amp;" no lugar de "&"),
// e sem decodificar o Lupa tratava cada volta de um meta-refresh para a própria página como uma URL nova
// (a query ganhava "amp;" a cada passada) até bater no limite de hops.
function decodeHtmlEntities(text: string): string {
  return text
    .replace(/&#x([0-9a-f]+);/gi, (_, h: string) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&#(d+);/g, (_, d: string) => String.fromCodePoint(parseInt(d, 10)))
    .replace(/&quot;/gi, '"')
    .replace(/&apos;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&amp;/gi, '&');
}

// Extrai URL do <meta http-equiv="refresh" content="N; url=...">
function extractMetaRefresh(body: string): string | null {
  const match = body.match(
    /<meta[^>]+http-equiv=["']?refresh["']?[^>]+content=["'][^"']*url=([^"'\s>]+)/i,
  ) ?? body.match(
    /<meta[^>]+content=["'][^"']*url=([^"'\s>]+)[^>]+http-equiv=["']?refresh["']?/i,
  );
  return match ? decodeHtmlEntities(match[1].trim()) : null;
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
      ...(res.tlsInvalido ? { tlsInvalido: true, tlsErro: res.tlsErro } : {}),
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
