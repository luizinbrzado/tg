import { Queue } from 'bullmq';
import { env } from '../config/env';

export interface AnalysisJobData {
  linkId: string;
}

const redisUrl = new URL(env.redisUrl);

const connection = {
  host: redisUrl.hostname,
  port: Number(redisUrl.port) || 6379,
};

export const analysisQueue = new Queue<AnalysisJobData>('analysis', {
  connection,
  defaultJobOptions: {
    attempts: 3,
    backoff: { type: 'exponential', delay: 1000 },
    removeOnComplete: { count: 100 },
    removeOnFail: { count: 50 },
  },
});

export async function enqueueAnalysis(linkId: string): Promise<void> {
  await analysisQueue.add('analyse-link', { linkId });
}
