import { Job } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';
import { followRedirects, HopResult } from '../services/redirects';
import { persistHops } from '../services/hops';
import { analyzeWithVirusTotal, VtResult } from '../services/virusTotal';

async function analyzeHop(hop: HopResult): Promise<void> {
  const vt = await analyzeWithVirusTotal(hop.url);

  hop.scoreParcial = vt.score;
  hop.analise = {
    sources: {
      virustotal: vt,
    },
  };
}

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

  // analisa cada hop (rate limiting do VT é respeitado internamente)
  for (const hop of hops) {
    await analyzeHop(hop);
  }

  await persistHops(linkId, hops);

  const scoreMax = hops.length > 0 ? Math.max(...hops.map((h) => h.scoreParcial)) : 0;
  const hopCritico = hops.find((h) => h.scoreParcial === scoreMax);

  // agrega por fonte: pega o pior resultado de cada fonte ao longo da cadeia
  const vtScores = hops
    .map((h) => (h.analise as { sources?: { virustotal?: VtResult } })?.sources?.virustotal)
    .filter(Boolean) as VtResult[];

  const vtWorst = vtScores.reduce(
    (acc, r) => (r.score > acc.score ? r : acc),
    vtScores[0] ?? { score: 0, status: 'unavailable' as const, malicious: 0, suspicious: 0, total: 0 },
  );

  const composicao = {
    total_hops: hops.length,
    hop_critico: hopCritico?.sequencia ?? 0,
    fontes: {
      virustotal: { score: vtWorst.score, max: 25, status: vtWorst.status },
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
      vtScore: vtWorst.score,
    },
    'Analise concluida',
  );
}
