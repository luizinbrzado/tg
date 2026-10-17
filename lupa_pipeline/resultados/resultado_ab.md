# Resultado A/B: Lupa com × sem léxico BR

Positivo = score ≥ 50. A = score final com o léxico; B = score final sem o léxico (variante exata). Taxa de detecção (maliciosas) ou de falso positivo (benignas), IC 95% de Wilson entre parênteses; diferença A−B pareada com IC 95%; p do McNemar exato.

## mal_br_300

| Conjunto | N | A (detecção) | B (detecção) | A−B | p (McNemar) |
|---|---|---|---|---|---|
| analisáveis | 181 | 7.7% (4.7–12.6) | 7.7% (4.7–12.6) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| todas (erro = não detectado) | 300 | 4.7% (2.8–7.7) | 4.7% (2.8–7.7) | +0.0 pp (+0.0 a +0.0) | 1.000 |

Sensibilidade (aditivo com × sem WHOIS/SSL, analisáveis): 0/181 × 0/181 positivos.

Tempo de análise (s): mediana 32.8; P95 83.3; máximo 130.1 (n=181).

## ben_br_300

| Conjunto | N | A (falso positivo) | B (falso positivo) | A−B | p (McNemar) |
|---|---|---|---|---|---|
| analisáveis | 276 | 0.0% (0.0–1.4) | 0.0% (0.0–1.4) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| todas (erro = não detectado) | 300 | 0.0% (0.0–1.3) | 0.0% (0.0–1.3) | +0.0 pp (+0.0 a +0.0) | 1.000 |

Falsos positivos por estrato:

| Estrato | N | A | B | A−B | p |
|---|---|---|---|---|---|
| (sem estrato) | 127 | 0.0% (0.0–2.9) | 0.0% (0.0–2.9) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| institucional_dificil | 71 | 0.0% (0.0–5.1) | 0.0% (0.0–5.1) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| popular | 78 | 0.0% (0.0–4.7) | 0.0% (0.0–4.7) | +0.0 pp (+0.0 a +0.0) | 1.000 |

Sensibilidade (aditivo com × sem WHOIS/SSL, analisáveis): 0/276 × 0/276 positivos.

Tempo de análise (s): mediana 32.4; P95 88.7; máximo 174.6 (n=276).

## mal_intl_300

| Conjunto | N | A (detecção) | B (detecção) | A−B | p (McNemar) |
|---|---|---|---|---|---|
| analisáveis | 218 | 21.1% (16.2–27.0) | 21.1% (16.2–27.0) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| todas (erro = não detectado) | 300 | 15.3% (11.7–19.8) | 15.3% (11.7–19.8) | +0.0 pp (+0.0 a +0.0) | 1.000 |

Sensibilidade (aditivo com × sem WHOIS/SSL, analisáveis): 4/218 × 1/218 positivos.

Tempo de análise (s): mediana 13.3; P95 84.2; máximo 239.8 (n=218).

## ben_intl_300

| Conjunto | N | A (falso positivo) | B (falso positivo) | A−B | p (McNemar) |
|---|---|---|---|---|---|
| analisáveis | 209 | 0.5% (0.1–2.7) | 0.5% (0.1–2.7) | +0.0 pp (+0.0 a +0.0) | 1.000 |
| todas (erro = não detectado) | 300 | 0.3% (0.1–1.9) | 0.3% (0.1–1.9) | +0.0 pp (+0.0 a +0.0) | 1.000 |

Sensibilidade (aditivo com × sem WHOIS/SSL, analisáveis): 0/209 × 0/209 positivos.

Tempo de análise (s): mediana 29.6; P95 83.0; máximo 194.6 (n=209).

## Resumo para a hipótese

- Ganho de detecção do léxico BR em maliciosas BR (A−B, analisáveis): ver tabela de `mal_br_300`; meta do PTG ≥ 8 pp.
- Falso positivo em benignas BR: ver `ben_br_300`; meta < 5%, aumento causado pelo léxico ≤ 2 pp.
- Ressalva: maliciosas internacionais têm mais URLs vivas (viés de vivacidade); por isso a leitura principal é sobre as analisáveis.

