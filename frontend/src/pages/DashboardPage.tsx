import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { createLink, getUserLinks, deleteLink } from '../lib/api';
import type { LinkSummary } from '../lib/api';
import { clearSession, getEmail } from '../lib/auth';
import { Button, Card, Input, Badge, CopyButton } from '../components/ui';

export default function DashboardPage() {
  const [url, setUrl] = useState('');
  const [links, setLinks] = useState<LinkSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState('');
  const [created, setCreated] = useState<LinkSummary | null>(null);
  const navigate = useNavigate();
  const email = getEmail();

  useEffect(() => {
    let cancelled = false;

    async function load() {
      const data = await getUserLinks().catch(() => [] as LinkSummary[]);
      if (!cancelled) {
        setLinks(data);
        setFetching(false);
      }
      return data;
    }

    load().then((data) => {
      if (!data.some((l) => l.status === 'pendente')) return;

      // Atualiza a lista a cada 8s enquanto houver links pendentes
      const interval = setInterval(async () => {
        const updated = await load();
        if (!updated.some((l) => l.status === 'pendente')) clearInterval(interval);
      }, 8000);

      return () => clearInterval(interval);
    });

    return () => { cancelled = true; };
  }, []);

  function logout() {
    clearSession();
    navigate('/');
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!url.trim()) return;
    setError('');
    setLoading(true);
    setCreated(null);
    try {
      const link = await createLink(url.trim());
      setCreated(link);
      setUrl('');
      setLinks((prev) => [link, ...prev]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao criar link');
    } finally {
      setLoading(false);
    }
  }

  function copyToClipboard(text: string) {
    navigator.clipboard.writeText(text);
  }

  return (
    <div className="min-h-screen p-4 md:p-8 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🔍</span>
          <span className="text-xl font-bold text-gray-900">Lupa</span>
        </div>
        <div className="flex items-center gap-3 text-sm text-gray-500">
          <span>{email}</span>
          <Button variant="ghost" size="sm" onClick={logout}>Sair</Button>
        </div>
      </div>

      {/* Criar link */}
      <Card className="p-6 mb-6">
        <h2 className="text-base font-semibold text-gray-900 mb-4">Encurtar e analisar URL</h2>
        <form onSubmit={handleCreate} className="flex gap-3">
          <Input
            className="flex-1"
            type="url"
            placeholder="https://exemplo.com/link-longo"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            required
          />
          <Button type="submit" loading={loading}>
            Encurtar
          </Button>
        </form>

        {error && (
          <div className="mt-3 bg-red-50 border border-red-200 rounded-lg px-3 py-2 text-sm text-red-600">
            {error}
          </div>
        )}

        {created && (
          <div className="mt-4 bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-sm text-blue-700 font-medium mb-2">Link criado! Análise em andamento...</p>
            <div className="flex items-center gap-2">
              <code className="flex-1 text-sm bg-white border border-blue-200 rounded px-3 py-1.5 text-blue-800">
                {created.shortUrl}
              </code>
              <Button variant="secondary" size="sm" onClick={() => copyToClipboard(created.shortUrl)}>
                Copiar
              </Button>
              <Link to={`/links/${created.slug}`}>
                <Button variant="ghost" size="sm">Ver análise</Button>
              </Link>
            </div>
          </div>
        )}
      </Card>

      {/* Lista de links */}
      <Card>
        <div className="p-4 border-b border-gray-100">
          <h2 className="text-base font-semibold text-gray-900">Seus links</h2>
        </div>

        {fetching ? (
          <div className="p-8 text-center text-gray-400 text-sm">Carregando...</div>
        ) : links.length === 0 ? (
          <div className="p-8 text-center text-gray-400 text-sm">
            Nenhum link ainda. Crie o primeiro acima!
          </div>
        ) : (
          <div className="divide-y divide-gray-50">
            {links.map((link) => (
              <div key={link.slug} className="flex items-center gap-4 p-4 hover:bg-gray-50 transition-colors">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <code className="text-sm font-medium text-blue-600">
                      /{link.slug}
                    </code>
                    <CopyButton text={link.shortUrl} />
                    <Badge tier={link.tier} />
                    {link.scoreFinal != null && (
                      <span className="text-xs text-gray-400">score {link.scoreFinal}/100</span>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 truncate">{link.urlOriginal}</p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    link.status === 'analisado'
                      ? 'bg-green-50 text-green-600'
                      : link.status === 'erro'
                      ? 'bg-red-50 text-red-600'
                      : 'bg-gray-50 text-gray-500'
                  }`}>
                    {link.status}
                  </span>
                  <Button
                    variant="danger-outline"
                    size="sm"
                    onClick={async () => {
                      if (!confirm('Remover este link permanentemente?')) return;
                      await deleteLink(link.slug);
                      setLinks((prev) => prev.filter((l) => l.slug !== link.slug));
                    }}
                  >
                    Remover
                  </Button>
                  <Link to={`/links/${link.slug}`}>
                    <Button variant="ghost" size="sm">Detalhes</Button>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
