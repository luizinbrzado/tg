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

async function analyzeHop(hop: HopResult): Promise<void> {
  // VT respeita rate limit de 15s/req; as demais fontes rodam em paralelo após ele
  const vt = await analyzeWithVirusTotal(hop.url);

  const [gsb, urlscan, phishUrlhaus, whois] = await Promise.all([
    analyzeWithSafeBrowsing(hop.url),
    analyzeWithUrlscan(hop.url),
    analyzeWithPhishTankUrlhaus(hop.url),
    analyzeWithWhois(hop.dominio),
  ]);

  const lexical = analyzeLexicalBR(hop.url);

  hop.scoreParcial = Math.min(
    100,
    vt.score + gsb.score + urlscan.score + phishUrlhaus.score + whois.score + lexical.score,
  );

  hop.analise = {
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

function worstOf<T extends { score: number; status: string }>(
  arr: T[],
  fallback: T,
): T {
  return arr.reduce((acc, r) => (r.score > acc.score ? r : acc), arr[0] ?? fallback);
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

  const scoreMax = hops.length > 0 ? Math.max(...hops.map((h) => h.scoreParcial)) : 0;
  const hopCritico = hops.find((h) => h.scoreParcial === scoreMax);

  type Src = { sources?: Record<string, { score: number; status: string }> };
  const sources = hops.map((h) => (h.analise as Src)?.sources ?? {});

  type SrcEntry = { score: number; status: string; [k: string]: unknown };
  const pick = (key: string) =>
    worstOf(sources.map((s) => s[key]).filter(Boolean) as SrcEntry[], { score: 0, status: 'ok' });

  const composicao = {
    total_hops: hops.length,
    hop_critico: hopCritico?.sequencia ?? 0,
    fontes: {
      virustotal:       { ...pick('virustotal'),       max: 25 },
      safe_browsing:    { ...pick('safe_browsing'),    max: 20 },
      urlscan:          { ...pick('urlscan'),          max: 20 },
      phishtank_urlhaus:{ ...pick('phishtank_urlhaus'),max: 15 },
      whois_ssl:        { ...pick('whois_ssl'),        max: 10 },
      lexical_br:       { ...pick('lexical_br'),       max: 15 },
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
    { jobId: job.id, linkId, slug: updateResult.rows[0].slug, hops: hops.length, scoreMax },
    'Analise concluida',
  );
}
