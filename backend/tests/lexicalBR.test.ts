import { analyzeLexicalBR } from '../src/services/lexicalBR';

describe('analyzeLexicalBR', () => {
  it('URL limpa conhecida recebe score 0', () => {
    expect(analyzeLexicalBR('https://www.google.com').score).toBe(0);
    expect(analyzeLexicalBR('https://github.com').score).toBe(0);
  });

  it('dominio oficial da marca nao e penalizado', () => {
    expect(analyzeLexicalBR('https://itau.com.br/conta').score).toBe(0);
    expect(analyzeLexicalBR('https://nubank.com.br').score).toBe(0);
    expect(analyzeLexicalBR('https://bb.com.br/home').score).toBe(0);
  });

  it('URL fabricada classica de phishing recebe score alto (13-15)', () => {
    const r = analyzeLexicalBR('https://itau-cliente-oficial.tk');
    expect(r.score).toBeGreaterThanOrEqual(13);
    expect(r.signals).toContain('brand:itau');
    expect(r.signals).toContain('high_risk_tld:.tk');
    expect(r.signals.some((s) => s.startsWith('risk_word:'))).toBe(true);
  });

  it('TLD de alto risco sozinho soma 3 pts', () => {
    const r = analyzeLexicalBR('https://qualquer-site.ml');
    expect(r.score).toBeGreaterThanOrEqual(3);
    expect(r.signals).toContain('high_risk_tld:.ml');
  });

  it('TLD de medio risco soma 1 pt', () => {
    const r = analyzeLexicalBR('https://qualquer.online');
    expect(r.score).toBe(1);
    expect(r.signals).toContain('med_risk_tld:.online');
  });

  it('palavras de risco PT-BR acumulam ate 6 pts', () => {
    const r = analyzeLexicalBR('https://site.com/recadastrar/cpf/bloqueado');
    expect(r.score).toBeGreaterThanOrEqual(4); // pelo menos 2 palavras
    expect(r.signals.filter((s) => s.startsWith('risk_word:')).length).toBeGreaterThanOrEqual(2);
  });

  it('typosquatting 1tau detectado como impersonacao Itau', () => {
    const r = analyzeLexicalBR('https://1tau-seguro.com/atualizacao');
    expect(r.signals).toContain('brand:itau');
    expect(r.score).toBeGreaterThan(0);
  });

  it('hostname IP numerico recebe 3 pts extras', () => {
    const r = analyzeLexicalBR('http://192.168.1.1/pix/confirmar');
    expect(r.signals).toContain('ip_hostname');
    expect(r.score).toBeGreaterThanOrEqual(3);
  });

  it('score e saturado em 15 mesmo com muitos sinais', () => {
    const r = analyzeLexicalBR('https://itau-bradesco-nubank-cliente-oficial-verificar-cpf-pix.tk/recadastrar/bloqueado');
    expect(r.score).toBe(15);
  });
});
