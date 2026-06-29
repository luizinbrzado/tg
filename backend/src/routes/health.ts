import { Router } from 'express';
import { checkDbConnection } from '../db/pool';
import { checkRedisConnection } from '../db/redis';

export const healthRouter = Router();

healthRouter.get('/health', async (_req, res) => {
  const [dbOk, redisOk] = await Promise.all([checkDbConnection(), checkRedisConnection()]);
  const status = dbOk && redisOk ? 'ok' : 'degraded';

  res.status(dbOk && redisOk ? 200 : 503).json({
    status,
    db: dbOk ? 'connected' : 'disconnected',
    redis: redisOk ? 'connected' : 'disconnected',
  });
});
