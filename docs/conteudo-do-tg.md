# Conteúdo já definido para o TG

Registro de 08/10/2026 do que **já entra no TG**, na estrutura do `Modelo TG ADS 2022 v1`. Complementa
[roteiro-tg.md](roteiro-tg.md) (tudo o que falta produzir) e [auditoria-ptg-vs-implementacao.md](auditoria-ptg-vs-implementacao.md)
(o que foi prometido, entregue e alterado). Aqui só consta o que está decidido e tem evidência no repositório.

## 1. Decisões de escopo já tomadas
1. **Nenhuma funcionalidade nova será construída.** O foco é o que falta para a defesa (experimento, dataset, métricas, texto).
2. **Denúncias ficam como estão**, sem selo "denunciado/confirmado" na tela.
3. **Docker para tudo: CONCLUÍDO em 08/10/2026** ([docker.md](docker.md)); cumpre a promessa de containerização do PTG (3.1).
4. **"Configurar alertas"** (Figura 2) **não foi implementado** → declarar como não entregue e listar em trabalhos futuros.
5. **Não contornar bloqueios** de acesso (sem proxies, rotação de IP ou navegador que execute o JavaScript do phishing).
6. **Re-análise automática: desligada por padrão** (decisão de 13/10/2026; o PTG a exclui do escopo) e **não citada no TG**. O botão manual "Reanalisar" continua.
7. **Sem pedido formal ao CERT.br e à SaferNet** (decisão de 13/10/2026).
8. **Prazo:** documentação ao orientador até **26/10/2026** (ver [o-que-falta.md](o-que-falta.md)).

## 2. O que entra, capítulo a capítulo

### Introdução e Capítulo I (a partir do PTG v5, com correções)
| Item | Observação |
|---|---|
| Contextualização, problema (3 questões), hipótese, objetivos (3), organização | Já escritos no PTG; **adicionar o Capítulo III** à organização |
| Natureza da pesquisa | **Decidido (13/10): aplicada, com delineamento experimental** (finalidade × procedimento em Gil, 2002); confirmar com o orientador |
| Fundamentação (2.1 a 2.4) e trabalhos relacionados | **Corrigir 3 citações** (ver seção 4) e reordenar o Quadro 1 em ordem cronológica |
| Tabelas em vez de Quadros | O Modelo usa "Tabela" |

### Capítulo II: Metodologia
| Item | Evidência |
|---|---|
| Arquitetura (Figura 1) | `docs/` e `backend/`, `frontend/`; atualizar o diagrama (limitador por IP, revisão, pipeline Python) |
| Scoring: 6 fontes, máximo entre hops, tiers 50 e 80 | [scoring.ts](../backend/src/services/scoring.ts); **corrigir o Quadro 3 para os tetos reais 25/20/20/15/15/10 (soma 105, saturada em 100)** |
| **Piso por evidência definitiva** (extensão ao Quadro 3) | [scoring-evidencia-definitiva.md](scoring-evidencia-definitiva.md): caso real 48 → 80 |
| Modelo de ameaças BR | 30 marcas, normalização `1→i`/`0→o`, 6 TLDs do Quadro 4, palavras de urgência e prêmio. **Está em TypeScript, não em JSON** (o PTG diz JSON). Pesos: +2 por palavra, não individuais |
| Dataset: fontes, filtro, esquema do Quadro 5 | `lupa_pipeline/`; **justificativa das fontes não usadas (CERT.br, SaferNet, PhishTank, URLhaus) com números: [fontes-prometidas-no-ptg.md](fontes-prometidas-no-ptg.md)** |
| **Seleção independente do léxico** (mitigação da circularidade) | `fetch_independent.py`, `*_selection_signals.csv`: só 10% a 15% das URLs passariam no filtro léxico |
| **Benignas BR: 300 (150 iniciais + 150 em dois estratos: `institucional_dificil` 71 e `popular` 79)** | [benignas-br-adicionais.md](benignas-br-adicionais.md): método, verificações, exclusões e limites |
| **`idioma_conteudo` e snapshot do HTML** | `content.py`; método e limites em `DECISIONS.md` |
| **Submissão ao urlscan** | [urlscan-submissao.md](urlscan-submissao.md): teste real em 28,5 s |
| Critérios de avaliação (3.6) | Já definidos no PTG; **o P95 de 8 s deve ser relatado como não atingido se os dados confirmarem** |

### Capítulo III: Apresentação, documentação e análise de dados
| Seção do Modelo | Conteúdo já disponível |
|---|---|
| 3.1 Desenvolvimento | Prints reais dos 3 tiers e das telas de detalhe ([prints-do-sistema.md](prints-do-sistema.md)); comparação com o aviso do Chrome; cadeias com muitos hops ([urls-de-teste-hops.md](urls-de-teste-hops.md)) |
| 3.1 Decisões de projeto | Piso; denúncias (cumprem "Reportar" da Fig. 2; a revisão é extensão); submissão urlscan; correções de engenharia (meta-refresh 15 → 7 hops, TLS inválido, tetos exibidos) |
| 3.2 Testes | 13 suítes, 87 testes passando em 07/10 (integração com Postgres e Redis); falta o relatório de cobertura |
| 3.2 Resultados do experimento | **Ainda não existem** (ver seção 5) |
| 3.4 Trabalhos futuros | SHAP, fricção por perfil cognitivo, QR Code, extensão de navegador, **configurar alertas**, selo de denúncia confirmada, léxico em JSON, snapshot em todas as coletas |
| 3.5 Considerações finais | Responder às 3 questões do problema, sem citar autores |

### Seções de texto novas (o PTG não tem)
- **Ameaças à validade:** circularidade na seleção das URLs; benignas fáceis (domínios `.br` do Tranco); URLs mortas (3% a 38% vivas); limite do VirusTotal grátis e da cota do urlscan; veredito do urlscan vindo de scans de terceiros; destinos que respondem 403 (causa indeterminada); falso positivo de SSL (Node não completa certificados intermediários); idade do domínio vazia em `.br`; idioma é o do site hospedeiro quando ele foi comprometido.
- **Ética e LGPD:** URLs de phishing lidas só como texto; envio de URLs ao urlscan; snapshots de HTML; hash de sessão e texto livre nas denúncias; licença CC-BY do dataset.

## 3. Números verificados (podem ser citados)
| Fato | Valor | Origem |
|---|---|---|
| Fontes de threat intelligence | 6 (VirusTotal, Safe Browsing, urlscan, PhishTank/URLhaus, WHOIS/SSL, léxico BR) | código |
| Tiers | baixo < 50, alto 50 a 79, crítico ≥ 80 | [scoring.ts](../backend/src/services/scoring.ts) |
| Marcas BR mapeadas | 30 (meta do PTG: ≥ 30) | [lexicalBR.ts](../backend/src/services/lexicalBR.ts) |
| Limite de hops | 15 | [redirects.ts](../backend/src/services/redirects.ts) |
| Dataset consolidado | 1.890 URLs (1.740 maliciosas + 150 benignas) | `PROGRESS.md` |
| Anotação: campos automáticos | `idioma_conteudo` em 1.200 de 1.200; `features_lexicas` pelo modelo do Lupa; sugestões automáticas fracas (tipo `outro` em 90%, marca em 15% das maliciosas) | [anotacao.md](anotacao.md) |
| Hospedagem BR × idioma | só 51% das maliciosas BR que responderam estão em português (59 de 116) | `dataset_auto_anotado.csv` |
| Maliciosas internacionais (seleção independente) | 300 URLs, 60% vivas; 11 em português descartadas; sobreposição 0 | `intl_independent_export.csv`, 13/10/2026 |
| Benignas BR adicionais | 150 (71 difíceis em 26 domínios + 79 populares), 0 duplicadas, 0 sobreposição; total de benignas BR = **300** | `benign_br_extra_export.csv` |
| Estrato popular: candidatos fora do ar ou que redirecionaram | 108 de 320 (34%) | `fetch_benign_br.py` |
| Coleta independente (por país de hospedagem) | 704 URLs em 2 rodadas (500 + 204) | `indep_br_export*.csv` |
| URLs vivas na captura | 38% (1ª rodada), 29% (2ª), 3% (PhishDB) | capturas |
| Idioma lido em páginas "vivas" | 21 de 60 renderizaram HTML | teste de 07/10 |
| Submissão ao urlscan | 28,5 s (URL inofensiva) | teste real |
| Cota de submissão (`unlisted`) | 100 por hora e 1.000 por dia | `/user/quotas`, 08/10/2026 |
| URLhaus: URLs com host `.br` | 42 de 72.475 (0,06%), todas malware, 0 phishing | export completo, 08/10/2026 |
| URLhaus no runtime | estava inoperante (API exigiu chave); corrigido com o feed público | `urlhausFeed.ts` |
| PhishTank: feed em massa | HTTP 429 (bloqueado); só `checkurl` por URL | teste de 08/10/2026 |
| Piso: exemplo real | `eovlogin.php`: 48 → 80 (Safe Browsing 20 + urlscan 20) | prints em `docs/img/` |
| Meta-refresh | cadeia real de 15 → 7 hops | teste real |
| Testes | 14 suítes, **102** testes no backend (rodando **dentro** do container) + 13 no pipeline | `jest` e `unittest`, 13/10 |
| Variantes de score para o A/B | `score_aditivo`, `_sem_br`, `_sem_whois`, `score_final_sem_br`, calculadas a partir das mesmas respostas das fontes (sem subtração posterior) | `processor.ts`, 13/10 |
| Tempo de análise | URL nova ≈ 32 s, dominado pelo VirusTotal (30,4 s); `uol.com.br` 8,6 s (urlscan 7,4 s) | medidas de 13/10; o P95 sai da avaliação |
| Containerização | 6 serviços de longa duração + 2 ferramentas, com reinício automático | `docker-compose.yml`, [docker.md](docker.md) |

## 4. O que NÃO afirmar (ainda)
- ~~Resultado do experimento~~: já existe (14 a 17/10/2026); usar apenas os números de [avaliacao-resultados-parciais.md](avaliacao-resultados-parciais.md) e do [rascunho do Capítulo III](capitulo-iii-rascunho.md).
- **"Acurácia ≥ 90%", "P95 ≤ 8 s", "cobertura por hop ≥ 95%"**: nada foi medido.
- **"Kappa ≥ 0,75"**: a anotação dupla não começou.
- **"Dataset publicado no Zenodo"**: nada publicado.
- **"Pesos ajustados experimentalmente"**: os valores são fixos, nunca calibrados.
- **"O modelo está em arquivo JSON"**: está em TypeScript.
- **"Coletamos do CERT.br e da SaferNet"** (ou do PhishTank/URLhaus): não coletamos. E **não houve pedido formal** de dados a essas instituições.
- **"O URLhaus contribuiu nas análises anteriores a 08/10/2026"**: estava inoperante.
- **"Sandbox próprio"**: o PTG o exclui; a análise comportamental é do urlscan.
- **Citações:** reescrever antes de citar → Petelka et al. (o arXiv:2502.20234 é de **Lain et al.**), Choo et al. (título correto: "A Large Scale Study and Classification of VirusTotal Reports on Phishing and Malware URLs") e Costa Junior et al. (artigo sobre dark web, não sustenta a frase sobre phishing). Conferir também Saka et al., Cofense, FBSP, Silverguard e Starti.

## 5. O que ainda precisa existir para esse conteúdo ficar completo
1. Resultados do experimento A/B (4 grupos, `score_aditivo`).  ⬜
2. ~~Benignas BR: 150 → 300~~ ✅ feito em 08/10/2026 (ver [benignas-br-adicionais.md](benignas-br-adicionais.md)); falta **revisar uma amostra de 10% a 20%** manualmente.  🟡
3. Anotação manual com segundo anotador e kappa.  ⬜
4. Métricas do PTG (acurácia, FP, FN, P95, cobertura por hop).  ⬜
5. Publicação do dataset (Zenodo, DOI, schema, README).  ⬜
6. Avaliação de usabilidade (formulário recomendado pelo Modelo).  ⬜
7. Recapturar os prints depois das correções de cor e de texto do WHOIS.  ⬜
8. Texto: Quadro 3 corrigido, limiares coerentes entre texto e figuras, Figuras 1 e 2 atualizadas.  ⬜
