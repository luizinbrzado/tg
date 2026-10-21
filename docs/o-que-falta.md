# O que ainda falta (lista única e atual)

Atualizado em **20/10/2026**. Entrega ao orientador: **26/10/2026** (faltam 6 dias).
O texto completo do TG está em [TG_Lupa_rascunho.docx](TG_Lupa_rascunho.docx) (e `.pdf`): **tudo o que está em vermelho lá é pendência**, e a primeira página
do documento repete esta lista. Estado do dataset: `docker compose run --rm pipeline lupa_pipeline.dataset_status`.

## 1. Já feito (não precisa refazer)
- **Plataforma completa**, em Docker; piso por evidência definitiva; urlscan com submissão; URLhaus pelo feed público; meta-refresh e TLS inválido corrigidos; SSL por motivo; denúncias.
- **Dados do experimento:** 4 grupos de 300 URLs (`lupa_pipeline/experimento/`), com seleção independente do léxico nas maliciosas e estratos nas benignas BR.
- **Avaliação dos 4 grupos (14 a 17/10)** e **análise A/B** (`analyze_ab.py`): resultados em [avaliacao-resultados-parciais.md](avaliacao-resultados-parciais.md) (§10 síntese, §11 correção do VirusTotal).
- **Métricas do PTG (3.6) medidas:** FP BR 0,0% (atingida), ganho do léxico 0,0 pp, FN BR 92,3%, acurácia 61,5%, P95 83 a 89 s, cobertura por hop (100% das cadeias; 73,9% dos hops com as 6 fontes). Só o kappa falta.
- **Material de anotação** (120 URLs, planilhas A e B, `kappa.py`) e campos automáticos das 1.200 URLs ([anotacao.md](anotacao.md)).
- **Texto do TG** redigido inteiro (Resumo, Abstract, Introdução, Capítulos I a III, Referências), com Quadro 3 corrigido, citações de Petelka/Lain e Costa Junior corrigidas, ameaças à validade, ética/LGPD e trabalhos futuros.

## 2. Falta, em ordem de prioridade

### A. Só você pode fazer (bloqueiam a entrega)
| # | Pendência | Onde entra no TG | Prazo sugerido |
|---|---|---|---|
| A1 | **Anotar a planilha A** e **garantir que a segunda pessoa anote a B** (`Desktop\Anotacao_Lupa`). Depois, colocar as duas em `lupa_pipeline/anotacao/preenchidas/` e me pedir para rodar o kappa | 3.2.6 e a linha do kappa na Tabela 11 | **hoje (20/10)** era o prazo sugerido; no máximo 22/10 |
| A2 | **Levar ao orientador as decisões** da seção 3 (natureza da pesquisa, resultado negativo, meta de P95, tamanho do dataset, defeito do VirusTotal) | vários | antes de 26/10 (pode ser na própria entrega) |
| A3 | **Formulário de usabilidade (SUS)**: ✅ **criado e publicado em 21/10** ([formulario/](formulario/README.md)); **aguardando respostas** (meta 10 a 20 até 23/10). Se não houver respostas suficientes, retirar as seções 2.5 (último parágrafo) e 3.2.7 com aval do orientador | 2.5 e 3.2.7 | 23/10 |
| A4 | **Conferir nas fontes** os números e trabalhos não verificados (Cofense, FBSP, Silverguard, ADDP, Starti, Bitly/Rebrandly/Cuttly, Saka, Augusto, Coutinho, Gochhait, Cruz, Souza, Guarizi, Teixeira, Barros, Minillo Moreira) e a **autoria do estudo dos 622 encurtadores** (provavelmente Maggi et al., WWW 2013, e não Antoniades) | Introdução, Cap. I, Referências | 24/10 |
| A5 | ~~Prints~~ ✅ **feitos em 21/10** (13 telas capturadas automaticamente com usuário de demonstração; Figuras 4 a 12 do TG): login, dashboard, detalhe, 3 previews, cadeia de 7 hops, painel de denúncia, revisão. Só conferir | 3.1 | — |
| A6 | **Atualizar as Figuras 1, 2 e 3** (notas em vermelho abaixo de cada uma) e **criar** o diagrama entidade-relacionamento e o diagrama de sequência | 2.4 | 24/10 |
| A7 | Revisar o **Abstract**, preencher a **titulação do orientador** na folha de rosto, atualizar sumário e listas, **apagar todo o vermelho** (inclusive a página de pendências) | todo o documento | 25/10 |

### B. Eu posso fazer (é só pedir)
| # | Pendência | Observação |
|---|---|---|
| B1 | **Rodar o kappa** e preencher 3.2.6 e a Tabela 11 no documento | Depende de A1 |
| B2 | ~~Pacote do dataset~~ ✅ **feito em 20/10** ([dataset-publicacao.md](dataset-publicacao.md)): CSV, JSON Schema, README, validação, CC-BY 4.0, CITATION.cff, metadados do Zenodo | Falta só o upload no Zenodo (você, após o aval); rodar de novo depois do kappa preenche os campos humanos |
| B3 | **Corrigir o defeito do VirusTotal** (`virusTotal.ts` lê `last_analysis_stats` em vez de `attributes.stats` para URLs novas) **e repetir a avaliação** | **Só se o orientador pedir.** Leva ~4 dias de cota (até ~25/10, apertado). Sem isso, fica como limitação: no pior caso nenhum resultado muda |
| B4 | Print do terminal com os testes (14 suítes, 102 testes; pipeline 29) e relatório de cobertura (`jest --coverage`) | 3.1, se o orientador quiser |
| B5 | Gráficos para o Capítulo III (detecção por grupo, distribuição de scores, P95 por grupo) | Opcional |
| B6 | Commit de tudo o que está pendente (documento, correções em `docs/`) | Aguardando seu pedido |

### C. Não será feito (registrado como limitação ou trabalho futuro)
- **Benignas internacionais com sites navegáveis e estrato difícil:** a avaliação já foi feita com o topo do Tranco; ~30% do grupo é infraestrutura sem site (limitação, 3.3).
- **Estratificação por sinal de seleção e ablação "placebo"** do léxico: perderam sentido com ganho 0,0 pp (não há efeito a decompor).
- **Revisão manual separada de 10% a 20% das benignas novas:** coberta pela amostra de anotação (60 benignas entre os 120 itens).
- **Análise do conteúdo da página**, veredito em duas fases, calibração dos pesos, configurar alertas: trabalhos futuros (3.4).
- **Publicação no Zenodo** antes de 26/10: só depois do aval do orientador (o pacote B2 fica pronto).

## 3. Decisões
| Tema | Situação |
|---|---|
| **Natureza da pesquisa** | Decidido (13/10): **aplicada, com delineamento experimental**. Confirmar com o orientador |
| **Resultado da hipótese** | Ganho do léxico = 0,0 pp (não confirmada); FP BR = 0,0% (atingida). Decisão: **reportar como está**, sem mexer em pesos depois de ver os dados. Validar o tom com o orientador |
| **Meta de P95 (8 s)** | Não atingida (83 a 89 s). Proposta: reformular para "veredito parcial em poucos segundos" e propor a análise progressiva como trabalho futuro. Validar |
| **Tamanho do dataset** | PTG diz ~600 (Objetivo 3) e 4 × 300 = 1.200 (3.3). A avaliação usou 1.200. Definir o que será publicado |
| **Defeito do VirusTotal** (§11 de `avaliacao-resultados-parciais.md`) | **Pendente:** manter como limitação (recomendado pelo prazo; pior caso não muda nada) ou corrigir e repetir (B3) |
| **Re-análise automática** | Desligada; **não citar no TG** |
| **CERT.br e SaferNet** | Sem pedido formal; no TG: "não foram solicitados" |
| **Teste de SSL** | Feito: motivos separados (cadeia incompleta não pontua) e análise de sensibilidade sem WHOIS/SSL (não muda as conclusões) |

## 3b. Cronograma até 26/10
| Quando | Claude | Você |
|---|---|---|
| **20 a 22/10** | B2 (pacote do dataset); B1 assim que as planilhas voltarem | **A1 anotação (você e a segunda pessoa)**; A3 enviar o formulário |
| **23 a 24/10** | Atualizar o documento com kappa (e SUS, se houver); B4/B5 se quiser | A4 conferir citações; A5 prints; A6 diagramas |
| **25/10** | Revisão final de números e afirmações | A7 revisão final, apagar o vermelho |
| **26/10** | — | **Entregar ao orientador** (com as decisões da seção 3) |
Riscos: segunda pessoa não anotar a tempo (plano B: entregar sem kappa, declarado como pendente, ou kappa numa amostra menor); formulário sem respostas (plano B: retirar a seção com aval).

## 4. Problemas conhecidos (já registrados como limitação no TG, seção 3.3)
- **VirusTotal indisponível em 24% dos hops** (defeito para URLs novas + cota); pior caso não muda nenhuma classificação.
- Idade do domínio vem vazia para `.br` (WHOIS não devolve a data); o "país" é o do registrante.
- O Node não completa certificados intermediários (cadeia incompleta **não** é penalizada desde 13/10).
- Decaimento: 40% das maliciosas BR e 27% das internacionais já estavam fora do ar na avaliação.
- P95 muito acima de 8 s (VirusTotal grátis, PhishTank 1 consulta/20 s, sandbox do urlscan).
