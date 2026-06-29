import { Job } from 'bullmq';
import request from 'supertest';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue, AnalysisJobData } from '../src/queues/analysisQueue';
import { processAnalysisJob } from '../src/worker/processor';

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
  it('marca o link como analisado com score 50 e composicao_score mock', async () => {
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
    expect(updated[0].score_final).toBe(50);
    expect(updated[0].composicao_score.mock).toBe(true);
  });

  it('lanca erro quando o linkId nao existe no banco', async () => {
    const fakeId = '00000000-0000-0000-0000-000000000000';
    await expect(processAnalysisJob(makeJob({ linkId: fakeId }))).rejects.toThrow(
      'Link nao encontrado para analise',
    );
  });
});
