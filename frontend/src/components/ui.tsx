import { useState } from 'react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function LupaLogo({ className }: { className?: string }) {
  return (
    <div className={cn('flex items-center gap-2', className)}>
      <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <circle cx="9" cy="9" r="6" />
        <line x1="14" y1="14" x2="20" y2="20" />
      </svg>
      <span className="text-lg font-bold tracking-tight">Lupa</span>
    </div>
  );
}

// ── Componentes base ──────────────────────────────────────────────────────────

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'danger' | 'danger-outline' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
}) {
  return (
    <button
      disabled={loading || props.disabled}
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:opacity-50 cursor-pointer',
        {
          'bg-blue-600 text-white hover:bg-blue-700': variant === 'primary',
          'bg-gray-100 text-gray-700 hover:bg-gray-200': variant === 'secondary',
          'bg-red-600 text-white hover:bg-red-700': variant === 'danger',
          'border border-red-300 text-red-500 hover:bg-red-50': variant === 'danger-outline',
          'text-gray-600 hover:bg-gray-100': variant === 'ghost',
        },
        {
          'px-3 py-1.5 text-sm': size === 'sm',
          'px-4 py-2 text-sm': size === 'md',
          'px-5 py-2.5 text-base': size === 'lg',
        },
        className,
      )}
      {...props}
    >
      {loading && (
        <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
        </svg>
      )}
      {children}
    </button>
  );
}

export function Input({
  label,
  error,
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & {
  label?: string;
  error?: string;
}) {
  return (
    <div className="flex flex-col gap-1">
      {label && <label className="text-sm font-medium text-gray-700">{label}</label>}
      <input
        className={cn(
          'border rounded-lg px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition',
          error ? 'border-red-400' : 'border-gray-300',
          className,
        )}
        {...props}
      />
      {error && <p className="text-xs text-red-500">{error}</p>}
    </div>
  );
}

export function Card({
  children,
  className,
}: { children: React.ReactNode; className?: string }) {
  return (
    <div className={cn('bg-white rounded-xl border border-gray-200 shadow-sm', className)}>
      {children}
    </div>
  );
}

export function Badge({ tier }: { tier: 'baixo' | 'alto' | 'critico' | null }) {
  if (!tier) return <span className="text-xs text-gray-400">—</span>;
  return (
    <span
      className={cn('inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium', {
        'bg-green-100 text-green-700': tier === 'baixo',
        'bg-yellow-100 text-yellow-700': tier === 'alto',
        'bg-red-100 text-red-700': tier === 'critico',
      })}
    >
      {tier === 'baixo' ? 'Baixo' : tier === 'alto' ? 'Alto' : 'Crítico'}
    </span>
  );
}

export function CopyButton({ text, className }: { text: string; className?: string }) {
  const [copied, setCopied] = useState(false);

  function handleCopy() {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }

  return (
    <button
      onClick={handleCopy}
      title="Copiar link"
      className={cn(
        'inline-flex items-center px-2 py-1 rounded text-xs transition-colors cursor-pointer',
        copied
          ? 'bg-green-100 text-green-700'
          : 'bg-gray-100 text-gray-500 hover:bg-gray-200 hover:text-gray-700',
        className,
      )}
    >
      {copied ? '✓ Copiado' : 'Copiar'}
    </button>
  );
}

export type Tier = 'baixo' | 'alto' | 'critico';

// Limiares do backend (scoring.ts: TIER_THRESHOLDS). O hop é pintado pelo risco DELE, não por uma cor fixa.
export function tierFromScore(score: number): Tier {
  if (score >= 80) return 'critico';
  if (score >= 50) return 'alto';
  return 'baixo';
}

export const TIER_TONE: Record<Tier, { box: string; score: string; marker: string }> = {
  baixo:   { box: 'bg-green-50 border border-green-100',   score: 'text-green-600',  marker: 'text-green-500' },
  alto:    { box: 'bg-yellow-50 border border-yellow-100', score: 'text-yellow-600', marker: 'text-yellow-500' },
  critico: { box: 'bg-red-50 border border-red-100',       score: 'text-red-500',    marker: 'text-red-400' },
};

// Cor do número "pontos/teto" de uma fonte: proporcional ao quanto da fonte foi usado (igual à barra).
export function ratioTextClass(score: number, max: number): string {
  const pct = max > 0 ? (score / max) * 100 : 0;
  if (score <= 0) return 'text-gray-300';
  return pct >= 50 ? 'text-red-500 font-medium' : 'text-yellow-600 font-medium';
}

export function ScoreBar({ score, max }: { score: number; max: number }) {
  const pct = max > 0 ? Math.round((score / max) * 100) : 0;
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={cn('h-full rounded-full transition-all', {
            'bg-green-400': pct === 0,
            'bg-yellow-400': pct > 0 && pct < 50,
            'bg-red-500': pct >= 50,
          })}
          style={{ width: `${pct || 2}%` }}
        />
      </div>
      <span className="text-xs text-gray-400 w-10 text-right tabular-nums">
        {score}/{max}
      </span>
    </div>
  );
}
