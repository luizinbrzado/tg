/**
 * Exporta para CSV os links cujas denúncias foram CONFIRMADAS por um revisor humano.
 *
 * Só entram no dataset links com status 'confirmada' — denúncia bruta nunca vira ground truth
 * (ver docs/denuncias-responsabilidade.md). O CSV segue o formato do lupa_pipeline
 * (source = 'denuncia_usuario'), então pode ser lido por collect-dataset.ts, e já traz os campos
 * do Quadro 5 do PTG que o pipeline automático não coleta: tipo_golpe e vetor_distribuicao.
 *
 * Uso (de backend/):
 *   npx tsx scripts/export-denuncias.ts
 *   npx tsx scripts/export-denuncias.ts --output ../dataset/denuncias_confirmadas.csv
 */

import fs from 'node:fs';
import path from 'node:path';
import { pool } from '../src/db/pool';

const COLUMNS = [
  'id', 'url', 'domain', 'tld', 'url_length', 'subdomain_count', 'has_ip_in_url', 'encoding_obfuscation',
  'ssl_valid', 'redirect_chain_length', 'url_alive_at_capture', 'source', 'source_id', 'discovery_date',
  'capture_date', 'tipo_golpe', 'vetor_distribuicao', 'n_denuncias_confirmadas',
];

function csvCell(v: unknown): string {
  const s = v === null || v === undefined ? '' : String(v);
  return /[",\n;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function moda(values: (string | null)[]): string {
  const c = new Map<string, number>();
  for (const v of values) if (v) c.set(v, (c.get(v) ?? 0) + 1);
  return [...c.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? '';
}

function hostInfo(url: string): { domain: string; tld: string } {
  try {
    const host = new URL(url).hostname.toLowerCase();
    const labels = host.split('.');
    return { domain: host, tld: labels.length > 1 ? `.${labels[labels.length - 1]}` : '' };
  } catch {
    return { domain: '', tld: '' };
  }
}

async function main() {
  const outArg = process.argv.indexOf('--output');
  const out = path.resolve(outArg > 0 ? process.argv[outArg + 1] : path.join(__dirname, '../../dataset/denuncias_confirmadas.csv'));

  const r = await pool.query(
    `SELECT l.slug, l.url_original,
            COUNT(*)::int AS n,
            array_agg(d.motivo) AS motivos,
            array_agg(d.vetor) AS vetores,
            MIN(d.criado_em) AS primeira,
            MAX(d.revisado_em) AS revisada
       FROM denuncias d JOIN links l ON l.id = d.link_id
      WHERE d.status = 'confirmada'
      GROUP BY l.id
      ORDER BY MIN(d.criado_em)`,
  );

  const lines = [COLUMNS.join(',')];
  r.rows.forEach((row, i) => {
    const { domain, tld } = hostInfo(row.url_original);
    const rec: Record<string, unknown> = {
      id: `denuncia-${String(i + 1).padStart(4, '0')}`,
      url: row.url_original,
      domain,
      tld,
      url_length: row.url_original.length,
      source: 'denuncia_usuario',
      source_id: `DU_${row.slug}`,
      discovery_date: new Date(row.primeira).toISOString().slice(0, 10),
      capture_date: new Date(row.revisada).toISOString().slice(0, 10),
      tipo_golpe: moda(row.motivos),
      vetor_distribuicao: moda(row.vetores),
      n_denuncias_confirmadas: row.n,
    };
    lines.push(COLUMNS.map((c) => csvCell(rec[c])).join(','));
  });

  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, lines.join('\n') + '\n', 'utf-8');
  console.log(`${r.rows.length} link(s) com denúncia confirmada → ${out}`);
  await pool.end();
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
