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

// POST /scan simulado (https.request)
function fakePost(statusCode: number, body: object) {
  return jest.spyOn(https, 'request').mockImplementation((...args: unknown[]) => {
    const cb = args.find((a) => typeof a === 'function') as (res: IncomingMessage) => void;
    const res = Object.assign(new EventEmitter(), { statusCode }) as unknown as IncomingMessage;
    const req = Object.assign(new EventEmitter(), {
      destroy: () => {},
      write: () => true,
      end: () => { setTimeout(() => { res.emit('data', Buffer.from(JSON.stringify(body))); res.emit('end'); }, 0); },
    }) as unknown as ClientRequest;
    if (cb) cb(res);
    return req;
  });
}

// esperas zeradas e prazo curto, para o polling não atrasar os testes
function fastEnv(over: Partial<typeof envModule.env> = {}) {
  jest.replaceProperty(envModule, 'env', {
    ...envModule.env,
    urlscanApiKey: 'chave-teste',
    urlscanSubmit: true,
    urlscanFirstWaitMs: 0,
    urlscanPollMs: 1,
    urlscanScanTimeoutMs: 200,
    ...over,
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

  it('retorna not_found quando dominio nunca foi escaneado e a submissao esta desligada', async () => {
    fastEnv({ urlscanSubmit: false });
    fakeGet([{ statusCode: 200, body: SEARCH_MISS }]);
    const r = await analyzeWithUrlscan('https://nunca-escaneado-urlscan-test2.com');
    expect(r.status).toBe('not_found');
    expect(r.score).toBe(0);
  });

  describe('submissao de URLs sem scan recente', () => {
    const READY = JSON.stringify({ verdicts: { overall: { score: 90, malicious: true, tags: ['phishing'] } } });
    const NOT_READY = { statusCode: 404, body: '{}' };

    it('sem scan existente: submete, espera o scan e devolve o veredito com screenshot', async () => {
      fastEnv();
      const post = fakePost(200, { uuid: 'uuid-novo-1' });
      fakeGet([
        { statusCode: 200, body: SEARCH_MISS },      // search
        NOT_READY,                                    // poll 1: ainda processando
        { statusCode: 200, body: READY },             // poll 2: pronto
      ]);

      const r = await analyzeWithUrlscan('https://nova-submissao-test.com/login');

      expect(post).toHaveBeenCalledTimes(1);
      expect(r.status).toBe('ok');
      expect(r.origem).toBe('submissao');
      expect(r.malicious).toBe(true);
      expect(r.score).toBe(18); // round(90/100 * 20)
      expect(r.screenshotUrl).toBe('https://urlscan.io/screenshots/uuid-novo-1.png');
    });

    it('scan existente mas antigo (> 7 dias): submete um novo', async () => {
      fastEnv();
      const antigo = JSON.stringify({ results: [{ _id: 'uuid-velho', task: { time: '2020-01-01T00:00:00.000Z' } }] });
      const post = fakePost(200, { uuid: 'uuid-novo-2' });
      fakeGet([
        { statusCode: 200, body: antigo },
        { statusCode: 200, body: RESULT_MALICIOUS },
      ]);

      const r = await analyzeWithUrlscan('https://scan-antigo-test.com');
      expect(post).toHaveBeenCalledTimes(1);
      expect(r.origem).toBe('submissao');
    });

    it('scan existente e recente: reaproveita e NAO submete', async () => {
      fastEnv();
      const recente = JSON.stringify({ results: [{ _id: 'uuid-rec', task: { time: new Date().toISOString() } }] });
      const post = fakePost(200, { uuid: 'nao-deveria-usar' });
      fakeGet([
        { statusCode: 200, body: recente },
        { statusCode: 200, body: RESULT_CLEAN },
      ]);

      const r = await analyzeWithUrlscan('https://scan-recente-test.com');
      expect(post).not.toHaveBeenCalled();
      expect(r.origem).toBe('busca');
    });

    it('limite de submissoes (429): sem scan nenhum, retorna unavailable sem lancar', async () => {
      fastEnv();
      fakePost(429, { message: 'Rate limit' });
      fakeGet([{ statusCode: 200, body: SEARCH_MISS }]);

      const r = await analyzeWithUrlscan('https://limite-submissao-test.com');
      expect(r.status).toBe('unavailable');
      expect(r.score).toBe(0);
    });

    it('submissao falha mas existia scan antigo: usa o antigo em vez de ficar sem sinal', async () => {
      fastEnv();
      const antigo = JSON.stringify({ results: [{ _id: 'uuid-velho-2', task: { time: '2020-01-01T00:00:00.000Z' } }] });
      fakePost(400, { message: 'Prevented from scanning' });
      fakeGet([
        { statusCode: 200, body: antigo },
        { statusCode: 200, body: RESULT_MALICIOUS },
      ]);

      const r = await analyzeWithUrlscan('https://recusada-test.com');
      expect(r.status).toBe('ok');
      expect(r.origem).toBe('busca');
      expect(r.malicious).toBe(true);
    });

    it('prazo esgotado sem resultado: unavailable (nao trava a analise)', async () => {
      fastEnv({ urlscanScanTimeoutMs: 30 });
      fakePost(200, { uuid: 'uuid-lento' });
      fakeGet([{ statusCode: 200, body: SEARCH_MISS }, NOT_READY]); // 404 em todos os polls seguintes

      const r = await analyzeWithUrlscan('https://scan-lento-test.com');
      expect(r.status).toBe('unavailable');
    });
  });
});
