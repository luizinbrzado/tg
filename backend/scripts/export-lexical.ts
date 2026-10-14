/**
 * Exporta o resultado do modelo léxico brasileiro (lexicalBR.ts) para uma lista de URLs.
 * Gera o campo `features_lexicas` do Quadro 5 do PTG (palavras, marcas, TLD e padrões detectados) com o PRÓPRIO modelo do Lupa.
 *
 * Uso (dentro do Docker):
 *   docker compose run --rm --entrypoint npx collect tsx scripts/export-lexical.ts \
 *     --input ../lupa_pipeline/experimento/mal_br_300.csv --input ../lupa_pipeline/experimento/ben_br_300.csv \
 *     --output ../lupa_pipeline/anotacao/lexical.json
 */
import fs from 'node:fs';
import path from 'node:path';
import { analyzeLexicalBR } from '../src/services/lexicalBR';

function argValues(flag: string): string[] {
  const out: string[] = [];
  process.argv.forEach((a, i) => { if (a === flag && process.argv[i + 1]) out.push(process.argv[i + 1]); });
  return out;
}

function readUrls(file: string): string[] {
  const lines = fs.readFileSync(file, 'utf-8').replace(/^﻿/, '').split(/\r?\n/).filter(Boolean);
  const header = lines[0].split(',').map((h) => h.replace(/"/g, '').trim());
  const col = header.indexOf('url');
  if (col < 0) throw new Error(`Coluna "url" ausente em ${file}`);
  // CSV simples: as URLs dos conjuntos não têm vírgula sem aspas; usa um parser mínimo que respeita aspas
  return lines.slice(1).map((l) => {
    const cells: string[] = [];
    let cur = '', q = false;
    for (const ch of l) {
      if (ch === '"') q = !q;
      else if (ch === ',' && !q) { cells.push(cur); cur = ''; }
      else cur += ch;
    }
    cells.push(cur);
    return (cells[col] ?? '').trim();
  }).filter(Boolean);
}

const inputs = argValues('--input');
const output = argValues('--output')[0];
if (inputs.length === 0 || !output) {
  console.error('Uso: tsx scripts/export-lexical.ts --input a.csv [--input b.csv ...] --output saida.json');
  process.exit(1);
}

const result: Record<string, { score: number; signals: string[] }> = {};
for (const f of inputs) {
  for (const url of readUrls(path.resolve(f))) {
    if (!result[url]) {
      const r = analyzeLexicalBR(url);
      result[url] = { score: r.score, signals: r.signals };
    }
  }
}
fs.mkdirSync(path.dirname(path.resolve(output)), { recursive: true });
fs.writeFileSync(path.resolve(output), JSON.stringify(result), 'utf-8');
console.log(`${Object.keys(result).length} URLs → ${output}`);
