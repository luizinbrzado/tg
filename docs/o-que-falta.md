# O que ainda falta (lista única e atual)

Atualizado em 13/10/2026. Substitui as listas de prioridades antigas da auditoria (que ainda citavam Docker e urlscan como pendentes).
Estado do dataset: `docker compose run --rm pipeline lupa_pipeline.dataset_status`.

## 1. Já feito (não precisa refazer)
Plataforma completa; piso por evidência definitiva; urlscan com submissão; URLhaus pelo feed público; meta-refresh e TLS inválido corrigidos;
`idioma_conteudo` e snapshot; denúncias; **Docker (tudo em containers)**; benignas BR (300); maliciosas BR (amostra e seleção independente);
maliciosas internacionais recentes (13/10); documentação do TG. Ver `docs/conteudo-do-tg.md`.

## 2. Falta, em ordem de prioridade

### A. Dados do experimento (bloqueia o resultado central do TG)
| # | Pendência | Quem | Estado |
|---|---|---|---|
| A1 | **Benignas internacionais** (o grupo `ben_intl_300` ainda não existe; nome de arquivo esperado: `intl_benign_independent_export.csv`): as 300 atuais são só o topo do Tranco (google.com, youtube.com...); sem captura e sem estrato "difícil" (páginas legítimas de login e verificação de marcas internacionais). Mesmo problema que já corrigimos nas benignas BR | Claude (próximo fetch) | ⬜ **próximo fetch recomendado** |
| A2 | ~~Maliciosas internacionais~~ ✅ **feito em 13/10/2026**: 300 recentes, 60% vivas, sem português ([maliciosas-internacionais.md](maliciosas-internacionais.md)). O conjunto antigo não deve ser usado | Claude | ✅ |
| A3 | **Rodar a avaliação** (em andamento: `mal_br_300` e `ben_br_300` feitos (14-15/10), 181 e 276 analisadas, ver [avaliacao-resultados-parciais.md](avaliacao-resultados-parciais.md); os 4 grupos concluídos até 17/10 (ver §10)) dos 4 grupos contra a API (`collect`), respeitando as cotas: VirusTotal 500 req/dia (~5 dias) e urlscan 100 submissões/hora | Claude + tempo | ⬜ |
| A4 | ✅ escrito em 15/10 (`analyze_ab.py`, ver avaliacao-resultados-parciais.md §6). **Script de análise A/B** (`score_aditivo` com e sem léxico BR, ganho em pp, FP por estrato, IC 95%, McNemar, estratificação por sinal de seleção, ablação placebo) | Claude | ⬜ |
| A5 | **Revisar à mão uma amostra** (10% a 20%) das benignas novas e das maliciosas independentes (a seleção é automática) | **Você** | ⬜ |

### B. Anotação e publicação do dataset (exigidos pelo PTG)
| # | Pendência | Quem | Estado |
|---|---|---|---|
| B1 | **Anotação manual** de 120 URLs (planilha A para você, B para a segunda pessoa): material **pronto** em `DesktopAnotacao_Lupa` e `lupa_pipeline/anotacao/`; protocolo em [anotacao.md](anotacao.md). Campos automáticos das 1.200 URLs já preenchidos | **Você** | 🟡 material pronto, falta anotar |
| B2 | **Segundo anotador** e **kappa de Cohen** (meta ≥ 0,75, 10% do dataset): o script `kappa.py` já existe (rodar depois que as duas planilhas voltarem) | **Você** (precisa de outra pessoa) | ⬜ |
| B3 | **Schema JSON, README do dataset, script de validação, licença CC-BY** | Claude | ⬜ |
| B4 | **Publicar no Zenodo** (DOI) | **Você** (conta no Zenodo) | ⬜ |

### C. Medidas que o PTG promete (3.6)
| # | Pendência | Estado |
|---|---|---|
| C1 | Medir **tempo por URL (P95)**, **cobertura por hop** e latência por fonte (instrumentar o worker) | ⬜ |
| C2 | Acurácia, falsos positivos e falsos negativos por grupo (sai do A4) | ⬜ |
| C3 | **Avaliação de usabilidade** com usuários (formulário + SUS, 10 a 20 pessoas), recomendada pelo Modelo TG ADS | **Você** | ⬜ |

### D. Texto do TG (depende de A a C)
| # | Pendência | Estado |
|---|---|---|
| D1 | **Capítulo III** (desenvolvimento, resultados, trabalhos futuros, considerações finais) | ⬜ |
| D2 | Corrigir o **Quadro 3**, os **limiares das Figuras 5 e 6** (85 e 40 contra 80 e 50) e atualizar as **Figuras 1 e 2** | ⬜ |
| D3 | Corrigir as **3 citações erradas** (Petelka/Lain, Choo, Costa Junior) e conferir as demais (ver auditoria, seção 7) | **Você** | ⬜ |
| D4 | **Recapturar os prints** (cor do hop e texto do WHOIS mudaram) e fazer os que faltam (cadeia com vários hops, painel de denúncia, tela de revisão, contagem regressiva do risco alto) | **Você** + Claude | ⬜ |
| D5 | Reescrever o **Resumo** com os resultados; seção de **LGPD e ética**; **ameaças à validade** | ⬜ |

## 3. Decisões tomadas e pendentes
| Tema | Decisão (13/10/2026) |
|---|---|
| **Prazo** | Entregar a **documentação ao orientador até 26/10/2026**; ele avalia e avisa se houver ajuste antes da banca |
| **Natureza da pesquisa** | **Decidido (13/10/2026): natureza aplicada, com delineamento experimental** (Gil classifica por finalidade e por procedimento; não são excludentes). O experimento A/B justifica "experimental"; o produto justifica "aplicada". Confirmar com o orientador na entrega |
| **Re-análise automática** | **Desligada por padrão** (`REANALYSIS_ENABLED`); o PTG a exclui do escopo. **Não citar no TG.** O botão manual "Reanalisar" continua |
| **CERT.br e SaferNet** | **Sem pedido formal de dados.** No TG: "não foram solicitados"; as fontes alternativas estão justificadas em `fontes-prometidas-no-ptg.md` |
| **PhishTank `checkurl`** | Entra **sem script extra**: o Lupa já consulta o `checkurl` de cada URL durante a avaliação (campo `score_phishtank_urlhaus`: 15 = verificado). Ver seção 4 |
| **Teste de SSL** | **Feito (opções 1 e 2):** motivos separados (cadeia incompleta não pontua) e análise de sensibilidade garantida (`score_aditivo_sem_whois`); detalhes em `limitacoes-ssl-e-p95.md` |
| **P95 de 8 s** | Medir (já instrumentado) e **redefinir a meta** com justificativa; análise progressiva como trabalho futuro. Validar com o orientador |

### O que o `checkurl` do PhishTank muda (e o que não muda)
- **Muda a confiança no rótulo "malicioso".** As maliciosas independentes foram escolhidas por **país de hospedagem** e por tag colaborativa (urlscan/PhishStats), que têm ruído.
  O PhishTank é verificação comunitária **independente do critério de seleção**: uma URL "verificada" lá tem rótulo muito mais forte. Permite relatar "X% das maliciosas foram
  verificadas por uma fonte independente" e escolher um subconjunto de **alta confiança** para a anotação manual (menos trabalho no kappa).
- **Não muda o resultado do A/B** (ganho do léxico BR) nem o score do Lupa além do que ele já faz em tempo de execução.
- **Custo:** nenhum a mais, porque a consulta já acontece na avaliação. Limite do serviço: 1 por 20 s (≈ 6,7 h para 1.200 URLs, e isso soma ao tempo da avaliação).
- **Cobertura esperada baixa:** o PhishTank só lista o que a comunidade verificou; não vale prometer percentual. Medir e relatar.

## 3b. Cronograma até 26/10 (13 dias)
Caminho crítico: **a cota do VirusTotal (500 consultas por dia, ~250 URLs por dia)**. Os 1.200 URLs levam ~5 dias de coleta; começar logo.
| Quando | Claude | Você |
|---|---|---|
| **13/10** (hoje) ✅ | Instrumentação do P95; re-análise desligada; SSL por motivo; variantes exatas de score; conjuntos do experimento; roteiro (`avaliacao-runbook.md`) | Natureza decidida |
| **14/10** | **Iniciar a avaliação** pelo `avaliacao-runbook.md` (grupos BR primeiro: 600 URLs); fetch das benignas internacionais (precisa estar pronto para o grupo 4) | Começar a anotação de uma amostra (~120 URLs) e achar o **segundo anotador** |
| **15 a 19/10** | Avaliação dos grupos internacionais (600 URLs) em paralelo; script de análise A/B; schema/README do dataset | Enviar o **formulário de usabilidade** (meta: 10 respostas até 21/10); corrigir as 3 citações; recapturar os prints |
| **20 a 22/10** | Rodar a análise, tabelas, gráficos, P95 e sensibilidade; pacote do dataset | Kappa com o segundo anotador; começar o Capítulo III |
| **23 a 25/10** | Revisão do texto, conferência de números e das afirmações | Fechar o texto (Resumo, Capítulo III, Considerações finais, trabalhos futuros) |
| **26/10** | — | **Entregar ao orientador** |
Riscos: cota do VirusTotal falhar (plano B: reduzir a 200 URLs por grupo e declarar); segundo anotador indisponível (plano B: kappa numa amostra menor e declarar);
publicação no Zenodo pode ficar para **depois do aval do orientador** (entregar o pacote pronto para publicação e o plano).

## 4. Problemas conhecidos, sem correção prevista (registrar como limitação)
- Idade do domínio vem vazia para `.br` (WHOIS não devolve a data): o sinal de "domínio recente" não funciona no TLD do projeto.
- O teste de SSL do Node não completa certificados intermediários: sites legítimos com cadeia incompleta levam +3 pontos.
- Apenas ~30% a 60% das URLs maliciosas coletadas estão vivas no momento da captura.
- O P95 de 8 s do PTG deve falhar (limite do VirusTotal grátis e submissão ao urlscan).
