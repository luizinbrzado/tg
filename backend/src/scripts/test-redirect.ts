import '../config/env';
import { followRedirects } from '../services/redirects';

async function main() {
  const url = process.argv[2] ?? 'https://bit.ly/4dZ4F2H';
  console.log(`\nTestando cadeia de redirecionamentos para: ${url}\n`);

  const hops = await followRedirects(url);

  for (const hop of hops) {
    const arrow = hop.statusHttp >= 300 && hop.statusHttp < 400 ? '→' : '✓';
    console.log(`  [${hop.sequencia}] ${arrow} ${hop.statusHttp}  ${hop.url}`);
  }

  console.log(`\nTotal: ${hops.length} hop(s) | score_final (max): ${Math.max(0, ...hops.map((h) => h.scoreParcial))}`);
}

main().catch(console.error);
