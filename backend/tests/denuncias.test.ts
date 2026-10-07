import request from 'supertest';
import jwt from 'jsonwebtoken';
import { app } from '../src/index';
import { pool } from '../src/db/pool';
import { redis } from '../src/db/redis';
import { env } from '../src/config/env';
import { analysisQueue } from '../src/queues/analysisQueue';
import { sanitizeDescricao, sessionHash, DESCRICAO_MAX } from '../src/services/denuncias';

const SLUG = 'dnTest01';
const ADMIN_EMAIL = 'admin-denuncias-test@lupa.test';
const USER_EMAIL = 'user-denuncias-test@lupa.test';
let linkId: string;
let adminToken: string;
let userToken: string;

async function limparLimite() {
  const keys = await redis.keys('rl:report:*');
  if (keys.length) await redis.del(...keys);
}

beforeAll(async () => {
  const link = await pool.query<{ id: string }>(
    `INSERT INTO links (slug, url_original, status, score_final)
     VALUES ($1, 'https://exemplo-golpe.test/login', 'analisado', 10) RETURNING id`,
    [SLUG],
  );
  linkId = link.rows[0].id;

  const mk = async (email: string, papel: string) => {
    const r = await pool.query<{ id: string }>(
      `INSERT INTO usuarios (email, papel, password_hash) VALUES ($1, $2, 'x') RETURNING id`,
      [email, papel],
    );
    return jwt.sign({ userId: r.rows[0].id, email }, env.jwtSecret);
  };
  adminToken = await mk(ADMIN_EMAIL, 'admin');
  userToken = await mk(USER_EMAIL, 'usuario');
});

beforeEach(async () => {
  await pool.query('DELETE FROM denuncias WHERE link_id = $1', [linkId]);
  await limparLimite();
});

afterAll(async () => {
  await limparLimite();
  await pool.query('DELETE FROM links WHERE slug = $1', [SLUG]);
  await pool.query('DELETE FROM usuarios WHERE email = ANY($1)', [[ADMIN_EMAIL, USER_EMAIL]]);
  await analysisQueue.close();
  await pool.end();
  redis.disconnect();
});

describe('sanitizeDescricao / sessionHash', () => {
  it('remove caracteres de controle e normaliza espaços', () => {
    expect(sanitizeDescricao('  oi\u0000   mundo\u0007 ')).toEqual({ ok: true, value: 'oi mundo' });
  });
  it('vazio vira null; tipo errado e excesso são rejeitados', () => {
    expect(sanitizeDescricao('   ')).toEqual({ ok: true, value: null });
    expect(sanitizeDescricao(undefined)).toEqual({ ok: true, value: null });
    expect(sanitizeDescricao(123)).toEqual({ ok: false });
    expect(sanitizeDescricao('a'.repeat(DESCRICAO_MAX + 1))).toEqual({ ok: false });
    expect(sanitizeDescricao('a'.repeat(DESCRICAO_MAX))).toMatchObject({ ok: true });
  });
  it('hash de sessão é determinístico, não contém o IP e muda no dia seguinte', () => {
    const d1 = new Date('2026-10-07T10:00:00Z');
    const h = sessionHash('203.0.113.9', 'UA', d1);
    expect(h).toHaveLength(64);
    expect(h).toBe(sessionHash('203.0.113.9', 'UA', d1));
    expect(h).not.toContain('203.0.113.9');
    expect(h).not.toBe(sessionHash('203.0.113.9', 'UA', new Date('2026-10-08T10:00:00Z')));
    expect(h).not.toBe(sessionHash('203.0.113.10', 'UA', d1));
  });
});

describe('POST /links/:slug/report', () => {
  it('registra denúncia em link de risco BAIXO e grava motivo/vetor/descrição', async () => {
    const res = await request(app)
      .post(`/links/${SLUG}/report`)
      .send({ motivo: 'imita_instituicao', vetor: 'whatsapp', descricao: 'Recebi no zap' });
    expect(res.status).toBe(201);
    expect(res.body.status).toBe('registrada');

    const row = await pool.query('SELECT motivo, vetor, descricao, status, sessao_anonima FROM denuncias WHERE link_id = $1', [linkId]);
    expect(row.rows).toHaveLength(1);
    expect(row.rows[0]).toMatchObject({ motivo: 'imita_instituicao', vetor: 'whatsapp', descricao: 'Recebi no zap', status: 'pendente' });
    expect(row.rows[0].sessao_anonima).toHaveLength(64);
  });

  it('NÃO altera score nem status do link (denúncia só aciona revisão)', async () => {
    await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'golpe_pix' });
    const l = await pool.query('SELECT score_final, status FROM links WHERE id = $1', [linkId]);
    expect(l.rows[0]).toMatchObject({ score_final: 10, status: 'analisado' });
  });

  it('segunda denúncia da mesma sessão no mesmo link é deduplicada', async () => {
    await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro' });
    const res = await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro' });
    expect(res.status).toBe(200);
    expect(res.body.status).toBe('duplicada');
    const n = await pool.query('SELECT count(*)::int AS n FROM denuncias WHERE link_id = $1', [linkId]);
    expect(n.rows[0].n).toBe(1);
  });

  it('valida motivo, vetor, descrição e link inexistente', async () => {
    expect((await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'xyz' })).status).toBe(400);
    expect((await request(app).post(`/links/${SLUG}/report`).send({})).status).toBe(400);
    expect((await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro', vetor: 'pombo' })).status).toBe(400);
    expect((await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro', descricao: 'a'.repeat(501) })).status).toBe(400);
    expect((await request(app).post('/links/naoexiste/report').send({ motivo: 'outro' })).status).toBe(404);
  });

  it('limita requisições por IP (429 + Retry-After)', async () => {
    const max = env.denunciaMaxPorHora;
    for (let i = 0; i < max; i++) {
      const r = await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro' });
      expect(r.status).not.toBe(429);
    }
    const bloqueada = await request(app).post(`/links/${SLUG}/report`).send({ motivo: 'outro' });
    expect(bloqueada.status).toBe(429);
    expect(bloqueada.headers['retry-after']).toBeDefined();
  });

  it('o endpoint de eventos não aceita mais clique_denunciar', async () => {
    const r = await request(app).post(`/links/${SLUG}/event`).send({ tipo: 'clique_denunciar' });
    expect(r.status).toBe(400);
  });
});

describe('revisão (admin)', () => {
  async function inserirSessoes(n: number) {
    for (let i = 0; i < n; i++) {
      await pool.query(
        `INSERT INTO denuncias (link_id, sessao_anonima, motivo, vetor, descricao) VALUES ($1, $2, 'pede_dados', 'sms', 'texto <b>x</b>')`,
        [linkId, `sessao-${i}`.padEnd(64, '0')],
      );
    }
  }

  it('exige autenticação e papel admin', async () => {
    expect((await request(app).get('/admin/denuncias')).status).toBe(401);
    expect((await request(app).get('/admin/denuncias').set('Authorization', `Bearer ${userToken}`)).status).toBe(403);
    expect((await request(app).patch(`/admin/denuncias/${SLUG}`).set('Authorization', `Bearer ${userToken}`).send({ status: 'confirmada' })).status).toBe(403);
  });

  it('marca "em revisão" ao atingir o limiar de sessões distintas', async () => {
    await inserirSessoes(env.denunciaLimiarRevisao - 1);
    let res = await request(app).get('/admin/denuncias').set('Authorization', `Bearer ${adminToken}`);
    let item = res.body.links.find((l: { slug: string }) => l.slug === SLUG);
    expect(item.emRevisao).toBe(false);

    await pool.query(`INSERT INTO denuncias (link_id, sessao_anonima, motivo) VALUES ($1, $2, 'outro')`, [linkId, 'ultima'.padEnd(64, '0')]);
    res = await request(app).get('/admin/denuncias').set('Authorization', `Bearer ${adminToken}`);
    item = res.body.links.find((l: { slug: string }) => l.slug === SLUG);
    expect(item.emRevisao).toBe(true);
    expect(item.pendentes).toBe(env.denunciaLimiarRevisao);
    expect(item.tier).toBe('baixo');
    expect(item.motivos.pede_dados).toBe(env.denunciaLimiarRevisao - 1);
  });

  it('confirmar/descartar revisa as pendentes e NÃO muda o score do link', async () => {
    await inserirSessoes(2);
    const r = await request(app).patch(`/admin/denuncias/${SLUG}`).set('Authorization', `Bearer ${adminToken}`).send({ status: 'confirmada' });
    expect(r.status).toBe(200);
    expect(r.body.revisadas).toBe(2);

    const d = await pool.query(`SELECT status, revisado_em, revisado_por FROM denuncias WHERE link_id = $1`, [linkId]);
    expect(d.rows.every((x) => x.status === 'confirmada' && x.revisado_em && x.revisado_por)).toBe(true);
    const l = await pool.query('SELECT score_final FROM links WHERE id = $1', [linkId]);
    expect(l.rows[0].score_final).toBe(10);

    // sem pendentes → 404; status inválido → 400
    expect((await request(app).patch(`/admin/denuncias/${SLUG}`).set('Authorization', `Bearer ${adminToken}`).send({ status: 'descartada' })).status).toBe(404);
    expect((await request(app).patch(`/admin/denuncias/${SLUG}`).set('Authorization', `Bearer ${adminToken}`).send({ status: 'x' })).status).toBe(400);
  });
});
