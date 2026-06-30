import request from 'supertest';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { analysisQueue } from '../src/queues/analysisQueue';

const createdSlugs: string[] = [];

afterAll(async () => {
  if (createdSlugs.length > 0) {
    await pool.query('DELETE FROM links WHERE slug = ANY($1)', [createdSlugs]);
  }
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

describe('POST /links', () => {
  it('cria um link e retorna a URL encurtada (caminho feliz)', async () => {
    const response = await request(app)
      .post('/links')
      .send({ url: 'https://www.exemplo.com.br/pagina' });

    expect(response.status).toBe(201);
    expect(response.body.slug).toHaveLength(8);
    expect(response.body.shortUrl).toContain(response.body.slug);
    expect(response.body.urlOriginal).toBe('https://www.exemplo.com.br/pagina');
    expect(response.body.status).toBe('pendente');

    createdSlugs.push(response.body.slug);
  });

  it('rejeita corpo sem uma URL http(s) valida', async () => {
    const response = await request(app).post('/links').send({ url: 'nao-e-uma-url' });

    expect(response.status).toBe(400);
    expect(response.body.error).toBeDefined();
  });

  it('rejeita requisicao sem o campo url', async () => {
    const response = await request(app).post('/links').send({});

    expect(response.status).toBe(400);
  });
});

describe('GET /links/:slug (analise completa)', () => {
  it('retorna 404 para slug inexistente', async () => {
    const response = await request(app).get('/links/naoexiste99');
    expect(response.status).toBe(404);
  });

  it('retorna JSON com analise do link criado', async () => {
    const created = await request(app)
      .post('/links')
      .send({ url: 'https://www.exemplo.com.br/analise-test' });
    createdSlugs.push(created.body.slug);

    const response = await request(app).get(`/links/${created.body.slug}`);

    expect(response.status).toBe(200);
    expect(response.body.slug).toBe(created.body.slug);
    expect(response.body.urlOriginal).toBe('https://www.exemplo.com.br/analise-test');
    expect(response.body.status).toBe('pendente'); // worker ainda nao processou
    expect(response.body.shortUrl).toContain(created.body.slug);
  });
});

describe('GET /:slug', () => {
  it('redireciona (302) para a tela de preview no frontend quando o slug existe', async () => {
    const created = await request(app)
      .post('/links')
      .send({ url: 'https://www.exemplo.com.br/outra-pagina' });
    createdSlugs.push(created.body.slug);

    const response = await request(app).get(`/${created.body.slug}`);

    expect(response.status).toBe(302);
    expect(response.headers.location).toContain(`/preview/${created.body.slug}`);
  });

  it('redireciona para /preview/nao-encontrado quando o slug nao existe', async () => {
    const response = await request(app).get('/slug-que-nao-existe');

    expect(response.status).toBe(302);
    expect(response.headers.location).toContain('/preview/nao-encontrado');
  });
});
