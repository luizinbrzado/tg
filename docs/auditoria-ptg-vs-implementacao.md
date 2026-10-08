# Auditoria: PTG (v5) × o que foi implementado

Levantamento em 07/10/2026, comparando `docs/PTG_Lupa_v5.docx` com o código, os dados e a documentação do repositório.
Serve para (1) saber o que falta, (2) saber onde o projeto se afastou do PTG e (3) preparar a conversa com o orientador.
Legenda: ✅ cumprido · 🟡 parcial · ❌ não feito · ⚠️ divergência (fizemos diferente do prometido).

---

## 1. Promessas do PTG: o que está entregue

### Objetivos (seção 1.3)
| Objetivo | Situação |
|---|---|
| 1. Encurtador com análise multifatorial por hop, ≥ 5 fontes, fricção adaptativa | ✅ 6 fontes, 3 telas de fricção, máximo entre hops (ressalvas na seção 3) |
| 2. Modelo de ameaças BR validado, **com ganho experimental de acurácia** | 🟡 modelo implementado; **validação experimental inexistente** |
| 3. Lupa-BR Dataset (~600 URLs anotadas, DOI, CC-BY 4.0) | 🟡 URLs coletadas, mas sem anotação rica, sem kappa, sem publicação |

### Resultados esperados (lista do PTG)
| Entrega | Situação |
|---|---|
| Endpoint de criação de links com validação | ✅ |
| Análise integrada VT + GSB + urlscan + PhishTank + URLhaus | ✅ (urlscan com ressalva, seção 3, item 5) |
| Análise por hop com score por nó | ✅ até 15 hops, HTTP e `<meta refresh>`, sem JS |
| Modelo de ameaças BR (vocabulário, typosquatting, marcas) | ✅ 30 marcas (exatamente a meta mínima), normalização `1→i`/`0→o`, TLDs, palavras de urgência e prêmio |
| Página de preview com screenshot e composição do score | 🟡 existe, mas screenshot e veredito do urlscan só aparecem para URLs já escaneadas por terceiros |
| Resposta adaptativa (bloqueio / fricção / divulgação) | ✅ limiares 50 e 80 |
| Lupa-BR Dataset ~600 URLs no Zenodo com DOI | ❌ nada publicado |
| Dashboard para o criador | ✅ |

### Cronograma (Quadro 6)
Semanas 1 a 11 (plataforma, integrações, scoring, frontend, fricção) estão entregues. **Pendentes: S12 expansão da coleta,
S13 experimento comparativo, S14 publicação do dataset, S15 capítulos de implementação e resultados, S16 conclusão e defesa.**
O gargalo é o experimento: a coleta com o VirusTotal (500 requisições/dia) leva ~5 dias só para os 4 grupos.

---

## 2. Promessas NÃO cumpridas

| # | Promessa no PTG | Estado real | Gravidade |
|---|---|---|---|
| 1 | Experimento A/B com e sem features BR: ganho ≥ 8 pp, FP BR < 5%, aumento de FP ≤ 2 pp (3.3, 3.6, hipótese 1.2) | Sem dados. Não existe flag para desligar o léxico (a ideia é usar `score_aditivo − léxico`). Sem script de análise | **Crítica** |
| 2 | 4 grupos de 300 URLs (maliciosas e benignas, BR e internacionais) (3.3) | 300 mal. BR, 300 mal. int. e 300 benignas int. prontas. **Benignas BR: 300 desde 08/10/2026** (150 iniciais + 150 novas em dois estratos, ver [benignas-br-adicionais.md](benignas-br-adicionais.md)). Falta revisar uma amostra manualmente | Média |
| 3 | Métricas de 3.6: acurácia ≥ 90%, FN ≤ 7%, **P95 ≤ 8 s**, cobertura por hop ≥ 95% | Nada medido. O P95 provavelmente é inviável: o VirusTotal grátis impõe ≥ 15 s por requisição, serializado | Alta |
| 4 | Anotação rica, Quadro 5: `tipo_golpe`, `marca_impersonada`, `vetor_distribuicao`, `idioma_conteudo`, `features_lexicas` | 🟡 `idioma_conteudo` **agora é coletado** (`content.py`, 07/10), mas só nas URLs vivas (3% a 38% das coletadas). `tipo_golpe` e `vetor_distribuicao` vêm das denúncias confirmadas; `marca_impersonada` e `features_lexicas` ainda não saem no CSV final | Alta |
| 5 | Kappa de Cohen ≥ 0,75 em 10% do dataset, 2 anotadores (3.4) | Não iniciado; a planilha do revisor está vazia | Alta |
| 6 | Zenodo + DOI + CC-BY 4.0 + JSON Schema + README + script de validação (3.4) | Nada existe | Alta |
| 7 | Fontes da coleta: boletins do CERT.br, SaferNet, mídia, PhishTank/URLhaus filtrados por `.br` (3.4) | **Verificado em 08/10/2026**: CERT.br e SaferNet só publicam agregados; PhishTank bloqueia o download em massa e só permite consulta por URL; URLhaus tem 42 URLs `.br` (0,06%), todas malware. Usamos URLScan, PhishStats, Phishing.Database e OpenPhish. Detalhes e texto de justificativa em [fontes-prometidas-no-ptg.md](fontes-prometidas-no-ptg.md). Além disso, o **URLhaus estava inoperante no runtime** (API passou a exigir chave) e foi corrigido | Média |
| 8 | Pesos "ajustados experimentalmente sobre o dataset" (3.2) | Valores fixos, nunca calibrados | Média |
| 9 | Modelo léxico "em arquivo JSON versionado, parte do código" (3.3) | Está em constantes TypeScript ([lexicalBR.ts](../backend/src/services/lexicalBR.ts)) | Média |
| 10 | Risco crítico com "confirmação digitada" (3.1 e 2.4) | Não há: o crítico bloqueia sem botão de prosseguir (coerente com a Figura 5 e com 3.5, mas **o PTG se contradiz**) | Baixa |
| 11 | Containerização com Docker e Compose (3.1) | ✅ **Cumprido em 08/10/2026**: API, worker, frontend, banco, Redis e migrations em containers; pipeline e avaliação do dataset em perfil `tools`. Ver [docker.md](docker.md) | — |
| 12 | Snapshot do HTML das páginas coletadas, para preservação (Resultados esperados) | 🟡 **agora existe** para URLs vivas na coleta (`snapshots/*.html.gz`, fora do git). As URLs coletadas antes (a maioria) já morreram e não têm snapshot | Média |
| 14 | **"Configurar alertas"** (caso de uso do Criador, Figura 2) | Não existe. A tabela `alertas` foi criada na migration inicial e **nunca é usada**; não há tela, rota nem envio de notificação | Média |
| 13 | Cobertura por hop (≥ 95%) | Sem instrumentação para medir. Além disso, até 07/10 a contagem de hops era **inflada** por um bug no meta-refresh (corrigido; ver [urls-de-teste-hops.md](urls-de-teste-hops.md)). Destinos com certificado TLS inválido eram um ponto cego (**corrigido em 07/10**: a cadeia é seguida e o hop é marcado `tlsInvalido`) | Média |

---

## 3. Onde "ferimos" o PTG (fizemos diferente do prometido)

| # | O que o PTG diz | O que fizemos | Impacto e o que fazer |
|---|---|---|---|
| 1 | **Quadro 3**: VT 30, GSB 20, urlscan 15, listas 10, léxico 15, WHOIS 10 (soma 100) | Tetos reais: VT **25**, urlscan **20**, listas **15** (soma **105**, score saturado em 100) | Corrigido na tela (`SOURCE_MAX`). **A Figura 4 do próprio PTG já mostra 25/20/20/15/15/10**, então o PTG se contradiz. Atualizar o texto do Quadro 3 |
| 2 | 3.2: score = **soma ponderada** | **Piso por evidência definitiva**: GSB, PhishTank/URLhaus → mínimo 80; urlscan malicioso → mínimo 50 | Extensão não prevista. Evidências em [scoring-evidencia-definitiva.md](scoring-evidencia-definitiva.md). Precisa aparecer no texto e ser validada com o orientador |
| 3 | **Fora do escopo**: "re-análise periódica automática" | **Implementada** ([reanalysis.ts](../backend/src/worker/reanalysis.ts): a cada 7 dias para links alto e crítico) | Ou se remove, ou se assume como extensão e se atualiza a lista de "fora do escopo" |
| 4 | "Reportar link suspeito" (Figura 2) e o botão "Reportar" (Figuras 4 e 5); **o texto não descreve o que ele faz** | O botão existe em todos os tiers, e foi acrescentada uma **camada de revisão** (hash de sessão, limite por IP, tela de admin, exportação para o dataset). Documentado em [denuncias-responsabilidade.md](denuncias-responsabilidade.md) | A camada de revisão é extensão. **O PTG cita LGPD só na lista de siglas e nunca trata o tema**: criar seção |
| 5 | urlscan: "captura em sandbox isolado", veredito da API | ✅ **Corrigido em 07/10**: sem scan recente (≤ 7 dias) o Lupa **submete a URL** (`unlisted`) e aguarda o veredito (teste real: 28,5 s). Antes só pesquisava scans existentes e links novos saíam sem veredito e sem screenshot | Custo: +15 a 60 s por URL nova (P95), cota diária e envio da URL a terceiro. Ver [urlscan-submissao.md](urlscan-submissao.md) |
| 6 | GSB "ponderado pelo tipo de ameaça" | Binário: 20 pontos se houver qualquer ameaça | Documentar ou implementar a ponderação |
| 7 | PhishTank/URLhaus: "soma binária da presença" | Graduado: PhishTank 15, URLhaus online 12, offline 5 | Documentar |
| 8 | WHOIS: "país de **hospedagem**" | Usa o país do **registrante** (campo WHOIS), que muitas vezes é ocultado por privacidade; não é geolocalização do IP | Renomear no texto ou trocar por geolocalização do IP |
| 9 | Fricção alta: texto diz 5 s; Figura 4 diz "3 segundos" | Implementado 5 s | Corrigir a figura |
| 10 | Natureza da pesquisa: **aplicada** (Gil, 2002) | O **Modelo TG ADS** orienta pesquisa **experimental** e tem a seção "Padrões para pesquisa experimental" | Alinhar com o orientador antes de escrever o Capítulo II |
| 11 | Tamanho do dataset: "~600 (300 + 300)" em 1.3 e 3.4, mas **4 × 300 = 1.200** em 3.3 | Duas metas contraditórias no próprio PTG | Escolher uma e ajustar o texto |
| 12 | Coleta de URLs BR (3.4) por boletins e feeds filtrados por `.br` | Seleção por **filtro léxico** (marca, palavra, TLD), os mesmos sinais que o `lexicalBR.ts` pontua → **circularidade** | Mitigado com `fetch_independent.py` (seleção por país de hospedagem). Deve entrar nas ameaças à validade |
| 13 | Camadas: controllers, services, repositories, workers | `routes`, `services`, `worker` (sem camada de repositórios) | Menor: ajustar o texto |
| 14 | Quadro 1 "em sequência evolutiva" (Modelo TG) | A ordem do Quadro 1 não é cronológica (ex.: Souza 2019 depois de Saka 2025) | Reordenar |

---

## 4. O que fizemos A MAIS (inventário)
Decisão de 07/10/2026: **nenhuma funcionalidade nova será construída**; o foco é fechar o que falta. As denúncias ficam como estão.
Tamanhos aproximados em linhas (o backend tem ~2.540 e o frontend ~1.850, fora testes e pipeline).

### 4.1 Extras de fato (não pedidos no PTG)
| # | Extra | Tamanho | Relação com o PTG | O que fazer (sem escrever código) |
|---|---|---|---|---|
| 1 | **Camada de revisão das denúncias**: hash de sessão, limite por IP, papel admin, tela de revisão, exportação das confirmadas para o dataset (e o painel com motivo e vetor) | ~860 (373 backend + 177 testes + 314 frontend) | **O básico É prometido**: "Reportar link suspeito" é um caso de uso do Visitante (Figura 2) e o botão "Reportar" aparece nas telas das Figuras 4 e 5. O **texto** do PTG nunca menciona denúncia, e nenhuma figura mostra revisão, admin ou uso no dataset | Manter como está. No TG: descrever o "Reportar" como cumprimento da Figura 2 e a revisão como **extensão**, com ~1 página de **LGPD e limitações**. Perguntar ao orientador |
| 2 | **Re-análise automática** (`reanalysis.ts`, a cada 7 dias para alto e crítico; inicia sozinha com o worker) | 43 | ⚠️ O texto do PTG a lista **uma única vez, entre os itens fora de escopo** ("re-análise periódica automática"). O botão **manual** "Reanalisar" **não** está excluído | O único extra que **contradiz o PTG**. Em 07/10 ela ainda **não executou nenhuma vez** (não havia link alto ou crítico com mais de 7 dias). Ou se cita no TG como "implementada além do escopo", ou se desliga. Ver 4.4 |
| 3 | **Piso por evidência definitiva** no score | ~35 | Estende a "soma ponderada" do Quadro 3 | Manter; já documentado com o caso real (48 → 80). Citar como decisão de projeto |
| 4 | **Exibição segura de URL** (domínio destacado, não clicável, aviso `xn--`) | 88 | Não pedido | Manter; uma frase no TG |
| 5 | **Log de cliques** (`/links/:slug/event`, tabela `analises`: prosseguir, voltar) | pequeno | Não pedido | Manter; útil para medir fricção. Citar só se for usar o dado |
| 6 | **Criação anônima de link** no backend (`optionalAuth`) sem tela no frontend | pequeno | Não pedido; é código sem uso | Deixar; mencionar como limitação (ou ignorar) |
| 7 | **Conveniências de interface**: copiar link, remover, repetir análise, polling automático | pequeno | Não pedido | Manter; sem necessidade de citar |
| 8 | **Scripts exploratórios do pipeline**: `probe_sources`, `quality_v2` + teste, `reset_base`, `run_dataset_safe`, `consolidate` | ~1.000 | Apoio à coleta; não afetam o produto | Não citar no TG. Podem ficar no repositório |

### 4.2 Extras que **servem a algo prometido** (não são excesso)
| Extra | Por que existe |
|---|---|
| `fetch_intl_malicious/benign` | os 4 grupos do experimento (maliciosas e benignas, BR e internacionais) exigem URLs internacionais |
| `fetch_independent` e sinais de seleção | mitigam a **circularidade** do experimento (o filtro léxico escolhia as URLs que o léxico pontua) |
| `content.py` / `enrich_content` / snapshots | `idioma_conteudo` (Quadro 5) e preservação do HTML (Resultados esperados) |
| Submissão ao urlscan | o PTG promete screenshot e veredito em sandbox |
| Correção dos tetos, meta-refresh, TLS inválido | são **correções** (o PTG mostra os tetos reais na Figura 4; os dois outros eram bugs) |
| Autenticação JWT, cache, logging, retry e delete de links | infraestrutura implícita no "dashboard para o criador" e no "cache agressivo" |
| Testes (13 suítes, 87) e documentação em `docs/` | qualidade; úteis como evidência no Capítulo III |

### 4.3 Resumo do risco de escopo
- **Contradiz o PTG:** só a re-análise automática (item 2).
- **Pede texto extra no TG:** denúncias (1) e piso (3), por serem decisões que o orientador precisa validar.
- **Não custa nada manter:** o restante.

### 4.4 Denúncias e re-análise: o que o PTG diz, exatamente
| Tema | Onde aparece no PTG | O que está implementado |
|---|---|---|
| Reportar link suspeito | **Só nas figuras**: caso de uso do Visitante (Fig. 2); botão "Reportar" nas telas das Fig. 4 (alto) e Fig. 5 (crítico). **Nunca no texto** | ✅ Botão em **todos** os tiers (a Fig. 6, risco baixo, não tinha) + camada de revisão (extra) |
| Destino da denúncia | Não diz. Nenhuma figura mostra revisão, selo "denunciado" ou "confirmado" | Fila de revisão para admin; só as confirmadas vão ao dataset; **a tela não mostra selo** (decisão: deixar assim) |
| Re-análise periódica automática | **Uma menção**: lista de itens **fora de escopo** | ⚠️ Implementada e ativa por padrão |
| Configurar alertas (Criador) | **Só na Figura 2** | ❌ Não implementada (tabela `alertas` sem uso) |

**Contradição interna do PTG que vale citar:** a Figura 2 promete "Configurar alertas" (avisar o criador quando algo muda), mas o texto
exclui a re-análise periódica, justamente o mecanismo que perceberia a mudança de risco de um link depois de criado. Quem assume a
re-análise (como o código faz) tem a base técnica para os alertas; quem a exclui, não tem como entregá-los.

### 4.5 Figuras do PTG × implementação
| Figura | Promessa | Situação |
|---|---|---|
| 1 Arquitetura | Frontend, API REST, fila BullMQ, worker, PostgreSQL, 6 integrações | ✅ (a API também tem limitador por IP e revisão, que não estão no diagrama: atualizar) |
| 2 Casos de uso | Criador: criar link, dashboard, **configurar alertas**. Visitante: acessar, preview, reportar | ✅ exceto **alertas** ❌ |
| 3 Fluxo por hop | cadeia, 6 fontes em paralelo, máximo dos hops | ✅ (acrescentar o piso após o score parcial) |
| 4 Risco alto | atraso de **3 s** (texto do PTG diz 5 s), "Reportar", motivos com números | ✅ 5 s e botão; 🟡 motivos genéricos, sem números ("47 de 90 motores") |
| 5 Risco crítico | limiar **≥ 85** (texto diz 80), "**Captura não exibida** (proteção contra conteúdo malicioso)", botão Prosseguir indisponível | ✅ bloqueio; ⚠️ limiar real 80; ⚠️ **nossa tela crítica MOSTRA a prévia do site** (a figura a esconde); 🟡 motivos sem números |
| 6 Risco baixo | "score **< 40**" (texto diz 50), "Indicadores positivos" (✓ registrado há 7 anos, SSL válido, sem listagens), "ver detalhes" | ✅ divulgação informada; ⚠️ limiar real 50; 🟡 não mostramos frases positivas, só as fontes com 0/teto |

O PTG se contradiz nos limiares: texto 50 e 80; figuras 40 e 85. O código segue o texto (50 e 80). Corrigir as figuras ou o texto.

## 5. Prioridades sugeridas

**P0 — bloqueiam a defesa**
1. Rodar o experimento (4 grupos, `score_aditivo`, VT com ~5 dias de coleta) e escrever o script de análise (IC 95%, McNemar).
2. Ampliar e qualificar as benignas BR (≥ 300, incluindo bancos e gov.br legítimos, não só Tranco).
3. Anotação manual com segundo anotador e kappa (inclui o campo `tipo_golpe` e `marca_impersonada`).
4. Decidir o tratamento do urlscan (submeter ou assumir a limitação).
5. Corrigir o texto do Quadro 3 e documentar o piso.

**P1 — exigidos pelo PTG**
6. Schema JSON, README, validação e publicação no Zenodo (DOI).
7. Medir P95, cobertura por hop e latência por fonte (instrumentar no worker).
8. Avaliação de usabilidade com usuários (ver roteiro).

**P2 — desejáveis**
9. Dockerizar tudo (stand-by). 10. Mover o léxico para JSON. 11. Testes de frontend.

---

## 6. O que levar ao orientador (decisões que não são minhas)

1. Natureza da pesquisa: aplicada (PTG) ou experimental (Modelo TG ADS)?
2. Dataset: 600 (300 + 300) ou 1.200 (4 × 300)? Aceita 150 benignas BR se forem de boa qualidade?
3. O piso por evidência definitiva e as denúncias podem entrar como contribuições além do PTG, ou devem ficar como extensão?
4. Re-análise automática: remover ou assumir?
5. Circularidade: aceita anotação manual de uma amostra aleatória como padrão-ouro do teste?
6. O P95 de 8 s deve ser revisto no texto, dado o limite do VirusTotal grátis?
7. LGPD: precisa de uma seção ou de parecer?
8. Qual a data limite de entrega e de defesa? (O cronograma original pressupõe 16 semanas.)

---

## 7. Citações do PTG conferidas nas fontes (07/10/2026)
Conferi na página de resumo (arXiv) de quatro referências. **Duas estão com autoria ou título incorretos e uma não sustenta o que o
texto afirma.** Corrija antes de entregar.

| Referência no PTG | O que a fonte diz | Situação |
|---|---|---|
| **Petelka et al. (2025)**, "The impact of URL inspection tasks on phishing detection", arXiv:2502.20234 | O arXiv:2502.20234 é **"URL Inspection Tasks: Helping Users Detect Phishing Links in Emails"**, de **Lain, Nakatsuka, Kostiainen, Tsudik e Capkun** (USENIX Security 2025), com 2.673 participantes | ❌ **Autoria e título errados.** O resumo não traz o número "74% para 35%" que o PTG atribui a Saka e Petelka |
| **Choo et al. (2022)**, "Understanding URL classification in VirusTotal" (ACM SIGMETRICS), arXiv:2205.13155 | O título é **"A Large Scale Study and Classification of VirusTotal Reports on Phishing and Malware URLs"** (Choo, Nabeel, De Silva, Yu, Khalil), 1,577 bilhão de URLs e 95 scanners | ❌ **Título errado** (o PTG diz 1,5 bilhão; confere). Confirmar o veículo antes de citar "SIGMETRICS" |
| **Costa Junior et al. (2025)**, arXiv:2511.23183, usada como prova de que faltam datasets de phishing em português | O artigo é "Identification of Malicious Posts on the Dark Web Using Supervised Machine Learning" (autores: de Jesus Filho, Bernardo, Gabriel, Zarpelão, Miani), sobre **fóruns da dark web em português**, **não é sobre phishing** | ❌ **Não sustenta a afirmação.** Autoria também difere ("Costa Junior" não consta). Reescrever ou trocar a referência |
| **Baskota (2025)**, "Phishing URL detection using Bi-LSTM", arXiv:2504.21049 | Confere: título, autora e ano; 97% de acurácia em mais de 650 mil URLs | ✅ |

**Não verifiquei** (precisam de conferência sua): Saka et al. (CHI 2025) e o número "74% para 35%"; Cofense (seis encurtadores, 65% dos links
de phishing usam encurtador); Fórum Brasileiro de Segurança Pública (24 milhões de vítimas, R$ 29 bi); Silverguard (WhatsApp 29,6%);
Starti (65% dos domínios vivem menos de 24 h); as alegações sobre Bitly, Rebrandly e Cuttly; e os demais trabalhos acadêmicos
(Augusto, Coutinho, Gochhait, Cruz, Souza, Guarizi, Teixeira, Barros, Minillo Moreira).
