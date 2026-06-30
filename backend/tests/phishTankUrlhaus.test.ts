import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithPhishTankUrlhaus, _resetPhishTankRateLimitForTests } from '../src/services/phishTankUrlhaus';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

beforeEach(() => _resetPhishTankRateLimitForTests());
afterEach(() => jest.restoreAllMocks());
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'phishtank_urlhaus'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

function fakeRequestByHost(responses: Record<string, string>) {
  return jest.spyOn(https, 'request').mockImplementation((...args: unknown[]) => {
    const opts = args[0] as { hostname?: string };
    const body = responses[opts.hostname ?? ''] ?? '{}';
    const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
    const res = Object.assign(new EventEmitter(), { statusCode: 200 }) as unknown as IncomingMessage;
    const req = Object.assign(new EventEmitter(), {
      destroy: () => {},
      write: () => {},
      end: () => { setTimeout(() => { res.emit('data', Buffer.from(body)); res.emit('end'); }, 0); },
    }) as unknown as ClientRequest;
    if (cb) cb(res);
    return req;
  });
}

describe('analyzeWithPhishTankUrlhaus', () => {
  it('retorna score 0 quando nao encontrado em nenhuma fonte', async () => {
    fakeRequestByHost({
      'checkurl.phishtank.com': JSON.stringify({ results: { in_database: false } }),
      'urlhaus-api.abuse.ch': JSON.stringify({ query_status: 'no_results' }),
    });
    const r = await analyzeWithPhishTankUrlhaus('https://limpa-phish-test2.com');
    expect(r.score).toBe(0);
    expect(r.phishTankFound).toBe(false);
    expect(r.urlhausStatus).toBe('no_results');
  });

  it('retorna score 15 quando verificado no PhishTank', async () => {
    fakeRequestByHost({
      'checkurl.phishtank.com': JSON.stringify({ results: { in_database: true, verified: 'yes' } }),
      'urlhaus-api.abuse.ch': JSON.stringify({ query_status: 'no_results' }),
    });
    const r = await analyzeWithPhishTankUrlhaus('https://phish-encontrado-test2.com');
    expect(r.score).toBe(15);
    expect(r.phishTankFound).toBe(true);
  });

  it('retorna score 12 quando URLhaus detecta URL ativa', async () => {
    fakeRequestByHost({
      'checkurl.phishtank.com': JSON.stringify({ results: { in_database: false } }),
      'urlhaus-api.abuse.ch': JSON.stringify({ query_status: 'is_online' }),
    });
    const r = await analyzeWithPhishTankUrlhaus('https://urlhaus-ativo-test2.com');
    expect(r.score).toBe(12);
    expect(r.urlhausStatus).toBe('is_online');
  });
});
