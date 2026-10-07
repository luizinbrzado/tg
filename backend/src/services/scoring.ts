/**
 * Algoritmo de scoring agregado (Marco 7).
 *
 * Regras:
 *  - score_final = max(score_parcial de cada hop)     → "a cadeia é tão segura
 *    quanto o elo mais fraco"
 *  - score_parcial = soma dos scores de todas as fontes, saturado em 100
 *  - Tier: baixo <50 | alto 50–79 | crítico ≥80
 *
 * Tetos por fonte = os limites REAIS aplicados em cada services/*.ts (a barra score/max da
 * interface lê estes valores). Soma = 105; score_parcial é saturado em 100.
 * O Quadro 3 do PTG declara VT=30, urlscan=15, listas=10 (soma 100) — divergência registrada em DECISIONS.md.
 */

export type Tier = 'baixo' | 'alto' | 'critico';

export const TIER_THRESHOLDS = {
  alto: 50,
  critico: 80,
} as const;

export const SOURCE_MAX: Record<string, number> = {
  virustotal:        25,
  safe_browsing:     20,
  urlscan:           20,
  phishtank_urlhaus: 15,
  whois_ssl:         10,
  lexical_br:        15,
};

/**
 * Evidência definitiva: certas fontes são listas curadas/vereditos, não indícios.
 * Um alerta delas não pode ser diluído pela soma ponderada (o Safe Browsing vale
 * no máximo 20 pts e, sozinho, jamais chegaria a "alto").
 *   - Safe Browsing com ameaça                   → piso 80 (crítico)
 *   - PhishTank verificado / URLhaus online      → piso 80 (crítico)
 *   - urlscan com veredito "malicious"           → piso 50 (alto)
 * O score aditivo puro continua registrado (scoreAditivo) para o experimento A/B.
 */
export const EVIDENCE_FLOORS = { safe_browsing: 80, phishtank_urlhaus: 80, urlscan: 50 } as const;

export interface EvidenceSources {
  safe_browsing?: { score?: number };
  phishtank_urlhaus?: { score?: number };
  urlscan?: { malicious?: boolean };
}

export function applyEvidenceFloor(
  additive: number,
  sources: EvidenceSources,
): { score: number; escalonamento: string[] } {
  const reasons: string[] = [];
  let floor = 0;
  if ((sources.safe_browsing?.score ?? 0) > 0) {
    floor = Math.max(floor, EVIDENCE_FLOORS.safe_browsing);
    reasons.push('safe_browsing');
  }
  if ((sources.phishtank_urlhaus?.score ?? 0) >= 12) {
    floor = Math.max(floor, EVIDENCE_FLOORS.phishtank_urlhaus);
    reasons.push('phishtank_urlhaus');
  }
  if (sources.urlscan?.malicious) {
    floor = Math.max(floor, EVIDENCE_FLOORS.urlscan);
    reasons.push('urlscan');
  }
  return { score: Math.max(additive, floor), escalonamento: reasons };
}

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
