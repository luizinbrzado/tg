import { analyzeWithWhois } from '../src/services/whois';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

// mock declarado antes dos imports para que jest.mock seja hoisted
jest.mock('whoiser');

import whoiser from 'whoiser';
const mockWhoiser = whoiser as jest.MockedFunction<typeof whoiser>;

// A verificação de SSL abre uma conexão TLS real; nos testes ela é simulada para o resultado
// não depender de rede nem de o domínio de teste existir.
// eslint-disable-next-line @typescript-eslint/no-require-imports
const tlsModule = require('tls');
function mockSsl(authorized: boolean, authorizationError?: string) {
  jest.spyOn(tlsModule, 'connect').mockImplementation(((_opts: unknown, cb: () => void) => {
    const socket = { authorized, authorizationError, destroy: () => undefined, on: () => socket, setTimeout: () => socket };
    setImmediate(cb);
    return socket;
  }) as never);
}

beforeEach(() => mockSsl(true));
afterEach(() => {
  jest.clearAllMocks();
  jest.restoreAllMocks();
});
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'whois'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

describe('analyzeWithWhois', () => {
  it('retorna score 6 para dominio criado ha 3 dias (idade < 7 dias, SSL valido)', async () => {
    const threeDaysAgo = new Date(Date.now() - 3 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.registro.br': { 'Created Date': threeDaysAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('novo-dominio-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(6);
    expect(r.domainAgeDays).toBeLessThan(7);
  });

  it('retorna score 0 para dominio antigo (> 90 dias) com SSL valido', async () => {
    const twoYearsAgo = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.verisign-grs.com': { 'Created Date': twoYearsAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('dominio-antigo-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(0);
  });

  it('soma 3 pontos quando o certificado SSL e invalido', async () => {
    mockSsl(false, 'CERT_HAS_EXPIRED');
    const twoYearsAgo = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.verisign-grs.com': { 'Created Date': twoYearsAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('ssl-invalido-test.com');
    expect(r.score).toBe(3);
    expect(r.sslValid).toBe(false);
    expect(r.sslMotivo).toBe('expirado');
  });

  it.each([
    ['DEPTH_ZERO_SELF_SIGNED_CERT', 'autoassinado'],
    ['SELF_SIGNED_CERT_IN_CHAIN', 'autoassinado'],
    ['ERR_TLS_CERT_ALTNAME_INVALID', 'nome_divergente'],
    ['ALGUM_ERRO_DESCONHECIDO', 'nao_confiavel'],
  ])('penaliza (%s) como %s', async (codigo, motivo) => {
    mockSsl(false, codigo);
    const old = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({ 'whois.x': { 'Created Date': old } } as unknown as Awaited<ReturnType<typeof whoiser>>);
    const r = await analyzeWithWhois(`penaliza-${codigo.toLowerCase()}-test.com`);
    expect(r.sslValid).toBe(false);
    expect(r.sslMotivo).toBe(motivo);
    expect(r.score).toBe(3);
  });

  it.each(['UNABLE_TO_VERIFY_LEAF_SIGNATURE', 'UNABLE_TO_GET_ISSUER_CERT_LOCALLY'])(
    'cadeia incompleta (%s) NAO e penalizada (o Node nao baixa o intermediario que os navegadores baixam)',
    async (codigo) => {
      mockSsl(false, codigo);
      const old = new Date(Date.now() - 730 * 86_400_000).toISOString();
      mockWhoiser.mockResolvedValueOnce({ 'whois.x': { 'Created Date': old } } as unknown as Awaited<ReturnType<typeof whoiser>>);
      const r = await analyzeWithWhois(`cadeia-${codigo.toLowerCase()}-test.com`);
      expect(r.sslValid).toBe(true);
      expect(r.sslMotivo).toBe('cadeia_incompleta');
      expect(r.score).toBe(0);
    },
  );

  it('erro de conexao e tempo esgotado no TLS nao dizem nada sobre o certificado: sem pontos', async () => {
    jest.spyOn(tlsModule, 'connect').mockImplementation(((_o: unknown, _cb: () => void) => {
      const socket = {
        authorized: false, destroy: () => undefined, setTimeout: () => socket,
        on: (ev: string, fn: () => void) => { if (ev === 'error') setImmediate(fn); return socket; },
      };
      return socket;
    }) as never);
    const old = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({ 'whois.x': { 'Created Date': old } } as unknown as Awaited<ReturnType<typeof whoiser>>);
    const r = await analyzeWithWhois('conexao-falha-tls-test.com');
    expect(r.sslValid).toBeNull();
    expect(r.sslMotivo).toBe('erro_conexao');
    expect(r.score).toBe(0);
  });

  it('soma 2 pontos para URL sem HTTPS (e nao consulta SSL)', async () => {
    const twoYearsAgo = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.verisign-grs.com': { 'Created Date': twoYearsAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('sem-https-test.com', 'http://sem-https-test.com/x');
    expect(r.score).toBe(2);
    expect(r.sslValid).toBeNull();
  });

  it('soma 2 pontos para pais de hospedagem de alto risco', async () => {
    const twoYearsAgo = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.exemplo.ru': { 'Created Date': twoYearsAgo, 'Registrant Country': 'RU' },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('pais-risco-test.com');
    expect(r.score).toBe(2);
    expect(r.country).toBe('RU');
  });

  it('retorna unavailable em erro de WHOIS sem lancar excecao', async () => {
    mockWhoiser.mockRejectedValueOnce(new Error('ECONNREFUSED'));
    const r = await analyzeWithWhois('erro-whois-test.com');
    expect(r.status).toBe('unavailable');
    expect(r.score).toBe(0);
  });
});
