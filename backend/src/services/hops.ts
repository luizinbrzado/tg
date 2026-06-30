import { pool } from '../db/pool';
import { HopResult } from './redirects';

export async function persistHops(linkId: string, hops: HopResult[]): Promise<void> {
  if (hops.length === 0) return;

  const values = hops
    .map(
      (_, i) =>
        `($1, $${i * 6 + 2}, $${i * 6 + 3}, $${i * 6 + 4}, $${i * 6 + 5}, $${i * 6 + 6}, $${i * 6 + 7})`,
    )
    .join(', ');

  const params: (string | number)[] = [linkId];
  for (const h of hops) {
    params.push(
      h.sequencia,
      h.url,
      h.dominio,
      h.statusHttp,
      h.scoreParcial,
      JSON.stringify(h.analise ?? {}),
    );
  }

  await pool.query(
    `INSERT INTO hops (link_id, sequencia, url, dominio, status_http, score_parcial, analise)
     VALUES ${values}`,
    params,
  );
}
