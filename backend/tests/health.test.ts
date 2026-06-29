import request from 'supertest';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

afterAll(async () => {
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

describe('GET /health', () => {
  it('retorna 200 com db e redis conectados quando a infra esta de pe', async () => {
    const response = await request(app).get('/health');

    expect(response.status).toBe(200);
    expect(response.body).toEqual({
      status: 'ok',
      db: 'connected',
      redis: 'connected',
    });
  });
});
