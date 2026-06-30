import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithUrlscan } from '../src/services/urlscan';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';
import * as envModule from '../src/config/env';

afterEach(() => jest.restoreAllMocks());
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'urlscan'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

function fakeGet(bodies: { statusCode: number; body: string }[]) {
  let call = 0;
  return jest.spyOn(https, 'get').mockImplementation((...args: unknown[]) => {
    const { statusCode, body } = bodies[Math.min(call++, bodies.length - 1)];
    const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
    const res = Object.assign(new EventEmitter(), { statusCode }) as unknown as IncomingMessage;
    setTimeout(() => { res.emit('data', Buffer.from(body)); res.emit('end'); }, 0);
    const req = Object.assign(new EventEmitter(), { destroy: () => {} }) as unknown as ClientRequest;
    if (cb) cb(res);
    return req;
  });
}

const SEARCH_HIT = JSON.stringify({ results: [{ _id: 'uuid-test-123' }] });
const SEARCH_MISS = JSON.stringify({ results: [] });
const RESULT_CLEAN = JSON.stringify({ verdicts: { overall: { score: -50, malicious: false, tags: [] } } });
const RESULT_MALICIOUS = JSON.stringify({ verdicts: { overall: { score: 80, malicious: true, tags: ['phishing'] } } });

describe('analyzeWithUrlscan', () => {
  it('retorna unavailable quando chave nao configurada', async () => {
    jest.replaceProperty(envModule, 'env', { ...envModule.env, urlscanApiKey: '' });
    const r = await analyzeWithUrlscan('https://qualquer.com');
    expect(r.status).toBe('unavailable');
  });

  it('retorna score 0 para URL limpa (rawScore negativo)', async () => {
    fakeGet([
      { statusCode: 200, body: SEARCH_HIT },     // chamada 1: search
      { statusCode: 200, body: RESULT_CLEAN },    // chamada 2: retrieve result
    ]);
    const r = await analyzeWithUrlscan('https://limpa-urlscan-test2.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(0);
    expect(r.malicious).toBe(false);
  });

  it('mapeia rawScore 80 para score 16 (0-20)', async () => {
    fakeGet([
      { statusCode: 200, body: SEARCH_HIT },
      { statusCode: 200, body: RESULT_MALICIOUS },
    ]);
    const r = await analyzeWithUrlscan('https://maliciosa-urlscan-test2.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(16); // round(80/100 * 20) = 16
    expect(r.malicious).toBe(true);
    expect(r.tags).toContain('phishing');
  });

  it('retorna not_found quando dominio nunca foi escaneado', async () => {
    fakeGet([{ statusCode: 200, body: SEARCH_MISS }]);
    const r = await analyzeWithUrlscan('https://nunca-escaneado-urlscan-test2.com');
    expect(r.status).toBe('not_found');
    expect(r.score).toBe(0);
  });
});
