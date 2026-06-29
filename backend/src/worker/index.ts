import '../config/env'; // garante carregamento do dotenv antes de tudo
import { Worker } from 'bullmq';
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
});

logger.info('Worker de analise iniciado, aguardando jobs...');

async function shutdown(): Promise<void> {
  logger.info('Encerrando worker...');
  await worker.close();
  process.exit(0);
}

process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
