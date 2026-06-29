import { pool } from '../db/pool';
import { HopResult } from './redirects';

export async function persistHops(linkId: string, hops: HopResult[]): Promise<void> {
  if (hops.length === 0) return;

  const values = hops
    .map(
      (h, i) =>
        `($1, $${i * 4 + 2}, $${i * 4 + 3}, $${i * 4 + 4}, $${i * 4 + 5})`,
    )
    .join(', ');

  const params: (string | number)[] = [linkId];
  for (const h of hops) {
    params.push(h.sequencia, h.url, h.dominio, h.statusHttp);
  }

  await pool.query(
    `INSERT INTO hops (link_id, sequencia, url, dominio, status_http)
     VALUES ${values}`,
    params,
  );
}
