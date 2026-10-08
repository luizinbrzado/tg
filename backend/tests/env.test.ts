import { parseTrustProxy } from '../src/config/env';

describe('parseTrustProxy', () => {
  it('numero de saltos vira number (o Express trata "1" como NOME de proxy, nao como saltos)', () => {
    expect(parseTrustProxy('1')).toBe(1);
    expect(typeof parseTrustProxy('2')).toBe('number');
  });
  it('vazio, ausente e "false" desligam', () => {
    expect(parseTrustProxy(undefined)).toBeUndefined();
    expect(parseTrustProxy('')).toBeUndefined();
    expect(parseTrustProxy('false')).toBeUndefined();
  });
  it('"true" liga para todos e listas de redes passam como texto', () => {
    expect(parseTrustProxy('true')).toBe(true);
    expect(parseTrustProxy('loopback, uniquelocal')).toBe('loopback, uniquelocal');
  });
});
