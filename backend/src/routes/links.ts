import { Router } from 'express';
import { env } from '../config/env';
import { asyncHandler } from '../middleware/asyncHandler';
import { createLink, findLinkBySlug } from '../services/links';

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
  asyncHandler(async (req, res) => {
    const { url } = req.body ?? {};

    if (typeof url !== 'string' || !isValidHttpUrl(url)) {
      res.status(400).json({ error: 'Campo "url" deve ser uma URL http(s) valida' });
      return;
    }

    const link = await createLink(url);

    res.status(201).json({
      slug: link.slug,
      shortUrl: `${env.baseUrl}/${link.slug}`,
      urlOriginal: link.url_original,
      status: link.status,
    });
  }),
);

linksRouter.get(
  '/:slug',
  asyncHandler(async (req, res) => {
    const link = await findLinkBySlug(req.params.slug);

    if (!link) {
      res.status(404).json({ error: 'Link nao encontrado' });
      return;
    }

    res.redirect(302, link.url_original);
  }),
);
