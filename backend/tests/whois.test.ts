import { analyzeWithWhois } from '../src/services/whois';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

// mock declarado antes dos imports para que jest.mock seja hoisted
jest.mock('whoiser');

import whoiser from 'whoiser';
const mockWhoiser = whoiser as jest.MockedFunction<typeof whoiser>;

afterEach(() => jest.clearAllMocks());
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'whois'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

describe('analyzeWithWhois', () => {
  it('retorna score 10 para dominio criado ha 3 dias', async () => {
    const threeDaysAgo = new Date(Date.now() - 3 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.registro.br': { 'Created Date': threeDaysAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('novo-dominio-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(10);
    expect(r.domainAgeDays).toBeLessThan(7);
  });

  it('retorna score 0 para dominio antigo (> 90 dias)', async () => {
    const twoYearsAgo = new Date(Date.now() - 730 * 86_400_000).toISOString();
    mockWhoiser.mockResolvedValueOnce({
      'whois.verisign-grs.com': { 'Created Date': twoYearsAgo },
    } as unknown as Awaited<ReturnType<typeof whoiser>>);

    const r = await analyzeWithWhois('dominio-antigo-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(0);
  });

  it('retorna unavailable em erro de WHOIS sem lancar excecao', async () => {
    mockWhoiser.mockRejectedValueOnce(new Error('ECONNREFUSED'));
    const r = await analyzeWithWhois('erro-whois-test.com');
    expect(r.status).toBe('unavailable');
    expect(r.score).toBe(0);
  });
});
