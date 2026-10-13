import { env } from '../config/env'; // garante carregamento do dotenv antes de tudo
import { Worker } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';
import { processAnalysisJob } from './processor';
import { startReanalysisScheduler } from './reanalysis';

function humanizeError(err: unknown): string {
  const msg = err instanceof Error ? err.message : String(err);
  if (msg.includes('Timeout') || msg.includes('timeout')) return 'A URL não respondeu dentro do prazo (timeout)';
  if (msg.includes('ECONNREFUSED')) return 'Conexão recusada pelo servidor';
  if (msg.includes('ENOTFOUND') || msg.includes('getaddrinfo')) return 'Domínio não encontrado (DNS)';
  if (msg.includes('ECONNRESET')) return 'Conexão encerrada inesperadamente';
  if (msg.includes('Link nao encontrado')) return 'Link removido antes de ser analisado';
  return `Erro durante a análise: ${msg.slice(0, 120)}`;
}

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

  // Após esgotar todas as tentativas, marca o link como 'erro' e persiste o motivo
  // para que a UI exiba uma mensagem útil ao usuário.
  if (job && (job.attemptsMade ?? 0) >= (job.opts?.attempts ?? 1)) {
    const motivo = humanizeError(err);
    pool
      .query(
        "UPDATE links SET status = 'erro', erro_mensagem = $2 WHERE id = $1 AND status = 'pendente'",
        [job.data.linkId, motivo],
      )
      .catch((e) => logger.error({ linkId: job.data.linkId, e }, 'Falha ao atualizar status para erro'));
  }
});

logger.info('Worker de analise iniciado, aguardando jobs...');

if (env.reanalysisEnabled) {
  startReanalysisScheduler();
} else {
  logger.info('Reanalise automatica desligada (fora do escopo do PTG; REANALYSIS_ENABLED=true para ligar)');
}

async function shutdown(): Promise<void> {
  logger.info('Encerrando worker...');
  await worker.close();
  process.exit(0);
}

process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
