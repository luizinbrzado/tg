import { Router } from 'express';
import { env } from '../config/env';
import { pool } from '../db/pool';
import { asyncHandler } from '../middleware/asyncHandler';
import { requireAuth, optionalAuth } from '../middleware/requireAuth';
import { createLink, findLinkBySlug, resetAndReanalyze } from '../services/links';
import { getTier, SOURCE_MAX } from '../services/scoring';

export const linksRouter = Router();

function isValidHttpUrl(value: string): boolean {
  try {
    const parsed = new URL(value);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

linksRouter.post(
  '/links',
  optionalAuth,
  asyncHandler(async (req, res) => {
    const { url } = req.body ?? {};

    if (typeof url !== 'string' || !isValidHttpUrl(url)) {
      res.status(400).json({ error: 'Campo "url" deve ser uma URL http(s) valida' });
      return;
    }

    // usuario_id vem do token JWT se autenticado; null se anônimo
    const usuarioId = req.user?.userId ?? null;
    const link = await createLink(url, usuarioId);

    res.status(201).json({
      slug: link.slug,
      shortUrl: `${env.baseUrl}/${link.slug}`,
      urlOriginal: link.url_original,
      status: link.status,
    });
  }),
);

// Retorna os links do usuário autenticado para o dashboard
linksRouter.get(
  '/user/links',
  requireAuth,
  asyncHandler(async (req, res) => {
    const result = await pool.query(
      `SELECT slug, url_original, status, score_final, composicao_score, criado_em, erro_mensagem
       FROM links
       WHERE usuario_id = $1
       ORDER BY criado_em DESC
       LIMIT 50`,
      [req.user!.userId],
    );

    res.json(
      result.rows.map((l) => ({
        slug: l.slug,
        shortUrl: `${env.baseUrl}/${l.slug}`,
        urlOriginal: l.url_original,
        status: l.status,
        erroMensagem: l.erro_mensagem ?? null,
        scoreFinal: l.score_final,
        tier: l.score_final != null ? getTier(l.score_final) : null,
        criadoEm: l.criado_em,
      })),
    );
  }),
);

// Retorna a análise completa do link — sem redirecionar.
// Destinado à interface do Marco 8 e ao experimento do Marco 11.
linksRouter.get(
  '/links/:slug',
  asyncHandler(async (req, res) => {
    const { slug } = req.params;

    const linkResult = await pool.query(
      'SELECT id, slug, url_original, status, score_final, composicao_score, criado_em FROM links WHERE slug = $1',
      [slug],
    );

    if (linkResult.rows.length === 0) {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }

    const link = linkResult.rows[0];

    const hopsResult = await pool.query(
      `SELECT sequencia, url, dominio, status_http, score_parcial, analise
       FROM hops WHERE link_id = $1 ORDER BY sequencia`,
      [link.id],
    );

    const composicao = link.composicao_score ?? {};

    res.json({
      slug: link.slug,
      shortUrl: `${env.baseUrl}/${link.slug}`,
      urlOriginal: link.url_original,
      status: link.status,
      erroMensagem: link.erro_mensagem ?? null,
      scoreFinal: link.score_final ?? null,
      tier: link.score_final != null ? (composicao.tier ?? getTier(link.score_final)) : null,
      hopCritico: composicao.hop_critico ?? null,
      totalHops: composicao.total_hops ?? hopsResult.rows.length,
      tempoAnaliseMs: composicao.tempo_analise_ms ?? null,
      // Variantes para o experimento (ver worker/processor.ts)
      scoreAditivo: composicao.score_aditivo ?? null,
      scoreAditivoSemBr: composicao.score_aditivo_sem_br ?? null,
      scoreAditivoSemWhois: composicao.score_aditivo_sem_whois ?? null,
      scoreFinalSemBr: composicao.score_final_sem_br ?? null,
      // O teto exibido vem de SOURCE_MAX no momento da leitura (e não do que ficou gravado na análise),
      // para links analisados antes de um ajuste de pesos não mostrarem teto desatualizado.
      fontes: composicao.fontes
        ? Object.fromEntries(
            Object.entries(composicao.fontes as Record<string, { score: number; max: number; status: string }>).map(
              ([k, v]) => [k, { ...v, max: SOURCE_MAX[k] ?? v.max }],
            ),
          )
        : null,
      criadoEm: link.criado_em,
      hops: hopsResult.rows.map((h) => ({
        sequencia: h.sequencia,
        url: h.url,
        dominio: h.dominio,
        statusHttp: h.status_http,
        scoreParcial: h.score_parcial,
        analise: h.analise,
      })),
    });
  }),
);

// Reanalisa um link com erro ou já analisado (cria novo job e reseta status)
linksRouter.post(
  '/links/:slug/retry',
  requireAuth,
  asyncHandler(async (req, res) => {
    const result = await pool.query<{ id: string; usuario_id: string }>(
      'SELECT id, usuario_id FROM links WHERE slug = $1',
      [req.params.slug],
    );

    if (!result.rows.length) {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }

    const link = result.rows[0];
    if (link.usuario_id !== req.user!.userId) {
      res.status(403).json({ error: 'Sem permissao para reanalisar este link' });
      return;
    }

    await resetAndReanalyze(link.id);

    res.json({ message: 'Reanalise enfileirada com sucesso' });
  }),
);

// Remove o link e todos os dados associados (hops, analises, etc.)
linksRouter.delete(
  '/links/:slug',
  requireAuth,
  asyncHandler(async (req, res) => {
    const result = await pool.query<{ id: string; usuario_id: string }>(
      'SELECT id, usuario_id FROM links WHERE slug = $1',
      [req.params.slug],
    );

    if (!result.rows.length) {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }

    const link = result.rows[0];
    if (link.usuario_id !== req.user!.userId) {
      res.status(403).json({ error: 'Sem permissao para remover este link' });
      return;
    }

    await pool.query('DELETE FROM links WHERE id = $1', [link.id]);

    res.status(204).end();
  }),
);

// Evento anônimo de navegação na tela de preview (prosseguir / voltar)
linksRouter.post(
  '/links/:slug/event',
  asyncHandler(async (req, res) => {
    const { tipo } = req.body ?? {};
    // Denúncias vão para POST /links/:slug/report (tabela denuncias), não mais para este log.
    const allowed = ['clique_prosseguir', 'clique_voltar'];

    if (!allowed.includes(tipo)) {
      res.status(400).json({ error: 'Tipo de evento invalido' });
      return;
    }

    const linkResult = await pool.query<{ id: string }>(
      'SELECT id FROM links WHERE slug = $1',
      [req.params.slug],
    );

    if (!linkResult.rows.length) {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }

    await pool.query(
      'INSERT INTO analises (link_id, tipo) VALUES ($1, $2)',
      [linkResult.rows[0].id, tipo],
    );

    res.status(201).end();
  }),
);

// Visitante acessa o link encurtado → vai para a tela de preview no frontend
linksRouter.get(
  '/:slug',
  asyncHandler(async (req, res) => {
    const link = await findLinkBySlug(req.params.slug);

    if (!link) {
      res.redirect(302, `${env.frontendUrl}/preview/nao-encontrado`);
      return;
    }

    res.redirect(302, `${env.frontendUrl}/preview/${req.params.slug}`);
  }),
);
