import express, { ErrorRequestHandler } from 'express';
import { env } from './config/env';
import { logger } from './logger';
import { authRouter } from './routes/auth';
import { healthRouter } from './routes/health';
import { linksRouter } from './routes/links';
import { denunciasRouter } from './routes/denuncias';

export const app = express();

app.use(express.json());
app.use(healthRouter);
app.use(authRouter);
app.use(denunciasRouter);
app.use(linksRouter);

const errorHandler: ErrorRequestHandler = (err, _req, res, _next) => {
  logger.error(err);
  res.status(500).json({ error: 'Erro interno' });
};
app.use(errorHandler);

if (require.main === module) {
  app.listen(env.port, () => {
    logger.info(`Lupa backend ouvindo em http://localhost:${env.port}`);
  });
}
