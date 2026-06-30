import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { getLinkDetail, logEvent } from '../lib/api';
import type { LinkDetail } from '../lib/api';
import { Button, Card, ScoreBar } from '../components/ui';

const SOURCE_LABELS: Record<string, string> = {
  virustotal: 'VirusTotal',
  safe_browsing: 'Google Safe Browsing',
  urlscan: 'urlscan.io',
  phishtank_urlhaus: 'PhishTank / URLhaus',
  whois_ssl: 'WHOIS',
  lexical_br: 'Análise Léxica BR',
};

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

function LowRiskScreen({ detail, screenshotUrl, onProceed, onBack }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onProceed: () => void;
  onBack: () => void;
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
        <p className="text-sm text-gray-800 break-all">{detail.urlOriginal}</p>
        <div className="mt-3 flex items-center gap-2">
          <span className="text-xs text-gray-500">Score de risco:</span>
          <span className="text-lg font-bold text-green-600">{detail.scoreFinal ?? 0}/100</span>
        </div>
      </Card>

      {detail.fontes && (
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
      </div>
    </div>
  );
}

// ── Tela: risco alto ──────────────────────────────────────────────────────────

function HighRiskScreen({ detail, screenshotUrl, onProceed, onBack }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onProceed: () => void;
  onBack: () => void;
}) {
  const [countdown, setCountdown] = useState(3);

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
          <p className="text-sm text-gray-800 break-all">{detail.urlOriginal}</p>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-xs text-gray-500">Score de risco:</span>
            <span className="text-xl font-bold text-yellow-600">{detail.scoreFinal ?? 0}/100</span>
          </div>
        </div>

        {detail.fontes && (
          <div className="flex flex-col gap-2">
            {Object.entries(detail.fontes)
              .filter(([, f]) => f.score > 0)
              .map(([key, fonte]) => (
                <div key={key} className="bg-yellow-100 rounded-lg px-3 py-2 flex items-center gap-2">
                  <span className="text-yellow-600 text-sm">⚠</span>
                  <span className="text-xs text-yellow-800 flex-1">{SOURCE_LABELS[key] ?? key}</span>
                  <span className="text-xs font-medium text-yellow-700">{fonte.score}/{fonte.max}</span>
                </div>
              ))}
          </div>
        )}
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
      </div>
    </div>
  );
}

// ── Tela: risco crítico ───────────────────────────────────────────────────────

function CriticalRiskScreen({ detail, screenshotUrl, onBack, onReport }: {
  detail: LinkDetail;
  screenshotUrl?: string | null;
  onBack: () => void;
  onReport: () => void;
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
          <p className="text-sm text-gray-800 break-all">{detail.urlOriginal}</p>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-xs text-gray-500">Score de risco:</span>
            <span className="text-xl font-bold text-red-600">{detail.scoreFinal ?? 0}/100</span>
          </div>
        </div>

        {detail.fontes && (
          <div className="flex flex-col gap-2 mb-2">
            {Object.entries(detail.fontes)
              .filter(([, f]) => f.score > 0)
              .map(([key, fonte]) => (
                <div key={key} className="bg-red-100 rounded-lg px-3 py-2 flex items-center gap-2">
                  <span className="text-red-600 text-sm">✕</span>
                  <span className="text-xs text-red-800 flex-1">{SOURCE_LABELS[key] ?? key}</span>
                  <span className="text-xs font-medium text-red-700">{fonte.score}/{fonte.max}</span>
                </div>
              ))}
          </div>
        )}
      </div>

      <div className="flex flex-col gap-2">
        <Button variant="secondary" size="lg" className="w-full" onClick={onBack}>
          ← Voltar
        </Button>
        <Button variant="ghost" size="sm" className="w-full text-red-500 hover:text-red-600" onClick={onReport}>
          Reportar este link
        </Button>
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

  async function handleReport() {
    if (!slug) return;
    await logEvent(slug, 'clique_denunciar').catch(() => {});
    alert('Denúncia registrada. Obrigado por contribuir com a segurança!');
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

  // Screenshot do hop final (destino), se disponível via urlscan
  const screenshotUrl = detail?.hops
    .slice()
    .reverse()
    .find((h) => h.statusHttp < 300)
    ?.analise?.sources?.urlscan?.screenshotUrl as string | null | undefined;

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-gray-50">
      <div className="w-full max-w-md mb-6 flex items-center justify-center gap-2 text-gray-400">
        <span className="text-xl">🔍</span>
        <span className="text-sm font-medium">Lupa — Verificação de Segurança</span>
      </div>

      {(!detail || detail.status === 'pendente') && detail && (
        <PendingScreen urlOriginal={detail.urlOriginal} />
      )}

      {detail?.status === 'analisado' && tier === 'baixo' && (
        <LowRiskScreen detail={detail} screenshotUrl={screenshotUrl} onProceed={handleProceed} onBack={handleBack} />
      )}

      {detail?.status === 'analisado' && tier === 'alto' && (
        <HighRiskScreen detail={detail} screenshotUrl={screenshotUrl} onProceed={handleProceed} onBack={handleBack} />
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

      <p className="mt-8 text-xs text-gray-300">
        Análise por Lupa — TG FATEC Indaiatuba
      </p>
    </div>
  );
}
