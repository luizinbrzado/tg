/**
 * Algoritmo de scoring agregado (Marco 7).
 *
 * Regras:
 *  - score_final = max(score_parcial de cada hop)     → "a cadeia é tão segura
 *    quanto o elo mais fraco"
 *  - score_parcial = soma dos scores de todas as fontes, saturado em 100
 *  - Tier: baixo <50 | alto 50–79 | crítico ≥80
 *
 * Pesos conforme Quadro 3 do PTG:
 *  VT=30, GSB=20, urlscan=15, phishtank/urlhaus=10, whois/ssl=10, lexical=15 → total=100
 */

export type Tier = 'baixo' | 'alto' | 'critico';

export const TIER_THRESHOLDS = {
  alto: 50,
  critico: 80,
} as const;

export const SOURCE_MAX: Record<string, number> = {
  virustotal:        30,
  safe_browsing:     20,
  urlscan:           15,
  phishtank_urlhaus: 10,
  whois_ssl:         10,
  lexical_br:        15,
};

export function getTier(score: number): Tier {
  if (score >= TIER_THRESHOLDS.critico) return 'critico';
  if (score >= TIER_THRESHOLDS.alto)    return 'alto';
  return 'baixo';
}

export interface SourceSummary {
  score: number;
  max: number;
  status: string;
}

export interface AggregatedScore {
  scoreFinal: number;
  tier: Tier;
  hopCritico: number;
  totalHops: number;
  fontes: Record<string, SourceSummary>;
}

/**
 * Agrega os scores de todos os hops e retorna o resumo consolidado.
 * Para cada fonte, pega o pior resultado ao longo da cadeia (max score).
 */
export function aggregateScore(
  hops: { scoreParcial: number; analise?: unknown }[],
): AggregatedScore {
  const scoreFinal = hops.length > 0
    ? Math.max(...hops.map((h) => h.scoreParcial))
    : 0;

  const hopCriticoIdx = hops.findIndex((h) => h.scoreParcial === scoreFinal);

  const fontes: Record<string, SourceSummary> = {};

  for (const sourceKey of Object.keys(SOURCE_MAX)) {
    let worstScore = 0;
    let worstStatus = 'ok';

    for (const hop of hops) {
      const analise = hop.analise as { sources?: Record<string, { score?: number; status?: string }> } | undefined;
      const src = analise?.sources?.[sourceKey];
      if (!src) continue;
      if ((src.score ?? 0) > worstScore) {
        worstScore = src.score ?? 0;
        worstStatus = src.status ?? 'ok';
      }
    }

    fontes[sourceKey] = {
      score: worstScore,
      max: SOURCE_MAX[sourceKey],
      status: worstStatus,
    };
  }

  return {
    scoreFinal,
    tier: getTier(scoreFinal),
    hopCritico: hopCriticoIdx >= 0 ? hopCriticoIdx : 0,
    totalHops: hops.length,
    fontes,
  };
}
