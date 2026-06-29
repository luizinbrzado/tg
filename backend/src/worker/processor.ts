import { Job } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';
import { followRedirects } from '../services/redirects';
import { persistHops } from '../services/hops';

export async function processAnalysisJob(job: Job<AnalysisJobData>): Promise<void> {
  const { linkId } = job.data;
  logger.info({ jobId: job.id, linkId }, 'Iniciando analise do link');

  const linkResult = await pool.query<{ url_original: string }>(
    'SELECT url_original FROM links WHERE id = $1',
    [linkId],
  );

  if (linkResult.rowCount === 0) {
    throw new Error(`Link nao encontrado para analise: ${linkId}`);
  }

  const { url_original } = linkResult.rows[0];
  const hops = await followRedirects(url_original);

  await persistHops(linkId, hops);

  // score real vem nos marcos 4-7; por ora cada hop fica com scoreParcial = 0
  const scoreMax = hops.length > 0 ? Math.max(...hops.map((h) => h.scoreParcial)) : 0;

  const composicao = {
    total_hops: hops.length,
    hop_critico: hops.find((h) => h.scoreParcial === scoreMax)?.sequencia ?? 0,
    fontes: {
      virustotal: { score: 0, max: 25, status: 'pendente' },
      safe_browsing: { score: 0, max: 20, status: 'pendente' },
      urlscan: { score: 0, max: 20, status: 'pendente' },
      phishtank_urlhaus: { score: 0, max: 15, status: 'pendente' },
      lexical_br: { score: 0, max: 15, status: 'pendente' },
      whois_ssl: { score: 0, max: 10, status: 'pendente' },
    },
  };

  const updateResult = await pool.query(
    `UPDATE links
     SET status = 'analisado', score_final = $1, composicao_score = $2
     WHERE id = $3
     RETURNING slug`,
    [scoreMax, JSON.stringify(composicao), linkId],
  );

  logger.info(
    {
      jobId: job.id,
      linkId,
      slug: updateResult.rows[0].slug,
      hops: hops.length,
      scoreMax,
    },
    'Analise concluida',
  );
}
