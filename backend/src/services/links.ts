import { pool } from '../db/pool';
import { enqueueAnalysis } from '../queues/analysisQueue';
import { generateSlug } from './slug';

export interface Link {
  id: string;
  usuario_id: string | null;
  slug: string;
  url_original: string;
  status: string;
  score_final: number | null;
  composicao_score: unknown;
  criado_em: Date;
}

const MAX_SLUG_ATTEMPTS = 5;
const UNIQUE_VIOLATION = '23505';

export async function createLink(urlOriginal: string, usuarioId: string | null = null): Promise<Link> {
  for (let attempt = 0; attempt < MAX_SLUG_ATTEMPTS; attempt += 1) {
    const slug = generateSlug();
    try {
      const result = await pool.query<Link>(
        `INSERT INTO links (slug, url_original, status, usuario_id)
         VALUES ($1, $2, 'pendente', $3)
         RETURNING *`,
        [slug, urlOriginal, usuarioId],
      );
      await enqueueAnalysis(result.rows[0].id);
      return result.rows[0];
    } catch (error) {
      const isUniqueViolation =
        typeof error === 'object' &&
        error !== null &&
        'code' in error &&
        (error as { code: string }).code === UNIQUE_VIOLATION;
      if (!isUniqueViolation) {
        throw error;
      }
      // Colisao de slug: tenta de novo com um novo slug aleatorio.
    }
  }
  throw new Error('Nao foi possivel gerar um slug unico apos varias tentativas');
}

export async function findLinkBySlug(slug: string): Promise<Link | null> {
  const result = await pool.query<Link>('SELECT * FROM links WHERE slug = $1', [slug]);
  return result.rows[0] ?? null;
}

export async function resetAndReanalyze(linkId: string): Promise<void> {
  await pool.query('DELETE FROM hops WHERE link_id = $1', [linkId]);
  await pool.query(
    `UPDATE links
     SET status = 'pendente', score_final = NULL, composicao_score = NULL,
         erro_mensagem = NULL, analisado_em = NULL
     WHERE id = $1`,
    [linkId],
  );
  await enqueueAnalysis(linkId);
}
