import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getLinkDetail, logEvent, reportLink } from '../lib/api';
import type { Motivo, Vetor, ReportResult } from '../lib/api';
import type { LinkDetail, HopDetail } from '../lib/api';
import { Button, Card, ScoreBar, TIER_TONE, tierFromScore } from '../components/ui';
import { UrlDisplay } from '../components/UrlDisplay';
import { ReportPanel } from '../components/ReportPanel';

const SOURCE_LABELS: Record<string, string> = {
  virustotal: 'VirusTotal',
  safe_browsing: 'Google Safe Browsing',
  urlscan: 'urlscan.io',
  phishtank_urlhaus: 'PhishTank / URLhaus',
  whois_ssl: 'WHOIS / SSL',
  lexical_br: 'Análise Léxica BR',
};

const ALERT_MESSAGES: Record<string, string> = {
  virustotal: 'Detectada por motores antivírus',
  safe_browsing: 'Presente na lista de sites perigosos do Google',
  urlscan: 'Comportamento suspeito em análise de sandbox',
  phishtank_urlhaus: 'URL listada em base comunitária de phishing',
  whois_ssl: 'Domínio recentemente registrado ou certificado SSL inválido',
  lexical_br: 'Padrões de golpe brasileiro detectados na URL',
};

// ── Cadeia de redirecionamentos ───────────────────────────────────────────────

function HopChain({ hops, hopCritico }: { hops: HopDetail[]; hopCritico: number | null }) {
  if (!hops || hops.length === 0) return null;
  return (
    <div className="mb-4">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
        Cadeia de redirecionamentos
      </p>
      <div className="flex flex-col gap-1">
        {hops.map((hop) => {
          const isWorst = hopCritico === hop.sequencia && hop.scoreParcial > 0;
          const tone = TIER_TONE[tierFromScore(hop.scoreParcial)];
          const isRedirect = hop.statusHttp >= 300 && hop.statusHttp < 400;
          let hostname = hop.url;
          try { hostname = new URL(hop.url).hostname; } catch { /* keep raw */ }
          return (
            <div
              key={hop.sequencia}
              className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[11px] ${
                isWorst ? tone.box : 'bg-gray-50'
              }`}
            >
              <span className="text-gray-300 shrink-0">→</span>
              <span className="truncate flex-1 font-mono text-gray-500">{hostname}</span>
              <span className={`shrink-0 px-1 rounded text-[10px] font-mono ${
                isRedirect ? 'text-yellow-600 bg-yellow-50' : 'text-gray-400'
              }`}>
                {hop.statusHttp}
              </span>
              <span className={`shrink-0 tabular-nums font-medium w-10 text-right ${
                hop.scoreParcial > 0 ? tone.score : 'text-gray-300'
              }`}>
                {hop.scoreParcial}/100
              </span>
              {isWorst && <span className={`text-[9px] shrink-0 font-bold ${tone.marker}`}>▲</span>}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Alertas textuais por fonte ────────────────────────────────────────────────

const HIGH_RISK_COUNTRIES = new Set(['RU', 'CN', 'NG', 'UA', 'KP', 'IR']); // igual a services/whois.ts

// Diz exatamente o que o WHOIS/SSL encontrou no hop mais crítico, em vez de uma frase genérica
// que sugeria "domínio recente" mesmo quando os pontos vinham só do certificado.
function describeWhois(hops: HopDetail[] | undefined, hopCritico: number | null): string | null {
  const hop = hops?.find((h) => h.sequencia === hopCritico) ?? hops?.[hops.length - 1];
  const w = hop?.analise?.sources?.whois_ssl as
    | { domainAgeDays?: number | null; sslValid?: boolean | null; country?: string | null }
    | undefined;
  if (!hop || !w) return null;

  const motivos: string[] = [];
  if (typeof w.domainAgeDays === 'number' && w.domainAgeDays < 90) {
    motivos.push(`domínio registrado há ${w.domainAgeDays} dia${w.domainAgeDays === 1 ? '' : 's'}`);
  }
  if (hop.url.startsWith('http:')) motivos.push('o endereço não usa HTTPS');
  else if (w.sslValid === false) motivos.push('certificado SSL inválido ou não confiável');
  if (w.country && HIGH_RISK_COUNTRIES.has(w.country)) motivos.push(`registrante em país de alto risco (${w.country})`);

  if (motivos.length === 0) return null;
  const texto = motivos.join('; ');
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

function AlertList({
  fontes,
  variant,
  hops,
  hopCritico,
}: {
  fontes: LinkDetail['fontes'];
  variant: 'alto' | 'critico';
  hops?: HopDetail[];
  hopCritico?: number | null;
}) {
  if (!fontes) return null;
  const active = Object.entries(fontes).filter(([, f]) => f.score > 0);
  if (active.length === 0) return null;

  const c = variant === 'critico'
    ? { bg: 'bg-red-100', icon: 'text-red-500', label: 'text-red-800', desc: 'text-red-700', score: 'text-red-600', iconChar: '✕' }
    : { bg: 'bg-yellow-100', icon: 'text-yellow-600', label: 'text-yellow-800', desc: 'text-yellow-700', score: 'text-yellow-600', iconChar: '⚠' };

  return (
    <div className="flex flex-col gap-1.5">
      {active.map(([key, fonte]) => (
        <div key={key} className={`rounded-lg px-3 py-2 flex items-start gap-2 ${c.bg}`}>
          <span className={`${c.icon} text-sm shrink-0 mt-0.5`}>{c.iconChar}</span>
          <div className="flex-1 min-w-0">
            <p className={`text-xs font-medium ${c.label}`}>{SOURCE_LABELS[key] ?? key}</p>
            <p className={`text-xs ${c.desc} opacity-80`}>
              {(key === 'whois_ssl' ? describeWhois(hops, hopCritico ?? null) : null) ?? ALERT_MESSAGES[key]}
            </p>
          </div>
          <span className={`text-xs font-medium shrink-0 ${c.score}`}>{fonte.score}/{fonte.max}</span>
        </div>
      ))}
    </div>
  );
}

// ── Tela: análise pendente ────────────────────────────────────────────────────

function PendingScreen({ urlOriginal }: { urlOriginal: string }) {
  return (
    <div className="text-center max-w-md mx-auto px-4">
      <div className="text-5xl mb-4">🔍</div>
      <h1 className="text-xl font-semibold text-gray-800 mb-2">Analisando segurança...</h1>
      <p className="text-gray-500 text-sm mb-6">
        Verificando <span className="font-mono text-xs break-all">{urlOriginal}</span>
      </p>
      <div className="flex justify-center gap-1 mb-6">
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            className="w-2 h-2 bg-blue-400 rounded-full animate-bounce"
            style={{ animationDelay: `${i * 0.15}s` }}
          />
        ))}
      </div>
      <p className="text-xs text-gray-400">Aguarde alguns instantes</p>
    </div>
  );
}

// ── Tela: risco baixo ─────────────────────────────────────────────────────────

function SiteScreenshot({ url }: { url: string }) {
  return (
    <div className="mb-4 rounded-xl overflow-hidden border border-gray-200 shadow-sm">
      <p className="text-xs text-gray-400 px-3 py-1.5 bg-gray-50 border-b">Prévia do site</p>
      <img
        src={url}
        alt="Prévia do site de destino"
        className="w-full object-cover max-h-48"
        loading="lazy"
        onError={(e) => { (e.target as HTMLImageElement).parentElement!.style.display = 'none'; }}
      />
    </div>
  );
}

type ReportSubmit = (motivo: Motivo, vetor: Vetor | null, descricao: string) => Promise<ReportResult>;

function LowRiskScreen({ detail, screenshotUrl, onProceed, onBack, onReport }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onProceed: () => void;
  onBack: () => void;
  onReport: ReportSubmit;
}) {
  return (
    <div className="max-w-md mx-auto px-4">
      <div className="text-center mb-6">
        <div className="text-5xl mb-3">✅</div>
        <h1 className="text-xl font-semibold text-gray-800">Link verificado</h1>
        <p className="text-sm text-gray-500 mt-1">
          Nenhuma ameaça detectada — risco baixo
        </p>
      </div>

      {screenshotUrl && <SiteScreenshot url={screenshotUrl} />}

      <Card className="p-4 mb-4">
        <p className="text-xs text-gray-500 mb-1">Destino</p>
        <UrlDisplay url={detail.urlOriginal} />
        <div className="mt-3 flex items-center gap-2">
          <span className="text-xs text-gray-500">Score de risco:</span>
          <span className="text-lg font-bold text-green-600">{detail.scoreFinal ?? 0}/100</span>
        </div>
      </Card>

      {detail.hops.length > 0 && (
        <Card className="p-4 mb-4">
          <HopChain hops={detail.hops} hopCritico={detail.hopCritico} />
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">Fontes consultadas</p>
          <div className="flex flex-col gap-2">
            {detail.fontes && Object.entries(detail.fontes).map(([key, fonte]) => (
              <div key={key} className="flex items-center gap-3">
                <span className="text-xs text-gray-500 w-36 shrink-0">{SOURCE_LABELS[key] ?? key}</span>
                <ScoreBar score={fonte.score} max={fonte.max} />
              </div>
            ))}
          </div>
        </Card>
      )}

      {!detail.hops.length && detail.fontes && (
        <Card className="p-4 mb-6">
          <p className="text-xs font-medium text-gray-500 mb-3 uppercase tracking-wide">Fontes consultadas</p>
          <div className="flex flex-col gap-2">
            {Object.entries(detail.fontes).map(([key, fonte]) => (
              <div key={key} className="flex items-center gap-3">
                <span className="text-xs text-gray-500 w-36 shrink-0">{SOURCE_LABELS[key] ?? key}</span>
                <ScoreBar score={fonte.score} max={fonte.max} />
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="flex flex-col gap-2">
        <Button variant="primary" size="lg" className="w-full" onClick={onProceed}>
          Prosseguir para o site →
        </Button>
        <Button variant="ghost" size="md" className="w-full" onClick={onBack}>
          Voltar
        </Button>
        <ReportPanel tier="baixo" onSubmit={onReport} triggerClassName="text-gray-500 hover:text-gray-700" />
      </div>
    </div>
  );
}

// ── Tela: risco alto ──────────────────────────────────────────────────────────

function HighRiskScreen({ detail, screenshotUrl, onProceed, onBack, onReport }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onProceed: () => void;
  onBack: () => void;
  onReport: ReportSubmit;
}) {
  const [countdown, setCountdown] = useState(5);

  useEffect(() => {
    if (countdown <= 0) return;
    const t = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [countdown]);

  return (
    <div className="max-w-md mx-auto px-4">
      <div className="bg-yellow-50 border border-yellow-200 rounded-2xl p-5 mb-4">
        <div className="text-center mb-4">
          <div className="text-4xl mb-2">⚠️</div>
          <h1 className="text-xl font-semibold text-yellow-800">Atenção — Risco Alto</h1>
          <p className="text-sm text-yellow-700 mt-1">
            Esta URL apresenta sinais de risco. Prossiga com cuidado.
          </p>
        </div>

        {screenshotUrl && <SiteScreenshot url={screenshotUrl} />}

        <div className="bg-white rounded-xl p-4 mb-4">
          <p className="text-xs text-gray-500 mb-1">Destino</p>
          <UrlDisplay url={detail.urlOriginal} />
          <div className="mt-3 flex items-center gap-2">
            <span className="text-xs text-gray-500">Score de risco:</span>
            <span className="text-xl font-bold text-yellow-600">{detail.scoreFinal ?? 0}/100</span>
          </div>
        </div>

        {detail.hops.length > 0 && (
          <div className="bg-white rounded-xl p-3 mb-4">
            <HopChain hops={detail.hops} hopCritico={detail.hopCritico} />
          </div>
        )}

        <AlertList fontes={detail.fontes} variant="alto" hops={detail.hops} hopCritico={detail.hopCritico} />
      </div>

      <div className="flex flex-col gap-2">
        <Button
          variant="secondary"
          size="lg"
          className="w-full"
          disabled={countdown > 0}
          onClick={onProceed}
        >
          {countdown > 0
            ? `Prosseguir mesmo assim (${countdown}s)`
            : 'Prosseguir mesmo assim →'}
        </Button>
        <Button variant="ghost" size="md" className="w-full" onClick={onBack}>
          ← Voltar (recomendado)
        </Button>
        <ReportPanel tier="alto" onSubmit={onReport} triggerClassName="text-yellow-700 hover:text-yellow-800" />
      </div>
    </div>
  );
}

// ── Tela: risco crítico ───────────────────────────────────────────────────────

function CriticalRiskScreen({ detail, screenshotUrl, onBack, onReport }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onBack: () => void;
  onReport: ReportSubmit;
}) {
  return (
    <div className="max-w-md mx-auto px-4">
      <div className="bg-red-50 border-2 border-red-400 rounded-2xl p-5 mb-4">
        <div className="text-center mb-4">
          <div className="text-4xl mb-2">🚫</div>
          <h1 className="text-xl font-bold text-red-700">Acesso Bloqueado</h1>
          <p className="text-sm text-red-600 mt-1">
            Esta URL foi classificada como de risco crítico e o acesso foi bloqueado automaticamente.
          </p>
        </div>

        {screenshotUrl && <SiteScreenshot url={screenshotUrl} />}

        <div className="bg-white rounded-xl p-4 mb-4">
          <p className="text-xs text-gray-500 mb-1">URL bloqueada</p>
          <UrlDisplay url={detail.urlOriginal} />
          <div className="mt-3 flex items-center gap-2">
            <span className="text-xs text-gray-500">Score de risco:</span>
            <span className="text-xl font-bold text-red-600">{detail.scoreFinal ?? 0}/100</span>
          </div>
        </div>

        {detail.hops.length > 0 && (
          <div className="bg-white rounded-xl p-3 mb-4">
            <HopChain hops={detail.hops} hopCritico={detail.hopCritico} />
          </div>
        )}

        <AlertList fontes={detail.fontes} variant="critico" hops={detail.hops} hopCritico={detail.hopCritico} />
      </div>

      <div className="flex flex-col gap-2">
        <Button variant="secondary" size="lg" className="w-full" onClick={onBack}>
          ← Voltar
        </Button>
        <ReportPanel tier="critico" onSubmit={onReport} triggerClassName="text-red-500 hover:text-red-600" />
      </div>
    </div>
  );
}

// ── Página principal ─────────────────────────────────────────────────────────

export default function PreviewPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<LinkDetail | null>(null);
  const [notFound, setNotFound] = useState(false);

  const load = useCallback(async () => {
    if (!slug || slug === 'nao-encontrado') { setNotFound(true); return 'erro'; }
    try {
      const d = await getLinkDetail(slug);
      setDetail(d);
      return d.status;
    } catch {
      setNotFound(true);
      return 'erro';
    }
  }, [slug]);

  useEffect(() => {
    load().then((status) => {
      if (status !== 'pendente') return;
      const interval = setInterval(async () => {
        const s = await load();
        if (s !== 'pendente') clearInterval(interval);
      }, 5000);
      return () => clearInterval(interval);
    });
  }, [load]);

  async function handleProceed() {
    if (!slug || !detail) return;
    await logEvent(slug, 'clique_prosseguir').catch(() => {});
    window.location.href = detail.urlOriginal;
  }

  async function handleBack() {
    if (slug) await logEvent(slug, 'clique_voltar').catch(() => {});
    navigate(-1);
  }

  // Erros sobem até o ReportPanel, que mostra a falha em vez de fingir que registrou.
  async function handleReport(motivo: Motivo, vetor: Vetor | null, descricao: string) {
    if (!slug) throw new Error('Link inválido');
    return reportLink(slug, motivo, vetor, descricao);
  }

  if (notFound) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="text-center">
          <div className="text-5xl mb-4">🔗</div>
          <h1 className="text-xl font-semibold text-gray-700 mb-2">Link não encontrado</h1>
          <p className="text-gray-400 text-sm">Este link pode ter sido removido ou nunca existiu.</p>
        </div>
      </div>
    );
  }

  const tier = detail?.tier;

  // Screenshot do hop final (destino), extraída do resultado do urlscan
  let screenshotUrl: string | null = null;
  if (detail?.hops) {
    for (let i = detail.hops.length - 1; i >= 0; i--) {
      const hop = detail.hops[i];
      if (hop.statusHttp < 300) {
        const src = hop.analise?.sources as Record<string, Record<string, unknown>> | undefined;
        const u = src?.urlscan?.screenshotUrl;
        if (typeof u === 'string') screenshotUrl = u;
        break;
      }
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-gray-50">
      <div className="w-full max-w-md mb-6 flex items-center justify-center">
        <span className="text-sm font-semibold text-gray-400 tracking-wide">Lupa — Verificação de Segurança</span>
      </div>

      {(!detail || detail.status === 'pendente') && detail && (
        <PendingScreen urlOriginal={detail.urlOriginal} />
      )}

      {detail?.status === 'analisado' && tier === 'baixo' && (
        <LowRiskScreen detail={detail} screenshotUrl={screenshotUrl} onProceed={handleProceed} onBack={handleBack} onReport={handleReport} />
      )}

      {detail?.status === 'analisado' && tier === 'alto' && (
        <HighRiskScreen detail={detail} screenshotUrl={screenshotUrl} onProceed={handleProceed} onBack={handleBack} onReport={handleReport} />
      )}

      {detail?.status === 'analisado' && tier === 'critico' && (
        <CriticalRiskScreen detail={detail} screenshotUrl={screenshotUrl} onBack={handleBack} onReport={handleReport} />
      )}

      {detail?.status === 'erro' && (
        <div className="text-center max-w-md mx-auto px-4">
          <div className="text-5xl mb-4">⚠️</div>
          <h1 className="text-xl font-semibold text-gray-700 mb-2">Não foi possível analisar</h1>
          <p className="text-sm text-gray-500 mb-4">
            {detail.erroMensagem ?? 'Ocorreu um erro durante a análise desta URL.'}
          </p>
          <Button variant="secondary" onClick={handleBack}>← Voltar</Button>
        </div>
      )}

      <p className="mt-8 text-xs text-gray-300">Lupa · FATEC Indaiatuba</p>
    </div>
  );
}
