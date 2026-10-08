import { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { getLinkDetail, retryLink, deleteLink } from '../lib/api';
import type { LinkDetail } from '../lib/api';
import { Badge, Card, ScoreBar, Button, CopyButton, LupaLogo, TIER_TONE, tierFromScore, ratioTextClass } from '../components/ui';
import { UrlDisplay } from '../components/UrlDisplay';

const SOURCE_LABELS: Record<string, string> = {
  virustotal: 'VirusTotal',
  safe_browsing: 'Google Safe Browsing',
  urlscan: 'urlscan.io',
  phishtank_urlhaus: 'PhishTank / URLhaus',
  whois_ssl: 'WHOIS / SSL',
  lexical_br: 'Análise Léxica BR',
};

function TierBanner({ tier, score }: { tier: string | null; score: number | null }) {
  if (!tier || score == null) return null;
  const configs = {
    baixo: { border: 'border-green-200 bg-green-50', text: 'text-green-700', dot: 'bg-green-500', label: 'Risco Baixo' },
    alto:  { border: 'border-yellow-200 bg-yellow-50', text: 'text-yellow-700', dot: 'bg-yellow-400', label: 'Risco Alto' },
    critico: { border: 'border-red-200 bg-red-50', text: 'text-red-700', dot: 'bg-red-500', label: 'Risco Crítico' },
  };
  const c = configs[tier as keyof typeof configs];
  if (!c) return null;

  return (
    <div className={`border rounded-xl p-4 flex items-center gap-3 ${c.border}`}>
      <div className={`w-2.5 h-2.5 rounded-full shrink-0 ${c.dot}`} />
      <div>
        <p className={`font-semibold text-sm ${c.text}`}>{c.label}</p>
        <p className={`text-xs ${c.text} opacity-75`}>Score: {score}/100</p>
      </div>
    </div>
  );
}

export default function LinkDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<LinkDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retrying, setRetrying] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!slug) return;
    let cancelled = false;

    async function load() {
      try {
        const d = await getLinkDetail(slug!);
        if (!cancelled) setDetail(d);
        return d.status;
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : 'Erro');
        return 'erro';
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load().then((status) => {
      if (status !== 'pendente') return;
      const interval = setInterval(async () => {
        const s = await load();
        if (s !== 'pendente') clearInterval(interval);
      }, 5000);
      return () => clearInterval(interval);
    });

    return () => { cancelled = true; };
  }, [slug]);

  async function handleRetry() {
    if (!slug) return;
    setRetrying(true);
    try {
      await retryLink(slug);
      const updated = await getLinkDetail(slug);
      setDetail(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro ao reanalisar');
    } finally {
      setRetrying(false);
    }
  }

  async function handleDelete() {
    if (!slug || !confirm('Remover este link permanentemente?')) return;
    setDeleting(true);
    try {
      await deleteLink(slug);
      navigate('/dashboard');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erro ao remover');
      setDeleting(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-gray-400 text-sm bg-gray-50">
        Carregando análise...
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <p className="text-red-500 mb-4 text-sm">{error || 'Link não encontrado'}</p>
          <Link to="/dashboard"><Button variant="secondary">Voltar</Button></Link>
        </div>
      </div>
    );
  }

  const tier = detail.tier as 'baixo' | 'alto' | 'critico' | null;

  return (
    <div className="min-h-screen bg-gray-50 p-4 md:p-8">
      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <Link to="/dashboard">
              <Button variant="ghost" size="sm">← Dashboard</Button>
            </Link>
            <LupaLogo className="text-gray-700" />
            <span className="text-sm text-gray-400 font-mono">/{detail.slug}</span>
          </div>
          <Button variant="danger-outline" size="sm" loading={deleting} onClick={handleDelete}>
            Remover
          </Button>
        </div>

        {/* Status banners */}
        {detail.status === 'analisado' && (
          <div className="mb-4 flex items-center gap-3">
            <div className="flex-1">
              <TierBanner tier={detail.tier} score={detail.scoreFinal} />
            </div>
            <Button variant="ghost" size="sm" loading={retrying} onClick={handleRetry}>
              ↺ Reanalisar
            </Button>
          </div>
        )}

        {detail.status === 'erro' && (
          <div className="mb-4 bg-red-50 border border-red-200 rounded-xl p-4">
            <p className="font-semibold text-red-700 text-sm mb-1">Análise falhou</p>
            <p className="text-sm text-red-600 mb-3">
              {detail.erroMensagem ?? 'Ocorreu um erro inesperado durante a análise.'}
            </p>
            <div className="flex gap-2">
              <Button variant="primary" size="sm" loading={retrying} onClick={handleRetry}>
                Tentar novamente
              </Button>
              <Button variant="danger" size="sm" loading={deleting} onClick={handleDelete}>
                Remover link
              </Button>
            </div>
          </div>
        )}

        {detail.status === 'pendente' && (
          <div className="mb-4 bg-blue-50 border border-blue-200 rounded-xl p-4 text-sm text-blue-700">
            Análise em andamento...
          </div>
        )}

        {/* Info do link */}
        <Card className="p-4 mb-4">
          <div className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5 text-sm">
            <span className="text-gray-400">URL original</span>
            {detail.tier === 'baixo' ? (
              <a href={detail.urlOriginal} target="_blank" rel="noreferrer"
                className="text-blue-600 hover:underline truncate">{detail.urlOriginal}</a>
            ) : (
              // Risco alto/crítico: nunca clicável (evita abrir o site malicioso sem passar pela tela de fricção)
              <UrlDisplay url={detail.urlOriginal} />
            )}

            <span className="text-gray-400">URL curta</span>
            <div className="flex items-center gap-2">
              <span className="font-mono text-gray-700 text-xs">{detail.shortUrl}</span>
              <CopyButton text={detail.shortUrl} />
            </div>

            <span className="text-gray-400">Status</span>
            <span className="text-gray-700">{detail.status}</span>

            <span className="text-gray-400">Hops</span>
            <span className="text-gray-700">{detail.totalHops ?? '—'}</span>

            <span className="text-gray-400">Risco</span>
            <Badge tier={tier} />
          </div>
        </Card>

        {/* Fontes */}
        {detail.fontes && (
          <Card className="p-4 mb-4">
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">Fontes de análise</h3>
            <div className="flex flex-col gap-3">
              {Object.entries(detail.fontes).map(([key, fonte]) => (
                <div key={key}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-gray-600">{SOURCE_LABELS[key] ?? key}</span>
                    <span className={`tabular-nums ${ratioTextClass(fonte.score, fonte.max)}`}>
                      {fonte.score}/{fonte.max}
                    </span>
                  </div>
                  <ScoreBar score={fonte.score} max={fonte.max} />
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Cadeia de hops */}
        {detail.hops.length > 0 && (
          <Card className="p-4">
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">Cadeia de redirecionamentos</h3>
            <div className="flex flex-col gap-2">
              {detail.hops.map((hop) => {
                const isRedirect = hop.statusHttp >= 300 && hop.statusHttp < 400;
                const isCritical = hop.sequencia === detail.hopCritico && (detail.scoreFinal ?? 0) > 0;
                const tone = TIER_TONE[tierFromScore(hop.scoreParcial)];
                return (
                  <div
                    key={hop.sequencia}
                    className={`border rounded-lg p-3 text-sm ${
                      isCritical ? tone.box : 'border-gray-100 bg-white'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className={`shrink-0 text-xs font-mono px-1.5 py-0.5 rounded ${
                          isRedirect ? 'bg-yellow-100 text-yellow-700' : 'bg-green-100 text-green-700'
                        }`}>
                          {hop.statusHttp}
                        </span>
                        <span className="text-gray-500 truncate text-xs">{hop.url}</span>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {isCritical && (
                          <span className={`text-xs px-1.5 py-0.5 rounded bg-white/70 ${tone.score}`}>pior hop</span>
                        )}
                        <span className={`text-xs tabular-nums ${hop.scoreParcial > 0 ? `${tone.score} font-medium` : 'text-gray-300'}`}>
                          {hop.scoreParcial}/100
                        </span>
                      </div>
                    </div>

                    {hop.analise?.sources && (
                      <div className="grid grid-cols-3 gap-x-4 gap-y-0.5 text-xs text-gray-400">
                        {Object.entries(hop.analise.sources as Record<string, { score: number }>).map(([src, val]) => (
                          <span key={src}>
                            {SOURCE_LABELS[src]?.split(' ')[0] ?? src}:{' '}
                            <span className={val.score > 0 ? `${tone.score} font-medium` : ''}>
                              {val.score}
                            </span>
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
