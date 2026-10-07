/**
 * Análise léxica adaptada ao contexto brasileiro (Marco 6).
 *
 * Detecta sinais de phishing voltados ao mercado BR:
 *   1. Impersonação de marcas conhecidas em domínio não-oficial (+5 pts)
 *   2. Palavras de risco em PT-BR na URL (+2 pts cada, máx +6)
 *   3. TLDs historicamente associados a phishing gratuito (+1–3 pts)
 *   4. Padrões estruturais suspeitos: múltiplos hífens, hostname longo (+1 pt)
 *
 * Score total: 0–15 (saturado). Totalmente local — sem chamada de rede.
 */

export interface LexicalBRResult {
  score: number;        // 0-15
  status: 'ok';
  signals: string[];    // lista dos sinais detectados (para auditoria/banca)
}

// ── 1. Marcas brasileiras e seus domínios oficiais ───────────────────────────

interface BrandEntry {
  /** Variações do nome da marca para matching (lowercase). */
  names: string[];
  /** Domínios legítimos da marca — não penaliza quando a URL cai aqui. */
  officialDomains: string[];
}

export const LEXICAL_SCORE_MAX = 15;

const BRANDS: BrandEntry[] = [
  // Bancos tradicionais
  { names: ['itau', 'itaú'], officialDomains: ['itau.com.br', 'itaucard.com.br', 'itaubba.com.br'] },
  { names: ['bradesco'], officialDomains: ['bradesco.com.br', 'bradescoprime.com.br'] },
  { names: ['santander'], officialDomains: ['santander.com.br'] },
  { names: ['bancodobrasil', 'bb'], officialDomains: ['bb.com.br', 'bancodobrasil.com.br'] },
  { names: ['caixa', 'cef'], officialDomains: ['caixa.gov.br', 'caixaeconomica.gov.br'] },
  // Fintechs e bancos digitais
  { names: ['nubank'], officialDomains: ['nubank.com.br'] },
  { names: ['inter', 'bancointer'], officialDomains: ['bancointer.com.br', 'inter.co'] },
  { names: ['c6bank', 'c6'], officialDomains: ['c6bank.com.br'] },
  { names: ['neon', 'banconeon'], officialDomains: ['meuneon.com.br', 'neon.com.br'] },
  { names: ['picpay'], officialDomains: ['picpay.com'] },
  // Meios de pagamento
  { names: ['pagseguro'], officialDomains: ['pagseguro.com.br', 'pagseguropay.com.br'] },
  { names: ['cielo'], officialDomains: ['cielo.com.br'] },
  // Cooperativas
  { names: ['sicoob'], officialDomains: ['sicoob.com.br'] },
  { names: ['sicredi'], officialDomains: ['sicredi.com.br'] },
  // E-commerce
  { names: ['magazineluiza', 'magalu'], officialDomains: ['magazineluiza.com.br', 'magalu.com.br'] },
  { names: ['mercadolivre', 'mercadopago'], officialDomains: ['mercadolivre.com.br', 'mercadopago.com.br'] },
  { names: ['americanas'], officialDomains: ['americanas.com.br'] },
  { names: ['casasbahia'], officialDomains: ['casasbahia.com.br'] },
  { names: ['amazon'], officialDomains: ['amazon.com.br', 'amazon.com'] },
  { names: ['shopee'], officialDomains: ['shopee.com.br'] },
  // Delivery
  { names: ['ifood'], officialDomains: ['ifood.com.br'] },
  // Governo
  { names: ['receitafederal', 'receita'], officialDomains: ['receita.fazenda.gov.br', 'gov.br'] },
  { names: ['inss'], officialDomains: ['inss.gov.br', 'meu.inss.gov.br'] },
  { names: ['detran'], officialDomains: ['detran.sp.gov.br', 'detran.rj.gov.br', 'detran.go.gov.br'] },
  // Serviços
  { names: ['correios'], officialDomains: ['correios.com.br'] },
  { names: ['serasa'], officialDomains: ['serasa.com.br'] },
  // Telecom
  { names: ['claro'], officialDomains: ['claro.com.br'] },
  { names: ['tim'], officialDomains: ['tim.com.br'] },
  { names: ['vivo', 'telefonica'], officialDomains: ['vivo.com.br', 'telefonica.com.br'] },
  { names: ['oi'], officialDomains: ['oi.com.br'] },
];

// ── 2. Palavras de risco em PT-BR ────────────────────────────────────────────

// Presença dessas palavras em URLs é forte indicador de phishing social
// Palavras cujo aparecimento em URLs é forte indicador de engenharia social.
// Palavras genéricas (conta, acesso, app, cadastro) foram excluídas pois
// aparecem legitimamente em portais bancários oficiais — evita falsos positivos.
const RISK_WORDS = [
  // Verificação / validação
  'oficial', 'seguro', 'cliente', 'verificar', 'validar', 'confirmar',
  'recadastrar', 'regularizar', 'atualizar', 'atualizacao',
  // Urgência / ameaça (Quadro 4 PTG)
  'bloqueado', 'suspenso', 'urgente', 'prazo', 'vencimento', 'taxa', 'expirar',
  // Documentos e dados sensíveis
  'senha', 'cpf', 'cnpj',
  // Golpes financeiros
  'pix', 'boleto', 'credito', 'saque', 'extrato', 'comprovante',
  // Benefícios / prêmios (Quadro 4 PTG)
  'premio', 'sorteio', 'ganhe', 'gratuito', 'resgate', 'auxilio', 'beneficio',
  // Conta / acesso
  'recuperar', 'ativar', 'desbloqueio', 'central',
];

// ── 3. TLDs suspeitos ────────────────────────────────────────────────────────

const HIGH_RISK_TLDS = new Set(['.tk', '.ml', '.ga', '.cf', '.gq', '.pw', '.click', '.xyz', '.top', '.rest', '.work']);
const MED_RISK_TLDS  = new Set(['.info', '.online', '.live', '.site', '.shop', '.link', '.fun', '.icu']);

// ── helpers ──────────────────────────────────────────────────────────────────

/**
 * Normaliza substituições de typosquatting para uma forma canônica comum.
 * Aplica o mapeamento nos dois sentidos: "1tau" e "itau" se tornam "itau".
 * Confusáveis mapeados: {1,l,I,i}→i, {0,o,O}→o, {4,a,A}→a, {3,e,E}→e, {@}→a.
 */
function normalizeTypos(text: string): string {
  return text
    .replace(/[1lIi]/g, 'i')
    .replace(/[0oO]/g, 'o')
    .replace(/[4aA]/g, 'a')
    .replace(/[3eE]/g, 'e')
    .replace(/@/g, 'a');
}

function isOfficialDomain(hostname: string, entry: BrandEntry): boolean {
  return entry.officialDomains.some(
    (od) => hostname === od || hostname.endsWith('.' + od),
  );
}

// ── entry point ───────────────────────────────────────────────────────────────

export function analyzeLexicalBR(url: string): LexicalBRResult {
  const signals: string[] = [];
  let raw = 0;

  let parsed: URL;
  try {
    parsed = new URL(url);
  } catch {
    return { score: 0, status: 'ok', signals: ['url_invalida'] };
  }

  const hostname  = parsed.hostname.toLowerCase();
  const fullPath  = (hostname + parsed.pathname + parsed.search).toLowerCase();
  const tld       = '.' + hostname.split('.').slice(-1)[0];

  // ── sinal 1: impersonação de marca ──────────────────────────────────────

  for (const brand of BRANDS) {
    const isOfficial = isOfficialDomain(hostname, brand);
    if (isOfficial) continue; // domínio legítimo da marca → não penaliza

    const matched = brand.names.some(
      (n) => hostname.includes(n) || normalizeTypos(hostname).includes(normalizeTypos(n)),
    );

    if (matched) {
      signals.push(`brand:${brand.names[0]}`);
      raw += 5;
      break; // 1 marca por URL, evita dupla contagem
    }
  }

  // ── sinal 2: palavras de risco PT-BR ────────────────────────────────────

  let riskWordCount = 0;
  for (const word of RISK_WORDS) {
    if (fullPath.includes(word)) {
      signals.push(`risk_word:${word}`);
      riskWordCount += 1;
      if (riskWordCount === 3) break; // máximo de 3 palavras × 2 pts = 6 pts
    }
  }
  raw += riskWordCount * 2;

  // ── sinal 3: TLD suspeito ────────────────────────────────────────────────

  if (HIGH_RISK_TLDS.has(tld)) {
    signals.push(`high_risk_tld:${tld}`);
    raw += 3;
  } else if (MED_RISK_TLDS.has(tld)) {
    signals.push(`med_risk_tld:${tld}`);
    raw += 1;
  }

  // ── sinal 4: padrões estruturais ────────────────────────────────────────

  const hyphens = (hostname.match(/-/g) ?? []).length;
  if (hyphens >= 2) {
    signals.push(`excessive_hyphens:${hyphens}`);
    raw += 1;
  }

  if (hostname.length > 40) {
    signals.push(`long_hostname:${hostname.length}`);
    raw += 1;
  }

  // hostname é endereço IP numérico
  if (/^\d{1,3}(\.\d{1,3}){3}$/.test(hostname)) {
    signals.push('ip_hostname');
    raw += 3;
  }

  return {
    score: Math.min(LEXICAL_SCORE_MAX, raw),
    status: 'ok',
    signals,
  };
}
