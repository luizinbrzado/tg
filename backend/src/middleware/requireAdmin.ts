import { NextFunction, Request, Response } from 'express';
import { pool } from '../db/pool';

// Usar depois de requireAuth. O papel é lido do banco (não do JWT), para que a revogação valha na hora.
export async function requireAdmin(req: Request, res: Response, next: NextFunction): Promise<void> {
  try {
    const r = await pool.query<{ papel: string }>('SELECT papel FROM usuarios WHERE id = $1', [req.user!.userId]);
    if (r.rows[0]?.papel !== 'admin') {
      res.status(403).json({ error: 'Acesso restrito a administradores' });
      return;
    }
    next();
  } catch (err) {
    next(err);
  }
}
