import { NextFunction, Request, RequestHandler, Response } from 'express';
import { redis } from '../db/redis';
import { logger } from '../logger';

/**
 * Limitador de janela fixa por IP, apoiado no Redis (já usado pelo projeto) — sem dependência nova.
 * Falha aberta: se o Redis cair, a requisição passa (o índice único em `denuncias` ainda impede duplicatas).
 */
export function rateLimit(name: string, max: number, windowSeconds: number): RequestHandler {
  return async (req: Request, res: Response, next: NextFunction) => {
    const key = `rl:${name}:${req.ip}`;
    try {
      const count = await redis.incr(key);
      if (count === 1) await redis.expire(key, windowSeconds);
      if (count > max) {
        const ttl = await redis.ttl(key);
        res.setHeader('Retry-After', String(ttl > 0 ? ttl : windowSeconds));
        res.status(429).json({ error: 'Muitas solicitacoes. Tente novamente mais tarde.' });
        return;
      }
    } catch (err) {
      logger.warn({ err, name }, 'rateLimit: Redis indisponivel, requisicao liberada');
    }
    next();
  };
}
