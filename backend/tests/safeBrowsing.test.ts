import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithSafeBrowsing } from '../src/services/safeBrowsing';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';
import * as envModule from '../src/config/env';

afterEach(() => jest.restoreAllMocks());
afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'safe_browsing'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

function fakePost(statusCode: number, body: string) {
  return jest.spyOn(https, 'request').mockImplementationOnce((...args: unknown[]) => {
    const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
    const res = Object.assign(new EventEmitter(), { statusCode }) as unknown as IncomingMessage;
    const req = Object.assign(new EventEmitter(), { destroy: () => {}, write: () => {}, end: () => { setTimeout(() => { res.emit('data', Buffer.from(body)); res.emit('end'); }, 0); } }) as unknown as ClientRequest;
    if (cb) cb(res);
    return req;
  });
}

describe('analyzeWithSafeBrowsing', () => {
  it('retorna unavailable quando chave nao configurada', async () => {
    jest.replaceProperty(envModule, 'env', { ...envModule.env, googleSafeBrowsingApiKey: '' });
    const r = await analyzeWithSafeBrowsing('https://qualquer.com');
    expect(r.status).toBe('unavailable');
    expect(r.score).toBe(0);
  });

  it('retorna score 0 e threats vazio quando URL e limpa', async () => {
    fakePost(200, JSON.stringify({})); // sem matches = limpa
    const r = await analyzeWithSafeBrowsing('https://limpa-gsb-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(0);
    expect(r.threats).toHaveLength(0);
  });

  it('retorna score 20 quando URL tem ameaca', async () => {
    fakePost(200, JSON.stringify({ matches: [{ threatType: 'MALWARE' }] }));
    const r = await analyzeWithSafeBrowsing('https://maliciosa-gsb-test.com');
    expect(r.status).toBe('ok');
    expect(r.score).toBe(20);
    expect(r.threats).toContain('MALWARE');
  });

  it('retorna unavailable em erro de rede', async () => {
    jest.spyOn(https, 'request').mockImplementationOnce((...args: unknown[]) => {
      const req = Object.assign(new EventEmitter(), { destroy: () => {}, write: () => {}, end: () => { setTimeout(() => req.emit('error', new Error('ECONNREFUSED')), 0); } }) as unknown as ClientRequest;
      void args;
      return req;
    });
    const r = await analyzeWithSafeBrowsing('https://erro-gsb-test.com');
    expect(r.status).toBe('unavailable');
  });
});
