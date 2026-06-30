import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import { env } from '../config/env';

export interface AuthPayload {
  userId: string;
  email: string;
}

// Estende Request do Express para expor o payload do JWT
declare module 'express-serve-static-core' {
  interface Request {
    user?: AuthPayload;
  }
}

// Lê o token JWT se presente, mas não rejeita se ausente.
// Popula req.user quando autenticado — usado em rotas que aceitam anônimos.
export function optionalAuth(req: Request, _res: Response, next: NextFunction): void {
  const header = req.headers.authorization;
  if (header?.startsWith('Bearer ')) {
    try {
      const token = header.slice(7);
      const payload = jwt.verify(token, env.jwtSecret) as AuthPayload;
      req.user = payload;
    } catch {
      // token inválido é ignorado silenciosamente — trata como anônimo
    }
  }
  next();
}

export function requireAuth(req: Request, res: Response, next: NextFunction): void {
  const header = req.headers.authorization;
  if (!header?.startsWith('Bearer ')) {
    res.status(401).json({ error: 'Token de autenticacao ausente' });
    return;
  }

  try {
    const token = header.slice(7);
    const payload = jwt.verify(token, env.jwtSecret) as AuthPayload;
    req.user = payload;
    next();
  } catch {
    res.status(401).json({ error: 'Token invalido ou expirado' });
  }
}
