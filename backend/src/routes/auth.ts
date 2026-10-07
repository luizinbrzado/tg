import { Router } from 'express';
import bcrypt from 'bcryptjs';
import jwt, { Secret, SignOptions } from 'jsonwebtoken';
import { pool } from '../db/pool';
import { env } from '../config/env';
import { asyncHandler } from '../middleware/asyncHandler';

export const authRouter = Router();

const BCRYPT_ROUNDS = 10;

authRouter.post(
  '/auth/register',
  asyncHandler(async (req, res) => {
    const { email, senha, nome } = req.body ?? {};

    if (typeof email !== 'string' || !email.includes('@')) {
      res.status(400).json({ error: 'Email invalido' });
      return;
    }
    if (typeof senha !== 'string' || senha.length < 8) {
      res.status(400).json({ error: 'Senha deve ter no minimo 8 caracteres' });
      return;
    }

    const exists = await pool.query('SELECT id FROM usuarios WHERE email = $1', [email]);
    if (exists.rows.length > 0) {
      res.status(409).json({ error: 'Email ja cadastrado' });
      return;
    }

    const passwordHash = await bcrypt.hash(senha, BCRYPT_ROUNDS);

    const result = await pool.query<{ id: string; email: string }>(
      `INSERT INTO usuarios (email, nome, password_hash, papel)
       VALUES ($1, $2, $3, 'usuario')
       RETURNING id, email`,
      [email.toLowerCase(), nome ?? null, passwordHash],
    );

    const user = result.rows[0];
    const jwtOpts: SignOptions = { expiresIn: env.jwtExpiresIn as SignOptions['expiresIn'] };
    const token = jwt.sign({ userId: user.id, email: user.email }, env.jwtSecret as Secret, jwtOpts);

    res.status(201).json({ token, email: user.email });
  }),
);

authRouter.post(
  '/auth/login',
  asyncHandler(async (req, res) => {
    const { email, senha } = req.body ?? {};

    if (typeof email !== 'string' || typeof senha !== 'string') {
      res.status(400).json({ error: 'Email e senha sao obrigatorios' });
      return;
    }

    const result = await pool.query<{ id: string; email: string; password_hash: string; papel: string }>(
      'SELECT id, email, password_hash, papel FROM usuarios WHERE email = $1',
      [email.toLowerCase()],
    );

    const user = result.rows[0];
    const valid = user && (await bcrypt.compare(senha, user.password_hash));

    if (!valid) {
      res.status(401).json({ error: 'Credenciais invalidas' });
      return;
    }

    const jwtOpts: SignOptions = { expiresIn: env.jwtExpiresIn as SignOptions['expiresIn'] };
    const token = jwt.sign({ userId: user.id, email: user.email }, env.jwtSecret as Secret, jwtOpts);

    res.json({ token, email: user.email, papel: user.papel });
  }),
);
