import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithPhishTankUrlhaus } from '../src/services/phishTankUrlhaus';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

afterEach(() => jest.restoreAllMocks());
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'phishtank_urlhaus'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

function fakeRequest(bodies: string[]) {
  let callCount = 0;
  return jest.spyOn(https, 'request').mockImplementation((...args: unknown[]) => {
    const body = bodies[callCount++ % bodies.length];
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
    fakeRequest([
      JSON.stringify({ results: { in_database: false } }),
      JSON.stringify({ query_status: 'no_results' }),
    ]);
    const r = await analyzeWithPhishTankUrlhaus('https://limpa-phish-test.com');
    expect(r.score).toBe(0);
    expect(r.phishTankFound).toBe(false);
    expect(r.urlhausStatus).toBe('no_results');
  });

  it('retorna score 15 quando verificado no PhishTank', async () => {
    fakeRequest([
      JSON.stringify({ results: { in_database: true, verified: 'yes' } }),
      JSON.stringify({ query_status: 'no_results' }),
    ]);
    const r = await analyzeWithPhishTankUrlhaus('https://phish-encontrado-test.com');
    expect(r.score).toBe(15);
    expect(r.phishTankFound).toBe(true);
  });

  it('retorna score 12 quando URLhaus detecta URL ativa', async () => {
    fakeRequest([
      JSON.stringify({ results: { in_database: false } }),
      JSON.stringify({ query_status: 'is_online' }),
    ]);
    const r = await analyzeWithPhishTankUrlhaus('https://urlhaus-ativo-test.com');
    expect(r.score).toBe(12);
    expect(r.urlhausStatus).toBe('is_online');
  });
});
