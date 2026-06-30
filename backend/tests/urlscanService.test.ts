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

function fakeGet(statusCode: number, body: string) {
  return jest.spyOn(https, 'get').mockImplementationOnce((...args: unknown[]) => {
    const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
    const res = Object.assign(new EventEmitter(), { statusCode }) as unknown as IncomingMessage;
    setTimeout(() => { res.emit('data', Buffer.from(body)); res.emit('end'); }, 0);
    const req = Object.assign(new EventEmitter(), { destroy: () => {} }) as unknown as ClientRequest;
    if (cb) cb(res);
    return req;
  });
}

const CLEAN_RESPONSE = JSON.stringify({ results: [{ verdicts: { overall: { score: -50, malicious: false, tags: [] } } }] });
const MALICIOUS_RESPONSE = JSON.stringify({ results: [{ verdicts: { overall: { score: 80, malicious: true, tags: ['phishing'] } } }] });

describe('analyzeWithUrlscan', () => {
  it('retorna unavailable quando chave nao configurada', async () => {
    jest.replaceProperty(envModule, 'env', { ...envModule.env, urlscanApiKey: '' });
    const r = await analyzeWithUrlscan('https://qualquer.com');
    expect(r.status).toBe('unavailable');
  });

  it('retorna score 0 para URL limpa (rawScore negativo)', async () => {
    fakeGet(200, CLEAN_RESPONSE);
    const r = await analyzeWithUrlscan('https://limpa-urlscan-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(0);
    expect(r.malicious).toBe(false);
  });

  it('mapeia rawScore 80 para score ~16 (0-20)', async () => {
    fakeGet(200, MALICIOUS_RESPONSE);
    const r = await analyzeWithUrlscan('https://maliciosa-urlscan-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(16); // round(80/100 * 20) = 16
    expect(r.malicious).toBe(true);
    expect(r.tags).toContain('phishing');
  });

  it('retorna not_found quando URL nunca foi escaneada', async () => {
    fakeGet(200, JSON.stringify({ results: [] }));
    const r = await analyzeWithUrlscan('https://nunca-escaneada-urlscan-test.com');
    expect(r.status).toBe('not_found');
    expect(r.score).toBe(0);
  });
});
