import { pool } from '../db/pool';
import { HopResult } from './redirects';

export async function persistHops(linkId: string, hops: HopResult[]): Promise<void> {
  if (hops.length === 0) return;

  const values = hops
    .map(
      (_, i) =>
        `($1, $${i * 5 + 2}, $${i * 5 + 3}, $${i * 5 + 4}, $${i * 5 + 5}, $${i * 5 + 6})`,
    )
    .join(', ');

  const params: (string | number | null)[] = [linkId];
  for (const h of hops) {
    params.push(
      h.sequencia,
      h.url,
      h.dominio,
      h.statusHttp,
      JSON.stringify(h.analise ?? {}),
    );
  }

  await pool.query(
    `INSERT INTO hops (link_id, sequencia, url, dominio, status_http, analise)
     VALUES ${values}`,
    params,
  );

  // atualiza score_parcial de cada hop em batch
  for (const h of hops) {
    if (h.scoreParcial > 0) {
      await pool.query(
        'UPDATE hops SET score_parcial = $1 WHERE link_id = $2 AND sequencia = $3',
        [h.scoreParcial, linkId, h.sequencia],
      );
    }
  }
}
