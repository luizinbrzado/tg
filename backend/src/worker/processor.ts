import { Job } from 'bullmq';
import { pool } from '../db/pool';
import { logger } from '../logger';
import { AnalysisJobData } from '../queues/analysisQueue';
import { followRedirects, HopResult } from '../services/redirects';
import { persistHops } from '../services/hops';
import { analyzeWithVirusTotal } from '../services/virusTotal';
import { analyzeWithSafeBrowsing } from '../services/safeBrowsing';
import { analyzeWithUrlscan } from '../services/urlscan';
import { analyzeWithPhishTankUrlhaus } from '../services/phishTankUrlhaus';
import { analyzeWithWhois } from '../services/whois';
import { analyzeLexicalBR } from '../services/lexicalBR';
import { aggregateScore, applyEvidenceFloor } from '../services/scoring';

async function analyzeHop(hop: HopResult): Promise<void> {
  // VT respeita rate limit de 15s/req; as demais fontes rodam em paralelo após ele
  const vt = await analyzeWithVirusTotal(hop.url);

  const [gsb, urlscan, phishUrlhaus, whois] = await Promise.all([
    analyzeWithSafeBrowsing(hop.url),
    analyzeWithUrlscan(hop.url),
    analyzeWithPhishTankUrlhaus(hop.url),
    analyzeWithWhois(hop.dominio, hop.url),
  ]);

  const lexical = analyzeLexicalBR(hop.url);

  const scoreAditivo = Math.min(
    100,
    vt.score + gsb.score + urlscan.score + phishUrlhaus.score + whois.score + lexical.score,
  );
  const { score, escalonamento } = applyEvidenceFloor(scoreAditivo, {
    safe_browsing: gsb,
    phishtank_urlhaus: phishUrlhaus,
    urlscan,
  });
  hop.scoreParcial = score;

  hop.analise = {
    scoreAditivo,
    escalonamento,
    // Só informativo: o impacto no score já vem do WHOIS/SSL (evita contar duas vezes)
    tls: hop.tlsInvalido ? { invalido: true, erro: hop.tlsErro ?? null } : { invalido: false, erro: null },
    sources: {
      virustotal: vt,
      safe_browsing: gsb,
      urlscan,
      phishtank_urlhaus: phishUrlhaus,
      whois_ssl: whois,
      lexical_br: lexical,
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

  for (const hop of hops) {
    await analyzeHop(hop);
  }

  await persistHops(linkId, hops);

  const agg = aggregateScore(hops);

  const composicao = {
    total_hops: agg.totalHops,
    hop_critico: agg.hopCritico,
    tier: agg.tier,
    // Score sem pisos de evidência definitiva — usado no experimento A/B (Marco 11)
    score_aditivo: Math.max(
      0,
      ...hops.map((h) => (h.analise?.scoreAditivo as number | undefined) ?? h.scoreParcial),
    ),
    escalonamento: [...new Set(hops.flatMap((h) => (h.analise?.escalonamento as string[] | undefined) ?? []))],
    fontes: agg.fontes,
  };

  const updateResult = await pool.query(
    `UPDATE links
     SET status = 'analisado', score_final = $1, composicao_score = $2, analisado_em = now()
     WHERE id = $3
     RETURNING slug`,
    [agg.scoreFinal, JSON.stringify(composicao), linkId],
  );

  logger.info(
    {
      jobId: job.id,
      linkId,
      slug: updateResult.rows[0].slug,
      hops: hops.length,
      scoreFinal: agg.scoreFinal,
      tier: agg.tier,
    },
    'Analise concluida',
  );
}
