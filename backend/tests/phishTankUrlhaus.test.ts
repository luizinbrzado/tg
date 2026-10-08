import https from 'node:https';
import { ClientRequest, IncomingMessage } from 'node:http';
import { EventEmitter } from 'node:events';
import { analyzeWithPhishTankUrlhaus, _resetPhishTankRateLimitForTests } from '../src/services/phishTankUrlhaus';
import { parseUrlhausCsv, _setUrlhausIndexForTests, UrlhausStatus } from '../src/services/urlhausFeed';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

beforeEach(() => {
  _resetPhishTankRateLimitForTests();
  _setUrlhausIndexForTests(new Map<string, UrlhausStatus>()); // feed carregado e vazio: nada listado
});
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
    });
    const r = await analyzeWithPhishTankUrlhaus('https://limpa-phish-test2.com');
    expect(r.score).toBe(0);
    expect(r.phishTankFound).toBe(false);
    expect(r.urlhausStatus).toBeNull();
    expect(r.urlhausDisponivel).toBe(true);
  });

  it('retorna score 15 quando verificado no PhishTank', async () => {
    fakeRequestByHost({
      'checkurl.phishtank.com': JSON.stringify({ results: { in_database: true, verified: 'yes' } }),
    });
    const r = await analyzeWithPhishTankUrlhaus('https://phish-encontrado-test2.com');
    expect(r.score).toBe(15);
    expect(r.phishTankFound).toBe(true);
  });

  it('retorna score 12 quando URLhaus detecta URL ativa', async () => {
    _setUrlhausIndexForTests(new Map<string, UrlhausStatus>([['https://urlhaus-ativo-test2.com', 'is_online']]));
    fakeRequestByHost({
      'checkurl.phishtank.com': JSON.stringify({ results: { in_database: false } }),
    });
    const r = await analyzeWithPhishTankUrlhaus('https://urlhaus-ativo-test2.com');
    expect(r.score).toBe(12);
    expect(r.urlhausStatus).toBe('is_online');
  });

  it('URLhaus offline no feed vale 5 pontos', async () => {
    _setUrlhausIndexForTests(new Map<string, UrlhausStatus>([['https://urlhaus-offline-test2.com/x', 'is_offline']]));
    fakeRequestByHost({ 'checkurl.phishtank.com': JSON.stringify({ results: { in_database: false } }) });
    const r = await analyzeWithPhishTankUrlhaus('https://urlhaus-offline-test2.com/x');
    expect(r.score).toBe(5);
    expect(r.urlhausStatus).toBe('is_offline');
  });

  it('feed indisponivel NAO e tratado como "limpo": urlhausDisponivel = false', async () => {
    _setUrlhausIndexForTests(null);
    jest.spyOn(https, 'get').mockImplementation(() => { throw new Error('sem rede'); });
    fakeRequestByHost({ 'checkurl.phishtank.com': JSON.stringify({ results: { in_database: false } }) });
    const r = await analyzeWithPhishTankUrlhaus('https://feed-fora-test2.com');
    expect(r.urlhausStatus).toBeNull();
    expect(r.urlhausDisponivel).toBe(false);
  });
});

describe('parseUrlhausCsv', () => {
  const csv = [
    '# comentario',
    '"1","2026-10-08 10:00:00","http://a.example/x.sh","online","2026-10-08 10:00:00","malware_download","elf","https://urlhaus.abuse.ch/url/1/","r"',
    '"2","2026-10-07 10:00:00","http://b.example/y.exe","offline","2026-10-07 10:00:00","malware_download","exe","https://urlhaus.abuse.ch/url/2/","r"',
    'linha invalida',
  ].join('\n');
  it('le URL e status online/offline e ignora comentarios e linhas invalidas', () => {
    const m = parseUrlhausCsv(csv);
    expect(m.get('http://a.example/x.sh')).toBe('is_online');
    expect(m.get('http://b.example/y.exe')).toBe('is_offline');
    expect(m.size).toBe(2);
  });
});
