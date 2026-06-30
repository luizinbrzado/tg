import '../config/env'; // garante carregamento do dotenv antes de tudo
import { Worker } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';
import { processAnalysisJob } from './processor';

const redisUrl = new URL(process.env.REDIS_URL!);
const connection = {
  host: redisUrl.hostname,
  port: Number(redisUrl.port) || 6379,
};

const worker = new Worker<AnalysisJobData>('analysis', processAnalysisJob, {
  connection,
  concurrency: 2,
});

worker.on('completed', (job) => {
  logger.info({ jobId: job.id, linkId: job.data.linkId }, 'Job concluido com sucesso');
});

worker.on('failed', (job, err) => {
  logger.error({ jobId: job?.id, linkId: job?.data.linkId, err }, 'Job falhou');

  // Atualiza o status para 'erro' quando o job esgotou todas as tentativas,
  // evitando que o link fique eternamente em 'pendente' na UI.
  if (job && (job.attemptsMade ?? 0) >= (job.opts?.attempts ?? 1)) {
    pool
      .query("UPDATE links SET status = 'erro' WHERE id = $1 AND status = 'pendente'", [
        job.data.linkId,
      ])
      .catch((e) => logger.error({ linkId: job.data.linkId, e }, 'Falha ao atualizar status para erro'));
  }
});

logger.info('Worker de analise iniciado, aguardando jobs...');

async function shutdown(): Promise<void> {
  logger.info('Encerrando worker...');
  await worker.close();
  process.exit(0);
}

process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
