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

// Mede quanto cada fonte levou (ms), para explicar de onde vem o tempo de análise (critério P95 do PTG, seção 3.6).
async function timed<T>(p: Promise<T>): Promise<{ v: T; ms: number }> {
  const t0 = Date.now();
  const v = await p;
  return { v, ms: Date.now() - t0 };
}

async function analyzeHop(hop: HopResult): Promise<void> {
  // VT respeita rate limit de 15s/req; as demais fontes rodam em paralelo após ele
  const vtT = await timed(analyzeWithVirusTotal(hop.url));
  const vt = vtT.v;

  const [gsbT, urlscanT, phishT, whoisT] = await Promise.all([
    timed(analyzeWithSafeBrowsing(hop.url)),
    timed(analyzeWithUrlscan(hop.url)),
    timed(analyzeWithPhishTankUrlhaus(hop.url)),
    timed(analyzeWithWhois(hop.dominio, hop.url)),
  ]);
  const gsb = gsbT.v;
  const urlscan = urlscanT.v;
  const phishUrlhaus = phishT.v;
  const whois = whoisT.v;
  const latenciaMs = {
    virustotal: vtT.ms,
    safe_browsing: gsbT.ms,
    urlscan: urlscanT.ms,
    phishtank_urlhaus: phishT.ms,
    whois_ssl: whoisT.ms,
  };

  const lexical = analyzeLexicalBR(hop.url);

  const scoreAditivo = Math.min(
    100,
    vt.score + gsb.score + urlscan.score + phishUrlhaus.score + whois.score + lexical.score,
  );
  const evidencias = { safe_browsing: gsb, phishtank_urlhaus: phishUrlhaus, urlscan };
  const { score, escalonamento } = applyEvidenceFloor(scoreAditivo, evidencias);
  hop.scoreParcial = score;

  // Variantes do MESMO conjunto de respostas das fontes, para o experimento A/B (Marco 11) e a análise de sensibilidade:
  // em vez de subtrair a posteriori (aproximado com vários hops e com o teto de 100), cada variante é calculada aqui, exata.
  const soma = vt.score + gsb.score + urlscan.score + phishUrlhaus.score + whois.score + lexical.score;
  const semBr = Math.min(100, soma - lexical.score);
  const variantes = {
    semBr,                                                  // aditivo sem o léxico BR (A/B)
    semWhois: Math.min(100, soma - whois.score),            // aditivo sem WHOIS/SSL (sensibilidade do teste de SSL)
    finalSemBr: applyEvidenceFloor(semBr, evidencias).score, // com o piso por evidência definitiva
  };

  hop.analise = {
    scoreAditivo,
    escalonamento,
    latenciaMs,
    variantes,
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

// Máximo, entre os hops, de uma variante de score (a cadeia vale o elo mais fraco, igual ao score final)
function maxHops(hops: HopResult[], chave: 'semBr' | 'semWhois' | 'finalSemBr'): number {
  return Math.max(
    0,
    ...hops.map((h) => ((h.analise?.variantes as Record<string, number> | undefined)?.[chave]) ?? h.scoreParcial),
  );
}

export async function processAnalysisJob(job: Job<AnalysisJobData>): Promise<void> {
  const { linkId } = job.data;
  const inicio = Date.now();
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
    // Tempo da análise (segue a cadeia + 6 fontes por hop), sem contar a espera na fila. Base do P95 do PTG (3.6).
    tempo_analise_ms: Date.now() - inicio,
    // Score sem pisos de evidência definitiva — usado no experimento A/B (Marco 11)
    score_aditivo: Math.max(
      0,
      ...hops.map((h) => (h.analise?.scoreAditivo as number | undefined) ?? h.scoreParcial),
    ),
    score_aditivo_sem_br: maxHops(hops, 'semBr'),
    score_aditivo_sem_whois: maxHops(hops, 'semWhois'),
    score_final_sem_br: maxHops(hops, 'finalSemBr'),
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
