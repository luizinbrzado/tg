import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge, Button, Card, LupaLogo } from '../components/ui';
import { UrlDisplay } from '../components/UrlDisplay';
import { MOTIVOS, VETORES } from '../components/ReportPanel';
import { getAdminDenuncias, reviewDenuncia } from '../lib/api';
import type { DenunciaResumo } from '../lib/api';

const motivoLabel = (v: string) => MOTIVOS.find((m) => m.value === v)?.label ?? v;
const vetorLabel = (v: string) => VETORES.find((m) => m.value === v)?.label ?? v;

function Contagem({ dados, label }: { dados: Record<string, number>; label: (k: string) => string }) {
  const itens = Object.entries(dados).sort((a, b) => b[1] - a[1]);
  if (!itens.length) return <span className="text-gray-400">—</span>;
  return <>{itens.map(([k, n]) => `${label(k)} (${n})`).join(' · ')}</>;
}

export default function AdminDenunciasPage() {
  const [dados, setDados] = useState<{ limiar: number; links: DenunciaResumo[] } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState<string | null>(null);

  const carregar = useCallback(async () => {
    try {
      setDados(await getAdminDenuncias());
      setErro(null);
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao carregar');
    }
  }, []);

  useEffect(() => { carregar(); }, [carregar]);

  async function decidir(slug: string, status: 'confirmada' | 'descartada') {
    setOcupado(slug);
    try {
      await reviewDenuncia(slug, status);
      await carregar();
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao salvar decisão');
    } finally {
      setOcupado(null);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-4 md:p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <LupaLogo className="text-gray-800" />
          <Link to="/dashboard" className="text-sm text-blue-600 hover:underline">← Voltar ao painel</Link>
        </div>

        <h1 className="text-lg font-semibold text-gray-800 mb-1">Denúncias para revisão</h1>
        <p className="text-sm text-gray-500 mb-4">
          Denúncia não altera o score: ela só sinaliza para revisão. Links com {dados?.limiar ?? '—'} ou mais denúncias
          de sessões distintas aparecem como <strong>em revisão</strong>. Só denúncias <strong>confirmadas</strong> entram no dataset.
        </p>

        {erro && <p role="alert" className="text-sm text-red-600 mb-4">{erro}</p>}
        {!dados && !erro && <p className="text-sm text-gray-400">Carregando…</p>}
        {dados && dados.links.length === 0 && (
          <Card className="p-6 text-sm text-gray-500">Nenhuma denúncia recebida ainda.</Card>
        )}

        <div className="flex flex-col gap-3">
          {dados?.links.map((l) => (
            <Card key={l.slug} className="p-4">
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="min-w-0">
                  {/* Nunca clicável: o revisor não deve abrir um site possivelmente malicioso sem querer */}
                  <UrlDisplay url={l.urlOriginal} />
                </div>
                <div className="flex flex-col items-end gap-1 shrink-0">
                  <Badge tier={l.tier as 'baixo' | 'alto' | 'critico' | null} />
                  <span className="text-xs text-gray-400">score {l.scoreFinal ?? '—'}</span>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 mb-2 text-xs">
                {l.emRevisao && l.decisao === 'pendente' && (
                  <span className="px-2 py-0.5 rounded-full bg-orange-100 text-orange-700 font-medium">Em revisão</span>
                )}
                {l.decisao === 'confirmada' && <span className="px-2 py-0.5 rounded-full bg-red-100 text-red-700 font-medium">Confirmada</span>}
                {l.decisao === 'descartada' && <span className="px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 font-medium">Descartada</span>}
                <span className="text-gray-500">
                  {l.pendentes} pendente(s) · {l.total} no total · última em {new Date(l.ultimaEm).toLocaleString('pt-BR')}
                </span>
              </div>

              <dl className="text-xs text-gray-600 grid gap-1 mb-2">
                <div><dt className="inline font-medium">Motivos: </dt><dd className="inline"><Contagem dados={l.motivos} label={motivoLabel} /></dd></div>
                <div><dt className="inline font-medium">Recebido por: </dt><dd className="inline"><Contagem dados={l.vetores} label={vetorLabel} /></dd></div>
              </dl>

              {l.descricoes.length > 0 && (
                <ul className="text-xs text-gray-600 bg-gray-50 rounded-lg p-2 mb-2 list-disc list-inside">
                  {/* Texto livre de usuário anônimo: renderizado como texto (React escapa), nunca como HTML */}
                  {l.descricoes.map((d, i) => <li key={i} className="break-words">{d}</li>)}
                </ul>
              )}

              {l.pendentes > 0 && (
                <div className="flex gap-2 justify-end">
                  <Button size="sm" variant="secondary" loading={ocupado === l.slug} onClick={() => decidir(l.slug, 'descartada')}>
                    Descartar
                  </Button>
                  <Button size="sm" variant="danger" loading={ocupado === l.slug} onClick={() => decidir(l.slug, 'confirmada')}>
                    Confirmar golpe
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
