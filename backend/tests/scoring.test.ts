import { getTier, aggregateScore, applyEvidenceFloor, SOURCE_MAX } from '../src/services/scoring';
import { VT_SCORE_MAX } from '../src/services/virusTotal';
import { GSB_SCORE_MAX } from '../src/services/safeBrowsing';
import { URLSCAN_SCORE_MAX } from '../src/services/urlscan';
import { PHISH_URLHAUS_SCORE_MAX } from '../src/services/phishTankUrlhaus';
import { WHOIS_SCORE_MAX } from '../src/services/whois';
import { LEXICAL_SCORE_MAX } from '../src/services/lexicalBR';

describe('SOURCE_MAX', () => {
  it('bate com o teto real aplicado em cada fonte (barra score/max da UI não mente)', () => {
    expect(SOURCE_MAX).toEqual({
      virustotal: VT_SCORE_MAX,
      safe_browsing: GSB_SCORE_MAX,
      urlscan: URLSCAN_SCORE_MAX,
      phishtank_urlhaus: PHISH_URLHAUS_SCORE_MAX,
      whois_ssl: WHOIS_SCORE_MAX,
      lexical_br: LEXICAL_SCORE_MAX,
    });
  });
});

describe('getTier', () => {
  it('classifica score 0-49 como baixo', () => {
    expect(getTier(0)).toBe('baixo');
    expect(getTier(49)).toBe('baixo');
  });

  it('classifica score 50-79 como alto', () => {
    expect(getTier(50)).toBe('alto');
    expect(getTier(79)).toBe('alto');
  });

  it('classifica score 80-100 como critico', () => {
    expect(getTier(80)).toBe('critico');
    expect(getTier(100)).toBe('critico');
  });
});

describe('aggregateScore', () => {
  it('score_final = max dos scores parciais dos hops', () => {
    const hops = [
      { scoreParcial: 10, analise: { sources: { virustotal: { score: 10, status: 'ok' } } } },
      { scoreParcial: 35, analise: { sources: { virustotal: { score: 35, status: 'ok' } } } },
      { scoreParcial: 5,  analise: { sources: { virustotal: { score: 5,  status: 'ok' } } } },
    ];

    const agg = aggregateScore(hops);
    expect(agg.scoreFinal).toBe(35);
    expect(agg.hopCritico).toBe(1); // indice do hop com score maximo
    expect(agg.tier).toBe('baixo');
    expect(agg.totalHops).toBe(3);
  });

  it('fontes.virustotal reflete o pior hop da cadeia', () => {
    const hops = [
      { scoreParcial: 3, analise: { sources: { virustotal: { score: 3, status: 'ok' } } } },
      { scoreParcial: 15, analise: { sources: { virustotal: { score: 15, status: 'ok' } } } },
    ];

    const agg = aggregateScore(hops);
    expect(agg.fontes.virustotal.score).toBe(15);
  });

  it('retorna tier critico quando score >= 85', () => {
    const hops = [{ scoreParcial: 90, analise: { sources: {} } }];
    expect(aggregateScore(hops).tier).toBe('critico');
  });

  it('retorna score 0 para cadeia vazia', () => {
    const agg = aggregateScore([]);
    expect(agg.scoreFinal).toBe(0);
    expect(agg.tier).toBe('baixo');
    expect(agg.totalHops).toBe(0);
  });
});

describe('applyEvidenceFloor', () => {
  it('Safe Browsing com ameaça eleva para crítico mesmo com soma baixa', () => {
    const r = applyEvidenceFloor(48, { safe_browsing: { score: 20 }, urlscan: { malicious: true } });
    expect(r.score).toBe(80);
    expect(getTier(r.score)).toBe('critico');
    expect(r.escalonamento).toEqual(['safe_browsing', 'urlscan']);
  });

  it('urlscan malicious sozinho eleva para alto', () => {
    const r = applyEvidenceFloor(30, { urlscan: { malicious: true } });
    expect(r.score).toBe(50);
  });

  it('PhishTank verificado / URLhaus online elevam para crítico; URLhaus offline não', () => {
    expect(applyEvidenceFloor(10, { phishtank_urlhaus: { score: 15 } }).score).toBe(80);
    expect(applyEvidenceFloor(10, { phishtank_urlhaus: { score: 12 } }).score).toBe(80);
    expect(applyEvidenceFloor(10, { phishtank_urlhaus: { score: 5 } }).score).toBe(10);
  });

  it('sem evidência definitiva mantém o score aditivo', () => {
    const r = applyEvidenceFloor(35, { safe_browsing: { score: 0 }, urlscan: { malicious: false } });
    expect(r).toEqual({ score: 35, escalonamento: [] });
  });

  it('nunca reduz um score aditivo já acima do piso', () => {
    expect(applyEvidenceFloor(95, { safe_browsing: { score: 20 } }).score).toBe(95);
  });
});
