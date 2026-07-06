import { pool } from '../db/pool';
import { logger } from '../logger';
import { resetAndReanalyze } from '../services/links';

const INTERVAL_DAYS = parseInt(process.env.REANALYSIS_INTERVAL_DAYS ?? '7', 10);
const CHECK_INTERVAL_MS = 24 * 60 * 60 * 1000;

async function runReanalysis(): Promise<void> {
  const result = await pool.query<{ id: string; slug: string }>(
    `SELECT id, slug FROM links
     WHERE status = 'analisado'
       AND composicao_score->>'tier' IN ('alto', 'critico')
       AND (analisado_em IS NULL OR analisado_em < now() - make_interval(days => $1))
     LIMIT 50`,
    [INTERVAL_DAYS],
  );

  if (result.rows.length === 0) return;

  logger.info(
    { count: result.rows.length, intervalDays: INTERVAL_DAYS },
    'Reanalise automatica: enfileirando links expirados',
  );

  for (const link of result.rows) {
    await resetAndReanalyze(link.id);
    logger.info({ linkId: link.id, slug: link.slug }, 'Reanalise automatica enfileirada');
  }
}

export function startReanalysisScheduler(): void {
  runReanalysis().catch((err) =>
    logger.error({ err }, 'Erro na reanalise automatica inicial'),
  );

  setInterval(() => {
    runReanalysis().catch((err) =>
      logger.error({ err }, 'Erro na reanalise automatica agendada'),
    );
  }, CHECK_INTERVAL_MS);

  logger.info({ intervalDays: INTERVAL_DAYS }, 'Scheduler de reanalise iniciado (alto/critico a cada 24h)');
}
