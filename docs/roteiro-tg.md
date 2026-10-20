# Roteiro do TG: o que escrever e o que registrar, seguindo o Modelo TG ADS

> **Atualização 20/10/2026:** o texto completo já está em [TG_Lupa_rascunho.docx](TG_Lupa_rascunho.docx). Os estados ⬜/🟡 abaixo são de 08/10 e não foram revistos item a item; a lista atual de pendências é [o-que-falta.md](o-que-falta.md).

Mapeia a estrutura do `Modelo TG ADS 2022 v1.doc` (que exige Capítulo III de resultados) ao que o Lupa já tem e ao que
ainda precisa ser **produzido ou capturado**. Cada item tem um estado: ✅ já temos · 🟡 temos parcial · ⬜ falta.

---

## 0. Itens do Modelo que o PTG ainda não atende

| Exigência do Modelo | Situação no PTG v5 |
|---|---|
| **Resumo** deve terminar com os **resultados** ("encontrou-se os resultados que comprovaram...") | ⬜ o resumo atual é de projeto; reescrever com os números do experimento |
| "Lista de **Tabelas**" (o PTG usa "Quadros") | ⬜ renomear Quadro → Tabela |
| Trabalhos relacionados em **sequência evolutiva**, ≥ 10 (5 acadêmicos + 5 produtos), com tabela comparativa | 🟡 há mais de 10, mas fora de ordem cronológica |
| Siglas explicadas na primeira aparição | 🟡 conferir |
| **Capítulo III** (3.1 Desenvolvimento, 3.2 Implementação, avaliação e análise dos testes, 3.4 Trabalhos futuros, 3.5 Considerações finais) | ⬜ não existe |
| 2.5 Critérios: "recomenda-se um **formulário** enviado a usuários finais potenciais" | ⬜ o PTG não prevê avaliação com usuários |
| Natureza da pesquisa: **experimental** | ⚠️ PTG diz "aplicada" (decidir com o orientador) |
| Anexos e Apêndices | ⬜ |
| Considerações finais: responder às questões norteadoras, **sem citar autores nem trazer assunto novo** | ⬜ |

---

## 1. Capítulo III, 3.1 "Desenvolvimento do aplicativo"

### Prints a capturar (todos com dados reais, tela inteira, com nota de rodapé "Fonte: Autor do trabalho")
| Print | O que mostra | Estado |
|---|---|---|
| Login e cadastro | autenticação JWT | ⬜ |
| Dashboard | criar link, listagem com score e tier, copiar, remover | ⬜ |
| Detalhe do link, **risco baixo** | barras por fonte, cadeia de hops | ✅ `docs/img/` |
| Detalhe do link, **risco crítico** (o caso `eovlogin.php` com 80) | piso em ação | ✅ `docs/img/` |
| Antes/depois do piso (48 baixo → 80 crítico) | justificativa da mudança no algoritmo | ✅ `docs/img/` |
| Cadeia com **2 ou mais hops** (encurtador real → destino) | diferencial "por hop"; destaque do hop crítico | ⬜ URLs prontas em [urls-de-teste-hops.md](urls-de-teste-hops.md) |
| Preview **baixo**, **alto** (com contagem regressiva) e **crítico** | substitui as Figuras 4 a 6 (protótipos) por telas reais | ✅ `docs/img/` (ver [prints-do-sistema.md](prints-do-sistema.md)); falta capturar a contagem regressiva do alto |
| Preview em estado "pendente" | análise assíncrona | ⬜ |
| URL com domínio destacado e aviso `xn--` | exibição segura de URL | ⬜ |
| **Comparação com o Chrome**: aviso "Site perigoso" do Safe Browsing × tela de risco crítico do Lupa, para a mesma URL | contextualiza a fricção adaptativa (Saka et al.) | 🟡 print do Chrome em `docs/img/chrome-safe-browsing-login-pjacesso.png`; falta o print do Lupa |
| Painel de denúncia aberto, erro e confirmação | UX de responsabilidade | ⬜ |
| Tela de revisão `/admin/denuncias` | fila de revisão e limiar de 3 sessões | ⬜ |

### Diagramas a (re)fazer
| Diagrama | Estado |
|---|---|
| Arquitetura (Figura 1) incluindo Redis como limitador e fila, e o pipeline Python | 🟡 atualizar |
| Casos de uso (Figura 2) com **três atores**: criador, clicador, revisor/admin | 🟡 atualizar |
| Fluxo por hop (Figura 3) | ✅ conforme código (acrescentar o piso após o score parcial) |
| **Modelo entidade-relacionamento** (usuarios, links, hops, analises, alertas, denuncias, cache_externo) | ⬜ |
| **Diagrama de sequência**: criação → fila → worker → preview | ⬜ |
| Fluxo da **denúncia** (envio → deduplicação → revisão → dataset) | ⬜ |
| Pipeline de coleta do dataset (fontes → filtro/seleção → captura → anotação → publicação) | ⬜ |

### Tabelas e trechos de código
- Pontuação real de cada fonte, com os tetos (25/20/20/15/15/10) e a regra do piso.  ⬜
- Vocabulário léxico (30 marcas, palavras de risco, TLDs) como tabela ou apêndice.  🟡
- Endpoints da API (rota, método, autenticação, resposta).  ⬜
- Um trecho curto de `applyEvidenceFloor` e um de `lexicalBR`, se o orientador quiser código.  ✅

---

## 2. Capítulo III, 3.2 "Implementação, avaliação e análise dos testes"

### 2.1 Dados do experimento (hipótese central)
| Resultado | Estado |
|---|---|
| Tabela A/B: detecção com e sem léxico BR nos 4 grupos, ganho em pp, FP | ⬜ **bloqueado pela coleta** |
| Intervalos de confiança (95%) e teste de McNemar | ⬜ |
| Matriz de confusão (com e sem BR) | ⬜ |
| **Estratificação por sinal de seleção** (só `.br`, só marca, só palavra, mais de um): mostra se o ganho resiste à circularidade | ⬜ (dados prontos em `*_selection_signals.csv`) |
| Resultado no **conjunto independente** (`indep_br_export*.csv`, 704 URLs por país de hospedagem) | ⬜ |
| **Ablação "placebo"** (léxico com marcas/palavras não-BR) para provar que o efeito é do vocabulário BR | ⬜ |
| Curva ROC e escolha do limiar (50) | ⬜ |

### 2.2 Métricas prometidas em 3.6
| Métrica | Meta | Estado |
|---|---|---|
| Acurácia geral | ≥ 90% | ⬜ |
| FP em benignas BR | ≤ 5% | ⬜ |
| FN em maliciosas BR | ≤ 7% | ⬜ |
| **Tempo médio e P95 por URL** | ≤ 8 s | ⬜ instrumentar o worker; relatar com honestidade se falhar |
| Cobertura por hop | ≥ 95% | ⬜ definir a métrica e instrumentar |
| Marcas BR mapeadas | ≥ 30 | ✅ 30 |

### 2.3 Dados do dataset (tabelas e gráficos)
- Tamanho por grupo e por fonte (URLScan, PhishDB, OpenPhish, PhishStats, Tranco, denúncias).  🟡
- Distribuição por marca impersonada, por TLD, por tipo de golpe e por vetor.  ⬜
- Proporção de URLs **vivas × mortas** na captura (38%, 29%, 3% conforme a fonte).  ✅ dados existem
- **Falsos positivos por estrato das benignas BR** (`institucional_dificil` × `popular`): reportar separadamente; o estrato difícil é adversarial de propósito.  ⬜ (depende do experimento)
- Distribuição de **`idioma_conteudo`** (pt-BR, pt, en, es, misto...) e taxa de `indisponivel`.  🟡 coletado só para URLs vivas; rodar `fetch_independent.py` logo após cada coleta
- **Acurácia da detecção de idioma** (conferir uma amostra manual de ~50 páginas, por exemplo) para poder citar o número.  ⬜
- **Distribuição do número de hops** por classe (maliciosa × benigna): nas capturas, as cadeias mais longas são de sites legítimos e as maliciosas têm 2 a 3 hops.  ⬜ (dados em `redirect_chain_length`)
- Quantas URLs têm **snapshot do HTML** guardado (preservação) e quantas já tinham morrido.  🟡
- Distribuição de score por classe (histograma) e por fonte (boxplot).  ⬜
- Kappa de Cohen (amostra de 10%, 2 anotadores).  ⬜
- Cobertura de cada fonte externa: % de `not_found` e `unavailable` (principalmente urlscan e VT).  ⬜ (consulta ao banco)
- **urlscan: veredito vindo de `busca` × `submissao`** (campo `origem`) e quanto a submissão elevou a detecção e a latência.  ⬜
- **Contribuição marginal de cada fonte**: quantas URLs só uma fonte detectou.  ⬜

### 2.4 Testes de software
- Resultado do `jest`: 13 suítes, 77 testes passando (print do terminal).  ✅
- Relatório de **cobertura** (`jest --coverage`).  ⬜
- Cenários de teste de aceitação (tabela: entrada → resultado esperado → obtido) para os 3 tiers.  ⬜

### 2.5 Avaliação com usuários (recomendada pelo Modelo, seção 2.5)
Formulário curto (Google Forms), 10 a 20 pessoas, mostrando as três telas e perguntando: entendeu o aviso? clicaria em
prosseguir? confiou no sistema? Incluir a escala **SUS** (10 perguntas). Isso sustenta a contribuição de "fricção adaptativa"
com dado próprio, e não só com Saka et al. (2025).  ⬜

### 2.6 Estudos de caso
5 a 8 URLs reais (uma por tipo de golpe: Pix, falsa central, gov.br, Correios, loja falsa), cada uma com print do detalhe e
análise do que cada fonte viu.  ⬜

---

## 3. Seções que precisam de texto novo

| Seção | Conteúdo |
|---|---|
| **Ameaças à validade** | circularidade da seleção; benignas fáceis; URLs mortas; viés dos feeds; limite do VT e da cota do urlscan; veredito do urlscan vindo de scans de terceiros (`busca`) × submissão; idioma detectado é o do site hospedeiro comprometido; destinos que respondem 403 ao Lupa (causa indeterminada, provavelmente do provedor) e destinos com certificado TLS inválido (agora seguidos, marcados `tlsInvalido`; ver urls-de-teste-hops.md); NAT nas denúncias; subtração aproximada para o "sem BR" |
| **Ética e LGPD** | coleta de URLs de phishing (o pipeline lê HTML como texto, sem JS; nenhum site foi aberto no navegador); **envio de URLs ao urlscan (terceiro)**; guarda de snapshots de HTML de phishing; HMAC de sessão; texto livre das denúncias; licença do dataset |
| **Decisões de projeto** (extensões do PTG) | piso por evidência definitiva; denúncias; **submissão de URLs ao urlscan** (e o custo em latência e cota); re-análise automática (assumir ou remover); snapshot do HTML |
| **Trabalhos futuros** (3.4) | SHAP, fricção por perfil cognitivo, QR Code, extensão de navegador, Docker, léxico em JSON, snapshot do HTML |
| **Considerações finais** (3.5) | responder às 3 questões norteadoras (sem autores novos) |

## 4. Apêndices e anexos sugeridos
- Apêndice A: vocabulário léxico completo (marcas, palavras, TLDs, regras de typosquatting).
- Apêndice B: codebook de anotação e JSON Schema do dataset.
- Apêndice C: exemplo de resposta da API (`composicao_score` com `score_aditivo` e `escalonamento`).
- Apêndice D: instruções de instalação e execução (do README).
- Apêndice E: formulário de usabilidade e termo de consentimento.
- Anexo: PTG v5 e parecer do orientador (documentos não elaborados por você).

## 5. Referências a acrescentar
LGPD (Lei 13.709/2018); princípios FAIR (Wilkinson et al., 2016); Cohen (1960, kappa); Brooke (1996, SUS);
documentação das APIs usadas que ainda não constam (PhishStats, Safe Browsing v4, Phishing.Database); Tranco (Le Pochat et al., 2019).
Confirmar cada referência antes de citar.

## 6. Ordem de trabalho sugerida
1. Capturar os prints (levam uma tarde e não dependem de dados).
2. Rodar a coleta do experimento em paralelo (dura dias).
3. Anotar a amostra manual (e conseguir o segundo anotador).
4. Escrever o script de análise e gerar tabelas e gráficos.
5. Escrever o Capítulo III em cima dos números reais.
6. Reescrever o Resumo e as Considerações finais por último.
