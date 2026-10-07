// Exibe uma URL potencialmente maliciosa de forma segura e legível:
//  - NUNCA é clicável: só <span>/<code>, sem <a>, sem onClick (e translate="no" para tradutores
//    do navegador não reescreverem o texto);
//  - destaca o domínio registrável (o que identifica o dono do site) e apaga o restante, para o
//    usuário perceber "itau-login.xyz" mesmo dentro de uma URL longa.

// Sufixos de dois níveis comuns no Brasil e no mundo (sem dependência externa de Public Suffix List).
const MULTI_PART_SUFFIXES = new Set([
  'com.br', 'net.br', 'org.br', 'gov.br', 'edu.br', 'mil.br', 'ind.br', 'eco.br', 'art.br', 'blog.br',
  'adv.br', 'eng.br', 'med.br', 'jus.br', 'leg.br', 'tur.br', 'tv.br', 'app.br',
  'co.uk', 'org.uk', 'com.au', 'com.ar', 'com.mx', 'com.pt', 'co.jp', 'co.in', 'com.co', 'com.cn',
]);

export interface ParsedUrl {
  scheme: string;      // "https://"
  subdomain: string;   // "www." ou ""
  domain: string;      // "itau-login.xyz" (domínio registrável)
  rest: string;        // porta + caminho + query + hash
  punycode: boolean;   // hostname usa xn-- (possível homógrafo)
}

export function parseUrlForDisplay(raw: string): ParsedUrl | null {
  let u: URL;
  try {
    u = new URL(raw);
  } catch {
    return null;
  }
  const host = u.hostname.toLowerCase();
  const isIp = /^\d{1,3}(\.\d{1,3}){3}$/.test(host) || host.includes(':');
  const labels = host.split('.');

  let domain = host;
  let subdomain = '';
  if (!isIp && labels.length > 2) {
    const lastTwo = labels.slice(-2).join('.');
    const take = MULTI_PART_SUFFIXES.has(lastTwo) ? 3 : 2;
    if (labels.length > take) {
      domain = labels.slice(-take).join('.');
      subdomain = labels.slice(0, -take).join('.') + '.';
    }
  }

  const schemeLen = raw.toLowerCase().indexOf('://') + 3;
  const afterScheme = raw.slice(schemeLen);
  // Usa o texto original (preserva o que o usuário recebeu) para a parte após o host.
  const hostStart = afterScheme.toLowerCase().indexOf(host);
  const found = hostStart >= 0;
  const rest = found ? afterScheme.slice(hostStart + host.length) : u.pathname + u.search + u.hash;
  // Texto entre o esquema e o host (ex.: "itau.com.br@" no truque usuario@host) fica visível, apagado.
  if (found && hostStart > 0) subdomain = afterScheme.slice(0, hostStart) + subdomain;

  return {
    scheme: u.protocol + '//',
    subdomain,
    domain,
    rest,
    punycode: labels.some((l) => l.startsWith('xn--')),
  };
}

export function UrlDisplay({ url, className = '' }: { url: string; className?: string }) {
  const p = parseUrlForDisplay(url);

  if (!p) {
    return (
      <code translate="no" className={`font-mono text-sm text-gray-800 break-all select-text ${className}`}>
        {url}
      </code>
    );
  }

  return (
    <div className={className}>
      <code translate="no" className="font-mono text-sm break-all select-text text-gray-400">
        <span>{p.scheme}</span>
        <span>{p.subdomain}</span>
        <strong className="font-bold text-gray-900 bg-gray-100 rounded px-0.5">{p.domain}</strong>
        <span>{p.rest}</span>
      </code>
      {p.punycode && (
        <p className="mt-1 text-xs text-amber-700">
          ⚠ O endereço usa caracteres internacionais (xn--) — pode imitar outro site.
        </p>
      )}
    </div>
  );
}
