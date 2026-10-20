# Avaliação: resultados parciais (grupo `mal_br_300`, 14/10/2026)

Primeiro grupo da avaliação contra a API do Lupa, rodado em 14/10/2026 conforme [avaliacao-runbook.md](avaliacao-runbook.md). **Dados brutos, sem análise estatística ainda**
(o script A/B não existe: item A4 de [o-que-falta.md](o-que-falta.md)). Os números abaixo são para o capítulo de resultados, com as ressalvas da seção 4.

## 1. O que foi feito
- `TRUNCATE cache_externo` (21 linhas removidas): todas as URLs do experimento são analisadas pelo mesmo código, sem resultados antigos.
- `build_experiment_sets` (seed 42): 4 grupos de 300 URLs. Maliciosas BR: 104 vivas na captura (35%).
- `docker compose run --rm collect --input ../lupa_pipeline/experimento/mal_br_300.csv`, tudo dentro do Docker. Os 300 URLs foram processados numa execução, sem parada do script (a regra de parada por cota não funcionou: ver §11).
- Algoritmo de pontuação **não alterado** durante a coleta. Saída: `dataset/lupa_br_dataset_mal_br_300_2026-10-14-03-33.csv/.json` (não versionada).

## 2. Resultado
| Item | Valor |
|---|---|
| URLs processadas | 300 |
| Analisadas (com score) | **181** (60%) (o "status ok" do VirusTotal no CSV era enganoso: ver §11) |
| Não analisáveis (`status=erro`) | **119** (40%) |
| Tiers dos 181 | crítico 9, alto 5, baixo 167 |
| Verdadeiros positivos (tier ≠ baixo) | 14 de 181 (**recall 7,7%**) |

Motivos dos 119 erros (a URL não pôde ser seguida, logo não há hops nem score):
| Motivo | URLs |
|---|---|
| Domínio não encontrado (DNS) | 88 |
| Falha no handshake SSL (`EPROTO`) | 16 |
| Sem resposta no prazo (timeout) | 10 |
| Conexão recusada | 2 |
| Erro sem mensagem | 3 |

## 3. Interpretação
1. **Cobertura:** o grupo é "malicioso de feed, coletado em dias anteriores"; 40% já saiu do ar na avaliação. É o efeito de decaimento esperado
   (já medido em `dataset_status`: 36% vivas na captura nas maliciosas BR independentes). **A análise principal deve ser sobre as URLs analisáveis, reportando o recall também sobre os 300**
   (erro = não avaliado, não "baixo"), e comparando com `mal_intl` (60% vivas) com a ressalva do viés de vivacidade.
2. **Recall baixo (7,7%):** as 167 URLs "baixo" respondem, mas quase nenhuma fonte externa as conhece, e o léxico sozinho vale no máximo 15 pontos (limite de alerta: 50).
   Isso é um **achado** (phishing BR recente, hospedado em sites comprometidos, fica abaixo do radar de VirusTotal/urlscan), não um defeito de implementação. Pesa diretamente na
   hipótese: o ganho do léxico BR (≥ 8 pp) só pode aparecer se o score aditivo com léxico cruzar o limiar de 50 mais vezes que sem ele.
3. **Falhas de SSL (16):** parte são sites com certificado/TLS antigo que o Node recusa; pode haver subestimação (já documentado em [limitacoes-ssl-e-p95.md](limitacoes-ssl-e-p95.md)).
   Registrar como limitação; não alterar o código durante a avaliação.

## 4. Ameaças à validade (para o TG)
- Decaimento temporal: o intervalo entre captura e avaliação reduz as vivas; grupos coletados em momentos diferentes têm vivacidade diferente.
- Rótulo de origem (feeds) com ruído: algumas URLs "maliciosas" podem ser sites legítimos (ex.: `nfe.fazenda.gov.br` aparece no conjunto, score 0).
- Execução única, sem repetição: fontes externas variam no tempo (VT/urlscan). Reportar a data.

## 5. Próximos passos
- Rodar `ben_br_300`, depois `mal_intl_300` e `ben_intl_300`, com `--resume` depois das 21h (BRT) se a cota do VirusTotal acabar.
- Escrever o script A/B (A4) e calcular recall/FP com IC 95% e McNemar, separando vivas e mortas.

## 6. Script de análise A/B (15/10/2026)
`lupa_pipeline/analyze_ab.py` (testes em `test_analyze_ab.py`, 6 testes OK) lê os CSVs de `dataset/` e grava `lupa_pipeline/resultados/resultado_ab.md`:
detecção/FP com IC 95% de Wilson, diferença A−B pareada com IC, McNemar exato, FP por estrato das benignas, sensibilidade sem WHOIS/SSL e tempo (mediana/P95).
Roda com `docker compose run --rm pipeline lupa_pipeline.analyze_ab`. Leituras sempre separadas: **analisáveis** e **todas** (erro nunca conta como acerto).

### Primeira leitura (só `mal_br_300`, ainda sem benignas)
| Conjunto | N | Com léxico BR | Sem léxico BR | A−B |
|---|---|---|---|---|
| analisáveis | 181 | 7,7% (IC 4,7–12,6) | 7,7% | **+0,0 pp** (p = 1,0) |
| todas (erro = não detectado) | 300 | 4,7% | 4,7% | +0,0 pp |

- **Ganho do léxico BR = 0 pp** neste grupo (meta do PTG: ≥ 8 pp). As 14 detecções vêm de evidência externa (pisos de Safe Browsing/PhishTank/URLhaus/urlscan), não do léxico: o léxico vale até 15 pontos e as URLs
  ficam longe de 50. É o resultado a reportar honestamente; o TG deve discutir (a hipótese não se confirma nesta amostra) em vez de ajustar pesos depois dos dados.
- **Tempo de análise:** mediana 32,8 s, **P95 83,3 s**, máximo 130 s (n = 181). A meta de P95 ≤ 8 s do PTG **não é atingida** (VirusTotal grátis domina); ver [limitacoes-ssl-e-p95.md](limitacoes-ssl-e-p95.md).
- Ainda faltam as benignas (FP) e os grupos internacionais antes de qualquer conclusão final.

## 7. Grupo `ben_br_300` (15/10/2026)
O script não parou (mas a cota do VirusTotal estourou em parte das URLs: ver §11). 276 de 300 analisadas; 24 com erro (17 DNS, 5 timeout, 1 `socket hang up`, 1 sem mensagem).
| Conjunto | N | FP com léxico | FP sem léxico | A−B |
|---|---|---|---|---|
| analisáveis | 276 | **0,0%** (IC 95% 0,0–1,4) | 0,0% | +0,0 pp |
| todas | 300 | 0,0% (0,0–1,3) | 0,0% | +0,0 pp |
| estrato `institucional_dificil` | 71 | 0,0% (0,0–5,1) | 0,0% | +0,0 pp |
| estrato `popular` | 78 | 0,0% (0,0–4,7) | 0,0% | +0,0 pp |
| sem estrato (127) | 127 | 0,0% (0,0–2,9) | 0,0% | +0,0 pp |

- **Meta de FP < 5% atingida** (zero falsos positivos). O limite superior do IC no estrato difícil (5,1%) ultrapassa 5%: com 71 itens não dá para afirmar < 5% nesse estrato, só que não houve nenhum.
- **O léxico não aumentou FP** (meta ≤ 2 pp): +0,0 pp. Mas também não ajudou a detectar (seção 6): o léxico ficou inócuo nos dois lados.
- Tempo de análise: mediana 32,4 s, **P95 88,7 s**, máximo 174,6 s (n = 276).
- Ressalva: 127 benignas ficaram "sem estrato" (as 96 de fonte `manual` e outras anteriores ao campo); reportar o FP total e por estrato nos dois que existem.

## 8. Grupo `mal_intl_300` (16/10/2026)
O script não parou (mas a cota do VirusTotal estourou em parte das URLs: ver §11). 218 de 300 analisadas (73%); 82 com erro (54 DNS, 11 timeout, 10 `socket hang up`, 3 `EPROTO`, 1 conexão recusada, 3 sem mensagem).
| Conjunto | N | Detecção com léxico | Detecção sem léxico | A−B |
|---|---|---|---|---|
| analisáveis | 218 | **21,1%** (IC 95% 16,2–27,0) | 21,1% | +0,0 pp |
| todas (erro = não detectado) | 300 | 15,3% (11,7–19,8) | 15,3% | +0,0 pp |

- Detecção das maliciosas internacionais (21,1%) é quase 3× a das BR (7,7%): as fontes externas conhecem melhor o phishing internacional. Isso reforça a motivação do PTG (fontes globais cobrem pouco o Brasil), mas a comparação
  tem o viés de vivacidade (73% analisáveis × 60% nas BR) e de seleção; reportar como indício, não como prova.
- **Ganho do léxico BR = 0,0 pp** também aqui (esperado: o léxico é BR). O efeito diferencial BR × internacional é, portanto, zero.
- Sensibilidade sem WHOIS/SSL (score aditivo ≥ 50): 4 positivos com × 1 sem, ou seja, WHOIS/SSL contribui em 3 casos nas internacionais.
- Tempo de análise: mediana 13,3 s (menor que nas BR porque o cache já tinha muitas respostas), **P95 84,2 s**, máximo 239,8 s (n = 218).

## 9. Grupo `ben_intl_300` (17/10/2026)
O script não parou (mas a cota do VirusTotal estourou em parte das URLs: ver §11). 209 de 300 analisadas (70%); 91 com erro (75 DNS, 7 timeout, 5 sem mensagem, 1 `socket hang up`, 1 recusada, 1 desconexão de rede, 1 outro).
| Conjunto | N | FP com léxico | FP sem léxico | A−B |
|---|---|---|---|---|
| analisáveis | 209 | **0,5%** (1 URL; IC 95% 0,1–2,7) | 0,5% | +0,0 pp |
| todas | 300 | 0,3% (0,1–1,9) | 0,3% | +0,0 pp |

- **Único falso positivo:** `https://github.io/` (score 50, tier alto, 4 hops): domínio-raiz de hospedagem de páginas de terceiros, que redireciona; é o tipo de caso difícil que o Lupa marca por cautela. Registrar como exemplo na discussão.
- **Limitação do grupo (confirmada):** dos 75 erros de DNS, a maioria são domínios de **infraestrutura** do topo do Tranco que não têm site na raiz
  (`spov-msedge.net`, `trafficmanager.net`, `windowsupdate.com`, `gvt1.com`, `ytimg.com`, `cdninstagram.com`, `edgekey.net`...). Ou seja, 30% do grupo não é "site que um usuário recebe num link".
  Para o TG: o `ben_intl` estima FP só sobre sites navegáveis (70%) e **não** deve ser usado como prova forte; um conjunto de benignas internacionais com sites reais (com estrato difícil) fica como melhoria (ver `o-que-falta.md`, item A1).
- Tempo de análise: mediana 29,6 s, **P95 83,0 s**, máximo 194,6 s (n = 209).

## 10. Síntese dos 4 grupos (avaliação concluída em 17/10/2026)
| Grupo | Analisadas | Detecção ou FP (analisáveis) | Ganho do léxico BR | P95 (s) |
|---|---|---|---|---|
| `mal_br` | 181/300 | detecção 7,7% | 0,0 pp | 83,3 |
| `mal_intl` | 218/300 | detecção 21,1% | 0,0 pp | 84,2 |
| `ben_br` | 276/300 | FP 0,0% | 0,0 pp | 88,7 |
| `ben_intl` | 209/300 | FP 0,5% | 0,0 pp | 83,0 |
- **Hipótese central do TG:** meta de FP < 5% em benignas BR **atingida** (0,0%); meta de ganho ≥ 8 pp com o léxico BR **não atingida** (0,0 pp); meta de P95 ≤ 8 s **não atingida** (≈ 83–89 s).
- Relatório completo gerado por `analyze_ab.py` em `lupa_pipeline/resultados/resultado_ab.md`.

## 11. Correção (17/10/2026): o VirusTotal ficou indisponível em 24% dos hops
Ao calcular a "cobertura por hop" (meta do PTG ≥ 95%) direto no banco, encontrei uma falha que os CSVs escondiam. **As afirmações anteriores "VirusTotal respondeu em 181/181" e "sem parada por cota" estavam erradas.**

| Medida (887 links analisados de 14 a 17/10; 1.446 hops) | Valor |
|---|---|
| Cadeias seguidas até o fim (nenhuma atingiu o limite de 15 hops; máximo 10) | 100% |
| Hops com as **seis** fontes respondendo | **1.068 (73,9%)** |
| Hops com VirusTotal indisponível | **347 (24,0%)**; urlscan 29, WHOIS 20, Safe Browsing 1 |
| Maliciosas BR com VT indisponível em ≥ 1 hop / em todos os hops | 80 / 69 de 181 |
| Maliciosas internacionais com VT indisponível em ≥ 1 hop / em todos | 83 / 69 de 218 |

**Causas (registros do worker, 348 falhas do VT):**
- **268: defeito de código** em `virusTotal.ts`. Quando a URL é nova para o VT, o Lupa submete e consulta `/api/v3/analyses/{id}`, mas lê `data.attributes.last_analysis_stats`, campo que só existe em `/api/v3/urls/{id}`
  (o endpoint de análises devolve `attributes.stats`). Resultado: `TypeError` → fonte "indisponível". Ou seja, **o VT nunca pontuou URLs que ele ainda não conhecia**.
- **73: cota diária excedida** (HTTP 429). As demais: URL recusada (403/400) e tempo esgotado.

**Por que não foi percebido:** o CSV do `collect` pega `status_virustotal` do resumo agregado (`aggregateScore`), cujo status começa em `ok` e só muda quando a fonte pontua; logo, "indisponível com 0 ponto" aparece como `ok`.
Pelo mesmo motivo, a regra "parar após 3 indisponibilidades seguidas do VT" nunca disparou.

**Impacto nos resultados (pior caso):** somando o teto do VT (25 pontos) a todo hop em que ele esteve indisponível, **nenhum link negativo passaria a positivo, em nenhum dos 4 grupos**
(nenhum score aditivo chegaria a 50). Portanto as conclusões (detecção, FP, ganho do léxico = 0) **não mudam**. O que muda: a cobertura por hop é 73,9% (meta não atingida) e a falha precisa constar como limitação.

**Decisão pendente (do autor com o orientador):** manter como limitação (resultado robusto no pior caso) **ou** corrigir o `virusTotal.ts` (ler `attributes.stats` e esperar a análise concluir) e repetir a avaliação (~4 dias de cota).
Não corrigi: o algoritmo está congelado desde o início da avaliação e a correção só faz sentido junto com uma nova rodada.
