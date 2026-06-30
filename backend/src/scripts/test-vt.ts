import '../config/env';
import { analyzeWithVirusTotal } from '../services/virusTotal';

async function main() {
  const urls = [
    process.argv[2] ?? 'https://www.gov.br/receitafederal/pt-br',
  ];

  for (const url of urls) {
    console.log(`\nAnalisando: ${url}`);
    const result = await analyzeWithVirusTotal(url);
    console.log(JSON.stringify(result, null, 2));
  }
}

main().catch(console.error);
