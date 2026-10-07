import { Router } from 'express';
import { env } from '../config/env';
import { asyncHandler } from '../middleware/asyncHandler';
import { rateLimit } from '../middleware/rateLimit';
import { requireAuth } from '../middleware/requireAuth';
import { requireAdmin } from '../middleware/requireAdmin';
import {
  criarDenuncia,
  isMotivo,
  isVetor,
  listarParaRevisao,
  revisarLink,
  sanitizeDescricao,
  sessionHash,
  DESCRICAO_MAX,
} from '../services/denuncias';

export const denunciasRouter = Router();

// Denúncia anônima de qualquer link, em qualquer tier de risco.
denunciasRouter.post(
  '/links/:slug/report',
  rateLimit('report', env.denunciaMaxPorHora, 3600),
  asyncHandler(async (req, res) => {
    const { motivo, vetor, descricao } = req.body ?? {};

    if (!isMotivo(motivo)) {
      res.status(400).json({ error: 'Motivo invalido' });
      return;
    }
    if (vetor !== undefined && vetor !== null && !isVetor(vetor)) {
      res.status(400).json({ error: 'Vetor invalido' });
      return;
    }
    const desc = sanitizeDescricao(descricao);
    if (!desc.ok) {
      res.status(400).json({ error: `Descricao invalida (maximo ${DESCRICAO_MAX} caracteres)` });
      return;
    }

    const sessao = sessionHash(req.ip ?? '', String(req.headers['user-agent'] ?? ''));
    const resultado = await criarDenuncia(req.params.slug, {
      sessao,
      motivo,
      vetor: vetor ?? null,
      descricao: desc.value,
    });

    if (resultado === 'nao_encontrado') {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }
    // 200 em vez de erro: para o usuário o resultado é o mesmo ("já recebemos").
    res.status(resultado === 'criada' ? 201 : 200).json({ status: resultado === 'criada' ? 'registrada' : 'duplicada' });
  }),
);

// ── Revisão (somente admin) ──────────────────────────────────────────────────

denunciasRouter.get(
  '/admin/denuncias',
  requireAuth,
  requireAdmin,
  asyncHandler(async (_req, res) => {
    res.json({ limiar: env.denunciaLimiarRevisao, links: await listarParaRevisao() });
  }),
);

denunciasRouter.patch(
  '/admin/denuncias/:slug',
  requireAuth,
  requireAdmin,
  asyncHandler(async (req, res) => {
    const { status } = req.body ?? {};
    if (status !== 'confirmada' && status !== 'descartada') {
      res.status(400).json({ error: 'Status invalido (confirmada | descartada)' });
      return;
    }
    const n = await revisarLink(req.params.slug, status, req.user!.userId);
    if (n === 0) {
      res.status(404).json({ error: 'Nenhuma denuncia pendente para este link' });
      return;
    }
    res.json({ revisadas: n, status });
  }),
);
