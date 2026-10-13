import { Job } from 'bullmq';
import request from 'supertest';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue, AnalysisJobData } from '../src/queues/analysisQueue';
import { processAnalysisJob } from '../src/worker/processor';
import * as redirects from '../src/services/redirects';
import * as vt from '../src/services/virusTotal';
import * as gsb from '../src/services/safeBrowsing';
import * as urlscanSvc from '../src/services/urlscan';
import * as phish from '../src/services/phishTankUrlhaus';
import * as whoisSvc from '../src/services/whois';
import * as lexical from '../src/services/lexicalBR';

const MOCK_HOPS: redirects.HopResult[] = [
  { sequencia: 0, url: 'https://www.exemplo.com.br/worker-test', dominio: 'www.exemplo.com.br', statusHttp: 301, scoreParcial: 0 },
  { sequencia: 1, url: 'https://www.exemplo.com.br/destino', dominio: 'www.exemplo.com.br', statusHttp: 200, scoreParcial: 0 },
];

beforeAll(() => {
  jest.spyOn(redirects, 'followRedirects').mockResolvedValue(MOCK_HOPS);
  jest.spyOn(vt, 'analyzeWithVirusTotal').mockResolvedValue({ score: 5, status: 'ok', malicious: 2, suspicious: 0, total: 70 });
  jest.spyOn(gsb, 'analyzeWithSafeBrowsing').mockResolvedValue({ score: 0, status: 'ok', threats: [] });
  jest.spyOn(urlscanSvc, 'analyzeWithUrlscan').mockResolvedValue({ score: 0, status: 'ok', rawScore: 0, malicious: false, tags: [], screenshotUrl: null });
  jest.spyOn(phish, 'analyzeWithPhishTankUrlhaus').mockResolvedValue({ score: 0, status: 'ok', phishTankFound: false, urlhausStatus: null });
  jest.spyOn(whoisSvc, 'analyzeWithWhois').mockResolvedValue({ score: 0, status: 'ok', domainAgeDays: 365, createdAt: null, sslValid: true, country: null });
  jest.spyOn(lexical, 'analyzeLexicalBR').mockReturnValue({ score: 0, status: 'ok', signals: [] });
});

function makeJob(data: AnalysisJobData): Job<AnalysisJobData> {
  return { id: 'test-job-1', data } as unknown as Job<AnalysisJobData>;
}

const createdSlugs: string[] = [];

afterAll(async () => {
  if (createdSlugs.length > 0) {
    await pool.query('DELETE FROM links WHERE slug = ANY($1)', [createdSlugs]);
  }
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

async function criarEAnalisar(url: string) {
  const res = await request(app).post('/links').send({ url });
  expect(res.status).toBe(201);
  createdSlugs.push(res.body.slug);
  const { rows } = await pool.query<{ id: string }>('SELECT id FROM links WHERE slug = $1', [res.body.slug]);
  const linkId = rows[0].id;
  await processAnalysisJob(makeJob({ linkId }));
  const { rows: l } = await pool.query('SELECT status, score_final, composicao_score FROM links WHERE id = $1', [linkId]);
  const { rows: hops } = await pool.query('SELECT sequencia, analise FROM hops WHERE link_id = $1 ORDER BY sequencia', [linkId]);
  return { link: l[0], hops };
}

describe('processAnalysisJob', () => {
  it('analisa o link, persiste hops e atualiza status/score no banco', async () => {
    const createRes = await request(app)
      .post('/links')
      .send({ url: 'https://www.exemplo.com.br/worker-test' });

    expect(createRes.status).toBe(201);
    const { slug } = createRes.body;
    createdSlugs.push(slug);

    const { rows } = await pool.query<{ id: string }>('SELECT id FROM links WHERE slug = $1', [
      slug,
    ]);
    const linkId = rows[0].id;

    await processAnalysisJob(makeJob({ linkId }));

    const { rows: updated } = await pool.query(
      'SELECT status, score_final, composicao_score FROM links WHERE id = $1',
      [linkId],
    );
    expect(updated[0].status).toBe('analisado');
    expect(typeof updated[0].score_final).toBe('number');
    expect(updated[0].composicao_score.total_hops).toBeGreaterThanOrEqual(1);
    // instrumentação do P95 (PTG 3.6): tempo total e latência por fonte
    expect(typeof updated[0].composicao_score.tempo_analise_ms).toBe('number');
    const { rows: h } = await pool.query('SELECT analise FROM hops WHERE link_id = $1 ORDER BY sequencia LIMIT 1', [linkId]);
    expect(Object.keys(h[0].analise.latenciaMs).sort()).toEqual(['phishtank_urlhaus', 'safe_browsing', 'urlscan', 'virustotal', 'whois_ssl']);

    const { rows: hopsRows } = await pool.query(
      'SELECT sequencia, url, dominio, status_http FROM hops WHERE link_id = $1 ORDER BY sequencia',
      [linkId],
    );
    expect(hopsRows.length).toBeGreaterThanOrEqual(1);
    expect(hopsRows[0].sequencia).toBe(0);
    expect(hopsRows[0].url).toBe('https://www.exemplo.com.br/worker-test');
  });

  it('lanca erro quando o linkId nao existe no banco', async () => {
    const fakeId = '00000000-0000-0000-0000-000000000000';
    await expect(processAnalysisJob(makeJob({ linkId: fakeId }))).rejects.toThrow(
      'Link nao encontrado para analise',
    );
  });

  describe('piso por evidência definitiva', () => {
    afterEach(() => {
      // restaura os mocks padrão (sem alertas) para os demais testes
      jest.spyOn(gsb, 'analyzeWithSafeBrowsing').mockResolvedValue({ score: 0, status: 'ok', threats: [] });
      jest.spyOn(urlscanSvc, 'analyzeWithUrlscan').mockResolvedValue({ score: 0, status: 'ok', rawScore: 0, malicious: false, tags: [], screenshotUrl: null });
    });

    it('Safe Browsing com ameaça leva a crítico (>= 80) e preserva o score aditivo', async () => {
      jest.spyOn(gsb, 'analyzeWithSafeBrowsing').mockResolvedValue({ score: 20, status: 'ok', threats: ['SOCIAL_ENGINEERING'] });

      const { link, hops } = await criarEAnalisar('https://www.exemplo.com.br/piso-gsb');

      // soma aditiva = VT 5 + GSB 20 = 25 (abaixo de "alto"), mas o piso eleva para 80
      expect(link.score_final).toBe(80);
      expect(link.composicao_score.tier).toBe('critico');
      expect(link.composicao_score.score_aditivo).toBe(25);
      expect(link.composicao_score.escalonamento).toEqual(['safe_browsing']);
      expect(hops[0].analise.scoreAditivo).toBe(25);
      expect(hops[0].analise.escalonamento).toEqual(['safe_browsing']);
    });

    it('urlscan malicious leva a alto (>= 50)', async () => {
      jest.spyOn(urlscanSvc, 'analyzeWithUrlscan').mockResolvedValue({ score: 10, status: 'ok', rawScore: 80, malicious: true, tags: [], screenshotUrl: null });

      const { link } = await criarEAnalisar('https://www.exemplo.com.br/piso-urlscan');

      expect(link.score_final).toBe(50);
      expect(link.composicao_score.tier).toBe('alto');
      expect(link.composicao_score.score_aditivo).toBe(15);
    });

    it('sem evidência definitiva o score continua sendo a soma (sem piso)', async () => {
      const { link } = await criarEAnalisar('https://www.exemplo.com.br/sem-piso');

      expect(link.score_final).toBe(5);
      expect(link.composicao_score.score_aditivo).toBe(5);
      expect(link.composicao_score.escalonamento).toEqual([]);
    });
  });
});

describe('variantes de score para o experimento A/B', () => {
  afterEach(() => {
    jest.spyOn(lexical, 'analyzeLexicalBR').mockReturnValue({ score: 0, status: 'ok', signals: [] });
    jest.spyOn(whoisSvc, 'analyzeWithWhois').mockResolvedValue({ score: 0, status: 'ok', domainAgeDays: 365, createdAt: null, sslValid: true, country: null });
  });

  it('calcula "sem BR" e "sem WHOIS/SSL" a partir das MESMAS respostas das fontes (exatas, sem subtrair depois)', async () => {
    jest.spyOn(lexical, 'analyzeLexicalBR').mockReturnValue({ score: 4, status: 'ok', signals: [] });
    jest.spyOn(whoisSvc, 'analyzeWithWhois').mockResolvedValue({ score: 3, status: 'ok', domainAgeDays: 365, createdAt: null, sslValid: false, country: null });

    const { link, hops } = await criarEAnalisar('https://www.exemplo.com.br/variantes');

    // VT 5 + léxico 4 + WHOIS 3 = 12
    expect(link.composicao_score.score_aditivo).toBe(12);
    expect(link.composicao_score.score_aditivo_sem_br).toBe(8);     // 12 - léxico
    expect(link.composicao_score.score_aditivo_sem_whois).toBe(9);  // 12 - whois
    expect(link.composicao_score.score_final_sem_br).toBe(8);       // sem piso (nenhuma evidência definitiva)
    expect(hops[0].analise.variantes).toEqual({ semBr: 8, semWhois: 9, finalSemBr: 8 });
  });

  it('o piso por evidência definitiva vale também na variante sem BR (não depende do léxico)', async () => {
    jest.spyOn(gsb, 'analyzeWithSafeBrowsing').mockResolvedValue({ score: 20, status: 'ok', threats: ['SOCIAL_ENGINEERING'] });
    jest.spyOn(lexical, 'analyzeLexicalBR').mockReturnValue({ score: 6, status: 'ok', signals: [] });

    const { link } = await criarEAnalisar('https://www.exemplo.com.br/variantes-piso');

    expect(link.score_final).toBe(80);                              // aditivo 31 elevado pelo piso
    expect(link.composicao_score.score_aditivo_sem_br).toBe(25);    // 31 - 6
    expect(link.composicao_score.score_final_sem_br).toBe(80);      // o piso continua valendo sem o léxico
    jest.spyOn(gsb, 'analyzeWithSafeBrowsing').mockResolvedValue({ score: 0, status: 'ok', threats: [] });
  });
});
