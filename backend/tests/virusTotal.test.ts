import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithVirusTotal, _resetRateLimitForTests } from '../src/services/virusTotal';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';
import * as envModule from '../src/config/env';

beforeEach(() => _resetRateLimitForTests());
afterEach(() => jest.restoreAllMocks());

afterAll(async () => {
  await pool.query("DELETE FROM cache_externo WHERE fonte = 'virustotal'");
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

const VT_STATS = { malicious: 10, suspicious: 2, undetected: 60, harmless: 20, timeout: 0 };
const VT_OK_BODY = JSON.stringify({ data: { attributes: { last_analysis_stats: VT_STATS } } });

function fakeHttpsGet(statusCode: number, body: string) {
  return jest
    .spyOn(https, 'get')
    .mockImplementationOnce((...args: unknown[]) => {
      const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
      const res = Object.assign(new EventEmitter(), { statusCode }) as unknown as IncomingMessage;
      setTimeout(() => { res.emit('data', Buffer.from(body)); res.emit('end'); }, 0);
      const req = Object.assign(new EventEmitter(), { destroy: () => {} }) as unknown as ClientRequest;
      if (cb) cb(res);
      return req;
    });
}

describe('analyzeWithVirusTotal', () => {
  it('retorna unavailable quando a chave nao esta configurada', async () => {
    jest.replaceProperty(envModule, 'env', { ...envModule.env, virusTotalApiKey: '' });
    const result = await analyzeWithVirusTotal('https://qualquer-sem-chave.com');
    expect(result.status).toBe('unavailable');
    expect(result.score).toBe(0);
  });

  it('calcula score correto a partir dos stats do VT', async () => {
    fakeHttpsGet(200, VT_OK_BODY);
    const result = await analyzeWithVirusTotal('https://malicioso-unit-test.com');
    // malicious=10 + suspicious*0.5=1 = 11; total=92; round(11/92 * 25) = 3
    expect(result.status).toBe('ok');
    expect(result.score).toBe(3);
    expect(result.malicious).toBe(10);
    expect(result.total).toBe(92);
  });

  it('retorna cache hit na segunda chamada sem nova requisicao HTTP', async () => {
    const url = 'https://cache-hit-unit-test.com';
    fakeHttpsGet(200, VT_OK_BODY);
    await analyzeWithVirusTotal(url);

    // restaura spies antes de criar novo spy de verificação
    jest.restoreAllMocks();
    const spy = jest.spyOn(https, 'get');

    const cached = await analyzeWithVirusTotal(url);
    expect(spy).not.toHaveBeenCalled();
    expect(cached.status).toBe('ok');
  });

  it('retorna unavailable em erro de rede sem lancar excecao', async () => {
    jest.spyOn(https, 'get').mockImplementationOnce((...args: unknown[]) => {
      const req = Object.assign(new EventEmitter(), { destroy: () => {} }) as unknown as ClientRequest;
      setTimeout(() => req.emit('error', new Error('ECONNREFUSED')), 0);
      void args;
      return req;
    });
    const result = await analyzeWithVirusTotal('https://rede-erro-unit-test.com');
    expect(result.status).toBe('unavailable');
    expect(result.score).toBe(0);
  });
});
