/**
 * Lupa-BR Dataset — avaliação via API (Marco 10)
 *
 * Lê a lista de URLs preparada pelo lupa_pipeline (aba 'base' exportada como CSV)
 * e submete cada URL à API do Lupa para coletar os scores de análise por fonte.
 *
 * Pré-requisito: exportar a mestra para CSV antes de rodar:
 *   python lupa_pipeline/export_csv.py
 *
 * Uso:
 *   npm run dataset -- --input ../../lupa_pipeline/base_export.csv
 *   npm run dataset -- --input ../../lupa_pipeline/base_export.csv --dry-run
 *   npm run dataset -- --input ../../lupa_pipeline/base_export.csv --resume
 *
 * Ground truth derivado do campo 'source' do pipeline:
 *   openphish | urlscan | urlhaus | phishtank | safernet → malicioso
 *   tranco | manual → benigno
 *
 * Auth: defina LUPA_TOKEN=<jwt> se a API exigir autenticação.
 */

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

// ── Config ────────────────────────────────────────────────────────────────────

const API_BASE    = process.env.LUPA_API   ?? 'http://localhost:3000';
const LUPA_TOKEN  = process.env.LUPA_TOKEN ?? '';
const OUT_DIR     = path.resolve(__dirname, '../../dataset');

const POLL_INTERVAL_MS = 10_000;
const POLL_TIMEOUT_MS  = 6 * 60_000;
const SUBMIT_DELAY_MS  = 3_000;

const DRY_RUN  = process.argv.includes('--dry-run');
const RESUME   = process.argv.includes('--resume');
// Nome do grupo = nome do CSV de entrada (ex.: mal_br_300). Separa os resultados e a retomada (--resume) de cada grupo.
const GRUPO = (() => {
  const idx = process.argv.indexOf('--input');
  return idx !== -1 && process.argv[idx + 1] ? path.basename(process.argv[idx + 1]).replace(/.csv$/i, '') : 'grupo';
})();
const INPUT_FILE = (() => {
  const idx = process.argv.indexOf('--input');
  return idx !== -1 ? process.argv[idx + 1] : null;
})();

// ── Tipos ─────────────────────────────────────────────────────────────────────

type GroundTruth = 'malicioso' | 'benigno';

const MALICIOUS_SOURCES = new Set(['openphish', 'urlhaus', 'phishtank', 'safernet', 'urlscan', 'phishing_database', 'phishstats', 'denuncia_usuario']);
const BENIGN_SOURCES    = new Set(['tranco', 'manual']);

interface PipelineRow {
  url: string;
  groundTruth: GroundTruth;
  source: string;
  // Campos da aba 'base' do lupa_pipeline
  pipelineId: string;
  domain: string;
  tld: string;
  urlLength: number | null;
  subdomainCount: number | null;
  hasIpInUrl: boolean | null;
  encodingObfuscation: boolean | null;
  sslValidCapture: boolean | null;
  redirectChainCapture: number | null;
  urlAliveAtCapture: boolean | null;
  discoveryDate: string;
  idiomaConteudo: string;
  benignStratum: string; // benignas: institucional_dificil | popular (reportar FP por estrato)
}

interface DatasetEntry extends PipelineRow {
  // Resultados da API Lupa
  slug: string | null;
  status: string | null;
  scoreFinal: number | null;
  tier: string | null;
  totalHops: number | null;
  tempoAnaliseMs: number | null;
  scoreAditivo: number | null;
  scoreAditivoSemBr: number | null;
  scoreAditivoSemWhois: number | null;
  scoreFinalSemBr: number | null;
  statusVirustotal: string | null;
  statusUrlscan: string | null;
  scoreVirustotal: number | null;
  scoreSafeBrowsing: number | null;
  scoreUrlscan: number | null;
  scorePhishtankUrlhaus: number | null;
  scoreWhois: number | null;
  scoreLexicalBr: number | null;
  erro: string | null;
  coletadoEm: string;
}

// ── Leitor de CSV do pipeline ─────────────────────────────────────────────────

function parseCsvRow(line: string, sep: string): string[] {
  const result: string[] = [];
  let inQuotes = false;
  let current = '';
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') { current += '"'; i++; }
      else { inQuotes = !inQuotes; }
    } else if (ch === sep && !inQuotes) {
      result.push(current); current = '';
    } else {
      current += ch;
    }
  }
  result.push(current);
  return result;
}

function parseCsv(text: string): Record<string, string>[] {
  const clean = text.replace(/^﻿/, '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const lines = clean.split('\n');
  if (lines.length < 2) return [];
  const sep = lines[0].includes(';') && !lines[0].includes(',') ? ';' : ',';
  const headers = parseCsvRow(lines[0], sep);
  const rows: Record<string, string>[] = [];
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i].trim();
    if (!line) continue;
    const values = parseCsvRow(line, sep);
    const row: Record<string, string> = {};
    headers.forEach((h, idx) => { row[h.trim()] = (values[idx] ?? '').trim(); });
    rows.push(row);
  }
  return rows;
}

function toBool(v: string): boolean | null {
  if (!v || v === 'None' || v === '') return null;
  return v === 'True' || v === '1' || v === 'true';
}

function toInt(v: string): number | null {
  const n = parseInt(v, 10);
  return isNaN(n) ? null : n;
}

function readPipelineCsv(filePath: string): PipelineRow[] {
  const text = fs.readFileSync(filePath, 'utf-8');
  const rows = parseCsv(text);
  const result: PipelineRow[] = [];
  let skipped = 0;

  for (const row of rows) {
    const url    = row['url']?.trim();
    const source = (row['source'] ?? '').trim().toLowerCase();
    if (!url || !source) { skipped++; continue; }

    let groundTruth: GroundTruth;
    if (MALICIOUS_SOURCES.has(source)) {
      groundTruth = 'malicioso';
    } else if (BENIGN_SOURCES.has(source)) {
      groundTruth = 'benigno';
    } else {
      console.warn(`  AVISO: source desconhecido "${source}" para ${url} — ignorado`);
      skipped++;
      continue;
    }

    result.push({
      url,
      groundTruth,
      source,
      pipelineId:          row['id']                    ?? '',
      domain:              row['domain']                 ?? '',
      tld:                 row['tld']                    ?? '',
      urlLength:           toInt(row['url_length']       ?? ''),
      subdomainCount:      toInt(row['subdomain_count']  ?? ''),
      hasIpInUrl:          toBool(row['has_ip_in_url']   ?? ''),
      encodingObfuscation: toBool(row['encoding_obfuscation'] ?? ''),
      sslValidCapture:     toBool(row['ssl_valid']       ?? ''),
      redirectChainCapture:toInt(row['redirect_chain_length'] ?? ''),
      urlAliveAtCapture:   toBool(row['url_alive_at_capture'] ?? ''),
      discoveryDate:       row['discovery_date']         ?? '',
      idiomaConteudo:      row['idioma_conteudo']        ?? '',
      benignStratum:       row['benign_stratum']         ?? '',
    });
  }

  if (skipped > 0) console.warn(`  ${skipped} linha(s) ignoradas`);
  return result;
}

// ── API do Lupa ────────────────────────────────────────────────────────────────

function lupaPost(body: string): Promise<{ slug: string }> {
  return new Promise((resolve, reject) => {
    const bodyBuf = Buffer.from(body);
    const url = new URL(`${API_BASE}/links`);
    const headers: Record<string, string | number> = {
      'Content-Type': 'application/json',
      'Content-Length': bodyBuf.length,
    };
    if (LUPA_TOKEN) headers['Authorization'] = `Bearer ${LUPA_TOKEN}`;

    const req = http.request(
      {
        hostname: url.hostname,
        port: url.port || 3000,
        path: url.pathname,
        method: 'POST',
        headers,
        timeout: 10_000,
      },
      (res) => {
        let data = '';
        res.on('data', (c: Buffer) => (data += c.toString()));
        res.on('end', () => {
          if (res.statusCode !== 201) {
            reject(new Error(`POST /links retornou ${res.statusCode}: ${data}`));
            return;
          }
          try { resolve(JSON.parse(data)); } catch { reject(new Error('resposta invalida')); }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('timeout POST /links')); });
    req.on('error', reject);
    req.write(bodyBuf);
    req.end();
  });
}

function lupaGet(slug: string): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const url = new URL(`${API_BASE}/links/${slug}`);
    const headers: Record<string, string> = {};
    if (LUPA_TOKEN) headers['Authorization'] = `Bearer ${LUPA_TOKEN}`;

    const req = http.get(
      {
        hostname: url.hostname,
        port: url.port || 3000,
        path: url.pathname,
        headers,
        timeout: 10_000,
      },
      (res) => {
        let data = '';
        res.on('data', (c: Buffer) => (data += c.toString()));
        res.on('end', () => {
          try { resolve(JSON.parse(data)); } catch { reject(new Error('resposta invalida')); }
        });
        res.on('error', reject);
      },
    );
    req.on('timeout', () => { req.destroy(); reject(new Error('timeout GET /links/' + slug)); });
    req.on('error', reject);
  });
}

async function submitAndWait(url: string): Promise<Record<string, unknown>> {
  const { slug } = await lupaPost(JSON.stringify({ url }));
  const deadline = Date.now() + POLL_TIMEOUT_MS;
  while (Date.now() < deadline) {
    const result = await lupaGet(slug);
    if (result.status !== 'pendente') return result;
    await sleep(POLL_INTERVAL_MS);
  }
  throw new Error(`timeout aguardando análise do slug ${slug}`);
}

// ── Utilitários ───────────────────────────────────────────────────────────────

function sleep(ms: number) {
  return new Promise<void>((r) => setTimeout(r, ms));
}

function extractSourceStatus(
  fontes: Record<string, { status?: string }> | null,
  key: string,
): string | null {
  return fontes?.[key]?.status ?? null;
}

function extractSourceScore(
  fontes: Record<string, { score: number }> | null,
  key: string,
): number | null {
  return fontes?.[key]?.score ?? null;
}

const CSV_HEADER = [
  // Identificação
  'pipeline_id', 'url', 'ground_truth', 'source',
  // Features léxicas e HTTP (do lupa_pipeline)
  'domain', 'tld', 'url_length', 'subdomain_count',
  'has_ip_in_url', 'encoding_obfuscation',
  'ssl_valid_capture', 'redirect_chain_capture', 'url_alive_at_capture',
  'discovery_date', 'idioma_conteudo', 'benign_stratum',
  // Resultados Lupa
  'slug', 'status', 'score_final', 'tier', 'total_hops', 'tempo_analise_ms',
  'score_aditivo', 'score_aditivo_sem_br', 'score_aditivo_sem_whois', 'score_final_sem_br',
  'status_virustotal', 'status_urlscan',
  'score_virustotal', 'score_safe_browsing', 'score_urlscan',
  'score_phishtank_urlhaus', 'score_whois', 'score_lexical_br',
  'erro', 'coletado_em',
].map((s) => `"${s}"`).join(',');

function toCSVRow(e: DatasetEntry): string {
  const v = (x: unknown) => (x === null || x === undefined ? '' : String(x));
  return [
    e.pipelineId,
    e.url,
    e.groundTruth,
    e.source,
    e.domain,
    e.tld,
    v(e.urlLength),
    v(e.subdomainCount),
    v(e.hasIpInUrl),
    v(e.encodingObfuscation),
    v(e.sslValidCapture),
    v(e.redirectChainCapture),
    v(e.urlAliveAtCapture),
    e.discoveryDate,
    e.idiomaConteudo,
    e.benignStratum,
    v(e.slug),
    v(e.status),
    v(e.scoreFinal),
    v(e.tier),
    v(e.totalHops),
    v(e.tempoAnaliseMs),
    v(e.scoreAditivo),
    v(e.scoreAditivoSemBr),
    v(e.scoreAditivoSemWhois),
    v(e.scoreFinalSemBr),
    v(e.statusVirustotal),
    v(e.statusUrlscan),
    v(e.scoreVirustotal),
    v(e.scoreSafeBrowsing),
    v(e.scoreUrlscan),
    v(e.scorePhishtankUrlhaus),
    v(e.scoreWhois),
    v(e.scoreLexicalBr),
    v(e.erro),
    e.coletadoEm,
  ].map((s) => `"${String(s).replace(/"/g, '""')}"`).join(',');
}

function saveResults(dataset: DatasetEntry[], tag: string) {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const jsonPath = path.join(OUT_DIR, `lupa_br_dataset_${GRUPO}_${tag}.json`);
  const csvPath  = path.join(OUT_DIR, `lupa_br_dataset_${GRUPO}_${tag}.csv`);
  fs.writeFileSync(jsonPath, JSON.stringify(dataset, null, 2), 'utf-8');
  fs.writeFileSync(csvPath, [CSV_HEADER, ...dataset.map(toCSVRow)].join('\n'), 'utf-8');
  console.log(`\nArquivos salvos:`);
  console.log(`  JSON: ${jsonPath}`);
  console.log(`  CSV:  ${csvPath}`);
}

function printSummary(dataset: DatasetEntry[]) {
  const analyzed  = dataset.filter((e) => e.status === 'analisado');
  const malicious = analyzed.filter((e) => e.groundTruth === 'malicioso');
  const benign    = analyzed.filter((e) => e.groundTruth === 'benigno');
  const tierCount = (entries: DatasetEntry[], tier: string) =>
    entries.filter((e) => e.tier === tier).length;

  console.log('\n══════════════════════════════════════════');
  console.log('  RESUMO DO DATASET');
  console.log('══════════════════════════════════════════');
  console.log(`Total analisados : ${analyzed.length} / ${dataset.length}`);
  console.log(`  Maliciosos     : ${malicious.length}`);
  console.log(`  Benignos       : ${benign.length}`);
  console.log('');
  console.log('Distribuição por tier (maliciosos):');
  console.log(`  crítico  : ${tierCount(malicious, 'critico')}`);
  console.log(`  alto     : ${tierCount(malicious, 'alto')}`);
  console.log(`  baixo    : ${tierCount(malicious, 'baixo')}`);
  console.log('');
  console.log('Distribuição por tier (benignos):');
  console.log(`  crítico  : ${tierCount(benign, 'critico')}`);
  console.log(`  alto     : ${tierCount(benign, 'alto')}`);
  console.log(`  baixo    : ${tierCount(benign, 'baixo')}`);

  if (analyzed.length > 0) {
    const tp = malicious.filter((e) => e.tier !== 'baixo').length;
    const fn = malicious.filter((e) => e.tier === 'baixo').length;
    const fp = benign.filter((e) => e.tier !== 'baixo').length;
    const tn = benign.filter((e) => e.tier === 'baixo').length;
    const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
    const recall    = tp + fn > 0 ? tp / (tp + fn) : 0;
    const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;

    console.log('');
    console.log('Métricas (threshold: tier != baixo = suspeito)');
    console.log(`  TP=${tp}  FN=${fn}  FP=${fp}  TN=${tn}`);
    console.log(`  Precision : ${(precision * 100).toFixed(1)}%`);
    console.log(`  Recall    : ${(recall * 100).toFixed(1)}%`);
    console.log(`  F1-score  : ${(f1 * 100).toFixed(1)}%`);
  }

  console.log('══════════════════════════════════════════\n');
}

// ── Main ──────────────────────────────────────────────────────────────────────

async function main() {
  if (!INPUT_FILE) {
    console.error(`
Uso: npm run dataset -- --input <caminho_para_csv>

Antes de rodar, exporte a mestra:
  python lupa_pipeline/export_csv.py

Isso gera: lupa_pipeline/base_export.csv

Flags opcionais:
  --dry-run   lista URLs sem submeter à API
  --resume    retoma a partir do último JSON salvo em dataset/
    `.trim());
    process.exit(1);
  }

  const inputPath = path.resolve(INPUT_FILE);
  if (!fs.existsSync(inputPath)) {
    console.error(`Arquivo não encontrado: ${inputPath}`);
    process.exit(1);
  }

  console.log('Lupa-BR Dataset — avaliação via API\n');
  console.log(`Lendo CSV: ${inputPath}`);

  const rows = readPipelineCsv(inputPath);
  const mal  = rows.filter((r) => r.groundTruth === 'malicioso');
  const ben  = rows.filter((r) => r.groundTruth === 'benigno');
  console.log(`  ${rows.length} URLs (${mal.length} maliciosas, ${ben.length} benignas)\n`);

  if (DRY_RUN) {
    console.log('-- DRY RUN: URLs que seriam analisadas --');
    rows.forEach((r, i) =>
      console.log(`  [${i + 1}] [${r.groundTruth}] [${r.source}] ${r.url}`),
    );
    return;
  }

  if (!LUPA_TOKEN) {
    console.warn('AVISO: LUPA_TOKEN não definido. Se a API exigir auth, defina a variável de ambiente.');
  }

  const tag = new Date().toISOString().slice(0, 16).replace(/[T:]/g, '-');
  let dataset: DatasetEntry[] = [];
  let resumedUrls = new Set<string>();

  if (RESUME) {
    const files = fs.existsSync(OUT_DIR)
      ? fs.readdirSync(OUT_DIR).filter((f) => f.endsWith('.json') && f.includes(`_${GRUPO}_`)).sort().reverse()
      : [];
    if (files.length > 0) {
      const latest = path.join(OUT_DIR, files[0]);
      console.log(`Retomando de: ${latest}\n`);
      const todos = JSON.parse(fs.readFileSync(latest, 'utf-8')) as DatasetEntry[];
      // Sem o VirusTotal (cota esgotada) o score fica sem a maior fonte: dado inválido para o experimento. Refazer.
      dataset = todos.filter((e) => e.status !== 'erro_script' && e.statusVirustotal !== 'unavailable');
      if (todos.length !== dataset.length) {
        console.log(`  ${todos.length - dataset.length} resultado(s) sem VirusTotal ou com erro serão refeitos.`);
      }
      resumedUrls = new Set(dataset.map((e) => e.url));
    }
  }

  const pending = rows.filter((r) => !resumedUrls.has(r.url));
  let semVtSeguidos = 0;

  for (let i = 0; i < pending.length; i++) {
    const row = pending[i];
    const label = `[${i + 1}/${pending.length}] [${row.groundTruth}]`;
    process.stdout.write(`${label} ${row.url}\n`);

    let result: DatasetEntry;
    try {
      const data   = await submitAndWait(row.url);
      const fontes = (data.fontes ?? null) as Record<string, { score: number; status?: string }> | null;

      result = {
        ...row,
        slug:                  (data.slug as string)       ?? null,
        status:                (data.status as string)     ?? null,
        scoreFinal:            (data.scoreFinal as number) ?? null,
        tier:                  (data.tier as string)       ?? null,
        totalHops:             (data.totalHops as number)  ?? null,
        tempoAnaliseMs:        (data.tempoAnaliseMs as number) ?? null,
        scoreAditivo:          (data.scoreAditivo as number) ?? null,
        scoreAditivoSemBr:     (data.scoreAditivoSemBr as number) ?? null,
        scoreAditivoSemWhois:  (data.scoreAditivoSemWhois as number) ?? null,
        scoreFinalSemBr:       (data.scoreFinalSemBr as number) ?? null,
        statusVirustotal:      extractSourceStatus(fontes, 'virustotal'),
        statusUrlscan:         extractSourceStatus(fontes, 'urlscan'),
        scoreVirustotal:       extractSourceScore(fontes, 'virustotal'),
        scoreSafeBrowsing:     extractSourceScore(fontes, 'safe_browsing'),
        scoreUrlscan:          extractSourceScore(fontes, 'urlscan'),
        scorePhishtankUrlhaus: extractSourceScore(fontes, 'phishtank_urlhaus'),
        scoreWhois:            extractSourceScore(fontes, 'whois_ssl'),
        scoreLexicalBr:        extractSourceScore(fontes, 'lexical_br'),
        erro:                  (data.erroMensagem as string) ?? null,
        coletadoEm:            new Date().toISOString(),
      };

      console.log(
        `  → score=${result.scoreFinal ?? 'N/A'} tier=${result.tier ?? '?'} hops=${result.totalHops ?? '?'}`,
      );
    } catch (err) {
      console.error(`  → ERRO: ${(err as Error).message}`);
      result = {
        ...row,
        slug: null, status: 'erro_script', scoreFinal: null, tier: null,
        totalHops: null, tempoAnaliseMs: null, scoreAditivo: null, scoreAditivoSemBr: null,
        scoreAditivoSemWhois: null, scoreFinalSemBr: null, statusVirustotal: null, statusUrlscan: null, scoreVirustotal: null, scoreSafeBrowsing: null,
        scoreUrlscan: null, scorePhishtankUrlhaus: null, scoreWhois: null,
        scoreLexicalBr: null, erro: (err as Error).message,
        coletadoEm: new Date().toISOString(),
      };
    }

    dataset.push(result);

    // Cota do VirusTotal (500/dia, renova às 21h BRT): sem ele o dado é inválido. Para antes de gastar o resto da fila.
    semVtSeguidos = result.statusVirustotal === 'unavailable' ? semVtSeguidos + 1 : 0;
    if (semVtSeguidos >= 3) {
      dataset.splice(dataset.length - semVtSeguidos, semVtSeguidos); // descarta as 3 últimas (inválidas)
      saveResults(dataset, tag + '_partial');
      console.error('\nPARADO: o VirusTotal ficou indisponível 3 vezes seguidas (cota diária esgotada?).');
      console.error('Retome depois das 21h (horário de Brasília) com o mesmo comando mais --resume.');
      saveResults(dataset, tag);
      process.exit(2);
    }

    if (dataset.length % 10 === 0) saveResults(dataset, tag + '_partial');
    if (i < pending.length - 1) await sleep(SUBMIT_DELAY_MS);
  }

  saveResults(dataset, tag);
  printSummary(dataset);
}

main().catch((err) => {
  console.error('Erro fatal:', err);
  process.exit(1);
});
