import express, { ErrorRequestHandler } from 'express';
import { env } from './config/env';
import { healthRouter } from './routes/health';
import { linksRouter } from './routes/links';

export const app = express();

app.use(express.json());
app.use(healthRouter);
app.use(linksRouter);

const errorHandler: ErrorRequestHandler = (err, _req, res, _next) => {
  console.error(err);
  res.status(500).json({ error: 'Erro interno' });
};
app.use(errorHandler);

if (require.main === module) {
  app.listen(env.port, () => {
    console.log(`Lupa backend ouvindo em http://localhost:${env.port}`);
  });
}
