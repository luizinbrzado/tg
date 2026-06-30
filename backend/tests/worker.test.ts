import { Job } from 'bullmq';
import request from 'supertest';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue, AnalysisJobData } from '../src/queues/analysisQueue';
import { processAnalysisJob } from '../src/worker/processor';
import * as redirects from '../src/services/redirects';
import * as vt from '../src/services/virusTotal';

const MOCK_HOPS: redirects.HopResult[] = [
  { sequencia: 0, url: 'https://www.exemplo.com.br/worker-test', dominio: 'www.exemplo.com.br', statusHttp: 301, scoreParcial: 0 },
  { sequencia: 1, url: 'https://www.exemplo.com.br/destino', dominio: 'www.exemplo.com.br', statusHttp: 200, scoreParcial: 0 },
];

beforeAll(() => {
  jest.spyOn(redirects, 'followRedirects').mockResolvedValue(MOCK_HOPS);
  jest.spyOn(vt, 'analyzeWithVirusTotal').mockResolvedValue({
    score: 5, status: 'ok', malicious: 2, suspicious: 0, total: 70,
  });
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
});
