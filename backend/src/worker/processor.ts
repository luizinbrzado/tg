import { Job } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';

const MOCK_SCORE = 50;

const MOCK_COMPOSITION = {
  virustotal: { score: 0, max: 25, status: 'pending' },
  safe_browsing: { score: 0, max: 20, status: 'pending' },
  urlscan: { score: 0, max: 20, status: 'pending' },
  phishtank_urlhaus: { score: 0, max: 15, status: 'pending' },
  lexical_br: { score: 0, max: 15, status: 'pending' },
  whois_ssl: { score: 0, max: 10, status: 'pending' },
  mock: true,
};

export async function processAnalysisJob(job: Job<AnalysisJobData>): Promise<void> {
  const { linkId } = job.data;
  logger.info({ jobId: job.id, linkId }, 'Iniciando analise do link');

  const result = await pool.query(
    `UPDATE links
     SET status = 'analisado', score_final = $1, composicao_score = $2
     WHERE id = $3
     RETURNING slug`,
    [MOCK_SCORE, JSON.stringify(MOCK_COMPOSITION), linkId],
  );

  if (result.rowCount === 0) {
    throw new Error(`Link nao encontrado para analise: ${linkId}`);
  }

  logger.info({ jobId: job.id, linkId, slug: result.rows[0].slug }, 'Analise concluida (mock)');
}
