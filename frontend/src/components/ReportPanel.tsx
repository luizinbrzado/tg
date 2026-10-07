import { useEffect, useRef, useState } from 'react';
import { Button } from './ui';
import type { Motivo, Vetor, ReportResult } from '../lib/api';

export const MOTIVOS: { value: Motivo; label: string }[] = [
  { value: 'imita_instituicao', label: 'Imita um banco, órgão público ou loja' },
  { value: 'pede_dados', label: 'Pede senha, CPF ou dados de cartão' },
  { value: 'golpe_pix', label: 'Pede Pix, boleto ou pagamento' },
  { value: 'baixa_arquivo', label: 'Tenta baixar um arquivo ou aplicativo' },
  { value: 'outro', label: 'Outro motivo' },
];

export const VETORES: { value: Vetor; label: string }[] = [
  { value: 'whatsapp', label: 'WhatsApp' },
  { value: 'sms', label: 'SMS' },
  { value: 'email', label: 'E-mail' },
  { value: 'redes_sociais', label: 'Redes sociais' },
  { value: 'outro', label: 'Outro' },
  { value: 'nao_sei', label: 'Não sei' },
];

const DESCRICAO_MAX = 500;

type Tier = 'baixo' | 'alto' | 'critico';

// Texto de abertura muda conforme o tier: no risco baixo a denúncia é, na prática, um aviso de
// possível falso negativo; no crítico o sistema já bloqueou e a denúncia é discreta.
const ABERTURA: Record<Tier, string> = {
  baixo: 'Achou este link suspeito mesmo assim? Conte para nós',
  alto: 'Reportar este link',
  critico: 'Reportar este link',
};

export function ReportPanel({
  tier,
  onSubmit,
  triggerClassName = '',
}: {
  tier: Tier;
  onSubmit: (motivo: Motivo, vetor: Vetor | null, descricao: string) => Promise<ReportResult>;
  triggerClassName?: string;
}) {
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<'form' | 'sending' | 'done' | 'duplicate'>('form');
  const [motivo, setMotivo] = useState<Motivo | null>(null);
  const [vetor, setVetor] = useState<Vetor | null>(null);
  const [descricao, setDescricao] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const firstRadio = useRef<HTMLInputElement>(null);
  const triggerWrap = useRef<HTMLDivElement>(null);

  // Foco no primeiro campo ao abrir; Esc fecha (e devolve o foco ao botão).
  useEffect(() => {
    if (open && state === 'form') firstRadio.current?.focus();
  }, [open, state]);

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape' && state !== 'sending') close();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  function close() {
    setOpen(false);
    // devolve o foco ao botão de abertura assim que ele voltar ao DOM
    setTimeout(() => triggerWrap.current?.querySelector('button')?.focus(), 0);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!motivo || state === 'sending') return;
    setErro(null);
    setState('sending');
    try {
      const r = await onSubmit(motivo, vetor, descricao.trim());
      setState(r.status === 'duplicada' ? 'duplicate' : 'done');
    } catch (err) {
      // Nunca dizer "registrada" quando falhou: mostra o erro e deixa tentar de novo.
      setErro(err instanceof Error ? err.message : 'Não foi possível enviar a denúncia.');
      setState('form');
    }
  }

  if (state === 'done' || state === 'duplicate') {
    return (
      <div role="status" aria-live="polite" className="text-center text-sm text-green-700 bg-green-50 rounded-lg p-3">
        {state === 'done'
          ? '✓ Denúncia recebida. Obrigado! Ela entra numa fila de revisão — não altera o resultado desta análise automaticamente.'
          : '✓ Já recebemos uma denúncia sua para este link hoje. Obrigado!'}
      </div>
    );
  }

  if (!open) {
    return (
      <div ref={triggerWrap}>
        <Button
          variant="ghost"
          size="sm"
          className={`w-full ${triggerClassName}`}
          aria-expanded={false}
          onClick={() => setOpen(true)}
        >
          {ABERTURA[tier]}
        </Button>
      </div>
    );
  }

  return (
    <form
      onSubmit={submit}
      aria-labelledby="report-title"
      className="bg-white border border-gray-200 rounded-xl p-4 text-left shadow-sm"
    >
      <h2 id="report-title" className="text-sm font-semibold text-gray-800 mb-1">
        O que há de errado com este link?
      </h2>
      <p className="text-xs text-gray-500 mb-3">
        Sua denúncia ajuda a revisar este link. Não pedimos seus dados pessoais e ela não muda o resultado da análise por
        conta própria: uma pessoa revisa antes.
      </p>

      <fieldset className="mb-3">
        <legend className="text-xs font-medium text-gray-600 mb-1">Motivo (obrigatório)</legend>
        <div className="flex flex-col gap-1.5">
          {MOTIVOS.map((m, i) => (
            <label key={m.value} className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
              <input
                ref={i === 0 ? firstRadio : undefined}
                type="radio"
                name="motivo"
                value={m.value}
                checked={motivo === m.value}
                onChange={() => setMotivo(m.value)}
              />
              {m.label}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mb-3">
        <label htmlFor="report-vetor" className="text-xs font-medium text-gray-600 block mb-1">
          Onde você recebeu este link? (opcional)
        </label>
        <select
          id="report-vetor"
          value={vetor ?? ''}
          onChange={(e) => setVetor((e.target.value || null) as Vetor | null)}
          className="w-full text-sm border border-gray-300 rounded-lg px-2 py-1.5 bg-white"
        >
          <option value="">Prefiro não informar</option>
          {VETORES.map((v) => (
            <option key={v.value} value={v.value}>{v.label}</option>
          ))}
        </select>
      </div>

      <div className="mb-3">
        <label htmlFor="report-desc" className="text-xs font-medium text-gray-600 block mb-1">
          Detalhes (opcional)
        </label>
        <textarea
          id="report-desc"
          value={descricao}
          maxLength={DESCRICAO_MAX}
          rows={3}
          onChange={(e) => setDescricao(e.target.value)}
          className="w-full text-sm border border-gray-300 rounded-lg px-2 py-1.5"
          placeholder="Ex.: a mensagem dizia que eu tinha um Pix pendente"
        />
        <p className="text-xs text-gray-400 text-right">{descricao.length}/{DESCRICAO_MAX}</p>
      </div>

      {erro && (
        <p role="alert" className="text-sm text-red-600 mb-3">
          {erro}
        </p>
      )}

      <div className="flex gap-2">
        <Button type="submit" size="sm" variant="primary" className="flex-1" loading={state === 'sending'} disabled={!motivo}>
          {state === 'sending' ? 'Enviando…' : 'Enviar denúncia'}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={close} disabled={state === 'sending'}>
          Cancelar
        </Button>
      </div>
    </form>
  );
}
