import crypto from 'crypto';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { getTier } from './scoring';

// Motivo = tipo de golpe (Quadro 5 do PTG: tipo_golpe). Vetor = vetor_distribuicao.
export const MOTIVOS = ['imita_instituicao', 'pede_dados', 'golpe_pix', 'baixa_arquivo', 'outro'] as const;
export const VETORES = ['whatsapp', 'sms', 'email', 'redes_sociais', 'outro', 'nao_sei'] as const;
export const DESCRICAO_MAX = 500;

export type Motivo = (typeof MOTIVOS)[number];
export type Vetor = (typeof VETORES)[number];

export function isMotivo(v: unknown): v is Motivo {
  return typeof v === 'string' && (MOTIVOS as readonly string[]).includes(v);
}
export function isVetor(v: unknown): v is Vetor {
  return typeof v === 'string' && (VETORES as readonly string[]).includes(v);
}

/** Remove caracteres de controle, normaliza espaços e valida o tamanho. value null = vazio. */
export function sanitizeDescricao(raw: unknown): { ok: true; value: string | null } | { ok: false } {
  if (raw === undefined || raw === null || raw === '') return { ok: true, value: null };
  if (typeof raw !== 'string') return { ok: false };
  // eslint-disable-next-line no-control-regex
  const cleaned = raw.replace(/[\u0000-\u0008\u000B-\u001F\u007F]/g, '').replace(/[ \t]+/g, ' ').trim();
  if (cleaned.length > DESCRICAO_MAX) return { ok: false };
  return { ok: true, value: cleaned || null };
}

/**
 * Identificador anônimo da sessão: HMAC-SHA256(segredo do servidor, ip | user-agent | dia).
 * Permite deduplicar sem guardar o IP em texto (LGPD) e não é reversível sem o segredo.
 * Muda a cada dia, então não serve para rastrear alguém por longos períodos.
 */
export function sessionHash(ip: string, userAgent: string, now: Date = new Date()): string {
  const day = now.toISOString().slice(0, 10);
  return crypto.createHmac('sha256', env.denunciaSessionSecret).update(`${ip}|${userAgent}|${day}`).digest('hex');
}

export type CriarResultado = 'criada' | 'duplicada' | 'nao_encontrado';

export async function criarDenuncia(
  slug: string,
  d: { sessao: string; motivo: Motivo; vetor: Vetor | null; descricao: string | null },
): Promise<CriarResultado> {
  const link = await pool.query<{ id: string }>('SELECT id FROM links WHERE slug = $1', [slug]);
  if (!link.rows.length) return 'nao_encontrado';

  // A denúncia NUNCA altera score nem status do link: só entra na fila de revisão humana.
  const ins = await pool.query(
    `INSERT INTO denuncias (link_id, sessao_anonima, motivo, vetor, descricao)
     VALUES ($1, $2, $3, $4, $5)
     ON CONFLICT (link_id, sessao_anonima) DO NOTHING`,
    [link.rows[0].id, d.sessao, d.motivo, d.vetor, d.descricao],
  );
  return ins.rowCount ? 'criada' : 'duplicada';
}

export interface DenunciaResumo {
  slug: string;
  urlOriginal: string;
  scoreFinal: number | null;
  tier: string | null;
  pendentes: number;
  total: number;
  emRevisao: boolean;
  motivos: Record<string, number>;
  vetores: Record<string, number>;
  descricoes: string[];
  ultimaEm: string;
  decisao: 'pendente' | 'confirmada' | 'descartada';
}

function contar(arr: (string | null)[] | null): Record<string, number> {
  const out: Record<string, number> = {};
  for (const v of arr ?? []) if (v) out[v] = (out[v] ?? 0) + 1;
  return out;
}

export async function listarParaRevisao(): Promise<DenunciaResumo[]> {
  const r = await pool.query(
    `SELECT l.slug, l.url_original, l.score_final,
            COUNT(*)::int AS total,
            (COUNT(*) FILTER (WHERE d.status = 'pendente'))::int AS pendentes,
            MAX(d.criado_em) AS ultima_em,
            array_agg(d.motivo) FILTER (WHERE d.status = 'pendente') AS motivos,
            array_agg(d.vetor) FILTER (WHERE d.status = 'pendente') AS vetores,
            (array_agg(d.descricao ORDER BY d.criado_em DESC)
               FILTER (WHERE d.status = 'pendente' AND d.descricao IS NOT NULL))[1:5] AS descricoes,
            (array_agg(d.status ORDER BY d.revisado_em DESC NULLS LAST))[1] AS ultimo_status
       FROM denuncias d
       JOIN links l ON l.id = d.link_id
      GROUP BY l.id
      ORDER BY (COUNT(*) FILTER (WHERE d.status = 'pendente')) DESC, MAX(d.criado_em) DESC
      LIMIT 200`,
  );
  return r.rows.map((row) => ({
    slug: row.slug,
    urlOriginal: row.url_original,
    scoreFinal: row.score_final,
    tier: row.score_final != null ? getTier(row.score_final) : null,
    pendentes: row.pendentes,
    total: row.total,
    emRevisao: row.pendentes >= env.denunciaLimiarRevisao,
    motivos: contar(row.motivos),
    vetores: contar(row.vetores),
    descricoes: row.descricoes ?? [],
    ultimaEm: row.ultima_em,
    decisao: row.pendentes > 0 ? 'pendente' : row.ultimo_status,
  }));
}

export async function revisarLink(slug: string, status: 'confirmada' | 'descartada', userId: string): Promise<number> {
  const r = await pool.query(
    `UPDATE denuncias SET status = $1, revisado_em = now(), revisado_por = $2
      WHERE status = 'pendente' AND link_id = (SELECT id FROM links WHERE slug = $3)`,
    [status, userId, slug],
  );
  return r.rowCount ?? 0;
}
