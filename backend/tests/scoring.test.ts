import { getTier, aggregateScore } from '../src/services/scoring';

describe('getTier', () => {
  it('classifica score 0-39 como baixo', () => {
    expect(getTier(0)).toBe('baixo');
    expect(getTier(39)).toBe('baixo');
  });

  it('classifica score 40-84 como alto', () => {
    expect(getTier(40)).toBe('alto');
    expect(getTier(84)).toBe('alto');
  });

  it('classifica score 85-100 como critico', () => {
    expect(getTier(85)).toBe('critico');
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
