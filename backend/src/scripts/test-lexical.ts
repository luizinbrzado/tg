import { analyzeLexicalBR } from '../services/lexicalBR';

const urls = [
  'https://itau-cliente-oficial.tk',
  'https://nubank-pix-verificar.ml',
  'https://receita-federal-cpf-bloqueado.top/regularizar',
  'http://192.168.1.1/senha/confirmar',
  'https://1tau-seguro.com/atualizacao',
  'https://itau.com.br/conta',
  'https://nubank.com.br',
  'https://google.com',
  'https://github.com',
  'https://httpbin.org/redirect/1',
];

for (const url of urls) {
  const r = analyzeLexicalBR(url);
  const bar = '█'.repeat(r.score) + '░'.repeat(15 - r.score);
  console.log(`[${String(r.score).padStart(2)}/15] [${bar}] ${url}`);
  if (r.signals.length) console.log(`       signals: ${r.signals.join(', ')}`);
}
