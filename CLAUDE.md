# CLAUDE.md — Lupa

Contexto de projeto para trabalhar no Lupa. Leia isto antes de mexer em qualquer parte do sistema — ele documenta tanto o que o Trabalho de Graduação (TG) promete quanto o que o código realmente faz hoje, incluindo os pontos onde os dois divergem.

## O que é o Lupa

Encurtador de URLs com análise multifatorial de segurança **por hop** (cada salto da cadeia de redirecionamento é analisado individualmente, não só o destino final) e um modelo de ameaças calibrado para o ecossistema brasileiro de fraude digital (Pix, gov.br falso, bancos/fintechs nacionais, WhatsApp como vetor). É o Trabalho de Graduação de Luiz Gustavo Trindade Neves, curso de Tecnologia em Análise e Desenvolvimento de Sistemas, FATEC Indaiatuba (Dr. Archimedes Lammoglia), orientação do Prof. Marlon Palata Fanger Rodrigues.

O documento oficial do projeto (PTG — Projeto de Trabalho de Graduação) está em `~/Desktop/PTG_Lupa_v5 (2).pdf` (fora deste repo — considere copiar para `docs/` se for útil ter versionado). Ele NÃO está em `docs/`, que hoje está vazio (ver seção de lacunas).

### Contribuição central (conforme o PTG)

1. Score próprio por hop da cadeia de redirecionamento, agregado pelo **máximo** ("a cadeia é tão segura quanto o elo mais fraco") — não pela média.
2. Modelo de ameaças brasileiro: vocabulário PT-BR, marcas nacionais impersonadas, TLDs de risco, padrões de typosquatting.
3. Fricção adaptativa em 3 níveis: bloqueio automático (crítico), fricção visual com delay (alto), divulgação informada sem atrito (baixo) — baseado em Thaler & Sunstein (Nudge) e Saka et al. (CHI 2025).
4. Subproduto: **Lupa-BR Dataset**, dataset público anotado de URLs maliciosas/benignas brasileiras, a ser publicado no Zenodo com DOI sob CC-BY 4.0.

### Hipótese central do TG (o que precisa ser provado)

Que features léxicas brasileiras produzem ganho de acurácia ≥ 8 pontos percentuais em URLs maliciosas brasileiras (vs. modelo só com features anglófonas), mantendo falsos positivos em URLs benignas BR < 5%. **Isso ainda não foi validado experimentalmente** — ver lacuna B abaixo, é o maior risco do projeto no momento.

## Estrutura do repositório

```
tg/
├── backend/          API REST (Express) + worker de análise (BullMQ) — TypeScript
│   ├── src/
│   │   ├── routes/        auth.ts, health.ts, links.ts
│   │   ├── services/      slug, links, redirects (segue a cadeia), hops (persiste),
│   │   │                  scoring (agregação), lexicalBR (modelo BR),
│   │   │                  virusTotal, safeBrowsing, urlscan, phishTankUrlhaus, whois
│   │   ├── worker/        index.ts (BullMQ worker), processor.ts (pipeline de análise),
│   │   │                  reanalysis.ts (scheduler de reanálise automática)
│   │   ├── middleware/    requireAuth / optionalAuth (JWT)
│   │   └── queues/        analysisQueue.ts
│   ├── migrations/    5 migrations (node-pg-migrate) — schema completo
│   ├── tests/          11 arquivos jest, ~750 linhas
│   └── scripts/        collect-dataset.ts (Marco 10 — avalia dataset via API)
├── frontend/          React 19 + TypeScript + Vite + Tailwind 4
│   └── src/pages/     AuthPage, DashboardPage, LinkDetailPage, PreviewPage
├── dataset/           CSVs/JSONs gerados por collect-dataset.ts (NÃO commitados — ver gitignore)
├── lupa_pipeline/     Pipeline Python de coleta/anotação do Lupa-BR Dataset (venv própria)
├── docker-compose.yml Postgres 16 + Redis 7 (só infra — app roda via npm, não containerizada)
├── DECISIONS.md       Histórico de decisões técnicas por marco — LEIA, é o changelog real
└── docs/              VAZIO hoje (ver lacuna C)
```

Monorepo com npm workspaces (`backend` + `frontend`). O worker do BullMQ vive dentro de `backend/src/worker/`, não é workspace separado (decisão registrada em DECISIONS.md, "a confirmar no Marco 2" — nunca foi revisitada).

## Stack técnica

- **Backend**: Node.js + Express 4 + TypeScript, `tsx` para dev, `node-pg-migrate` para migrations, Jest para testes, ESLint + Prettier.
- **Frontend**: React 19, TypeScript, Vite 8 (rolldown), Tailwind CSS 4, React Router 7. Sem framework de state management — fetch direto via `lib/api.ts`, sessão em `localStorage`.
- **Banco**: PostgreSQL 16 (JSONB para dados semiestruturados: `composicao_score`, `analise` por hop, `resposta` do cache externo).
- **Fila/cache**: Redis 7 + BullMQ (fila `analysis`, concorrência 2, 3 tentativas com backoff exponencial).
- **Auth**: JWT (jsonwebtoken) + bcryptjs. `usuario_id` em `links` é nullable — criação de link anônima é suportada pelo backend (`optionalAuth`), mas o frontend não expõe esse fluxo (login é obrigatório antes do dashboard).
- **Pipeline de dataset**: Python 3.14 (venv em `lupa_pipeline/.venv`), `requests`, `beautifulsoup4`, `tldextract`, `openpyxl` (lê/escreve os workbooks de anotação).
- **Fontes de threat intelligence integradas em runtime**: VirusTotal v3, Google Safe Browsing v4, urlscan.io, PhishTank (checkurl anônimo), URLhaus, WHOIS (via `whoiser`) + verificação de SSL via `tls.connect`.

## Setup local

**Tudo roda em Docker** (decisão de 08/10/2026): não inicie API, worker nem Vite por fora (`npm run dev:*`). Detalhes em `docs/docker.md`.

```bash
docker compose up -d --build        # postgres, redis, migrate, api (:3001), worker, frontend (:5173)
docker compose exec api npx jest    # testes do backend, dentro do container
docker compose run --rm pipeline lupa_pipeline.fetch_independent --target 500   # coleta do dataset (Python)
docker compose run --rm collect --input ../lupa_pipeline/base_export_consolidado.csv   # avaliação contra a API
```

A aplicação fica em `http://localhost:5173` e a API em `http://localhost:3001` (a 3000 do host estava ocupada por outro projeto). Atrás do nginx é preciso `TRUST_PROXY=1` (número).

`backend/.env` (gitignored) tem `DATABASE_URL`, `REDIS_URL`, `PORT`, `JWT_SECRET`, `VIRUSTOTAL_API_KEY`, `GOOGLE_SAFE_BROWSING_API_KEY`, `URLSCAN_API_KEY`, `PHISHTANK_API_KEY` (não usada — PhishTank funciona sem chave via endpoint anônimo). Postgres do Lupa está na porta **5433** no host, não 5432 — havia um Postgres nativo do Windows já ocupando 5432 na máquina de dev.

## Modelo de domínio (6 tabelas)

`usuarios` · `links` (slug, status, score_final, composicao_score JSONB, erro_mensagem, analisado_em) · `hops` (por link, sequência, score_parcial, analise JSONB) · `analises` (log de eventos: clique_prosseguir/voltar/denunciar) · `alertas` · `denuncias` (sessao_anonima, motivo, descricao — **tabela existe mas não é usada, ver lacuna F**) · `cache_externo` (cache genérico por fonte+chave com TTL, usado por todas as integrações externas).

Fluxo: `POST /links` cria link com status `pendente` e enfileira job → worker segue a cadeia de redirecionamento (`redirects.ts`, sem executar JS, detecta redirect HTTP e `<meta refresh>`, máx. 15 hops) → para cada hop roda as 6 fontes (VT serializado por rate limit, as demais em paralelo) → agrega score pelo máximo entre hops → grava `composicao_score` → visitante acessa `/:slug` → backend redireciona para `/preview/:slug` no frontend, que faz polling até status sair de `pendente` e renderiza uma das 3 telas de fricção adaptativa.

## Algoritmo de scoring — estado real vs. documentado

O PTG (Quadro 3) declara pesos que somam 100: VT=30, Safe Browsing=20, urlscan=15, PhishTank/URLhaus=10, WHOIS/SSL=10, léxico BR=15. `backend/src/services/scoring.ts` (`SOURCE_MAX`) replica exatamente esses números — mas são só os valores usados para **exibição** (`score/max` na UI). Os limites **reais** de cada fonte, aplicados dentro de cada `services/*.ts`, são outros:

| Fonte | `SOURCE_MAX` (declarado/exibido) | Teto real no código da fonte | Constante |
|---|---|---|---|
| VirusTotal | 30 | **25** | `VT_SCORE_MAX` em `virusTotal.ts` |
| Safe Browsing | 20 | 20 | `GSB_SCORE_MAX` |
| urlscan.io | 15 | **20** | `URLSCAN_SCORE_MAX` em `urlscan.ts` |
| PhishTank/URLhaus | 10 | **15** | `SCORE_MAX` em `phishTankUrlhaus.ts` |
| WHOIS/SSL | 10 | 10 | `WHOIS_SCORE_MAX` |
| Léxico BR | 15 | 15 | `Math.min(15, raw)` em `lexicalBR.ts` |

Soma real dos tetos = 105, não 100. O `score_final` nunca ultrapassa 100 porque `processor.ts` faz `Math.min(100, soma)`, e o schema do banco tem `CHECK (score_final BETWEEN 0 AND 100)` — então não quebra nada visivelmente, mas a barra "score/max" exibida na `LinkDetailPage`/`PreviewPage` mente sobre o teto real de urlscan e PhishTank/URLhaus (mostra um teto menor do que a fonte pode de fato contribuir) e subestima o de VirusTotal. Ver lacuna A.

Tiers: `baixo` (<50) · `alto` (50–79) · `crítico` (≥80) — bate com o PTG.

## Modelo de ameaças BR (`lexicalBR.ts`)

100% local, sem chamada de rede, score 0–15. Quatro sinais: (1) impersonação de marca — 30 marcas BR mapeadas com domínios oficiais e normalização de typosquatting (`1`→`i`, `0`→`o` etc.), +5pts; (2) até 3 palavras de risco PT-BR (lista de ~25 termos, +2pts cada); (3) TLD suspeito (+1 a +3); (4) padrões estruturais — hífens excessivos, hostname longo, IP como host. O PTG pede "pelo menos 30 marcas mapeadas" (critério de avaliação, seção 3.6) — **as 30 marcas batem exatamente com a meta mínima**, sem folga.

## Fricção adaptativa (frontend — `PreviewPage.tsx`)

Implementa as 3 telas do PTG (Figuras 4/5/6): `LowRiskScreen` (score baixo, screenshot do urlscan, prosseguir direto), `HighRiskScreen` (score alto, countdown de 5s antes do botão "Prosseguir mesmo assim" habilitar — equivalente funcional ao delay descrito no PTG), `CriticalRiskScreen` (score crítico, sem botão de prosseguir, só voltar/reportar). Screenshot vem do `urlscan.io` (campo `screenshotUrl` do search result, sem chamada extra).

## Pipeline de dataset (`lupa_pipeline/`)

Pipeline Python separado (venv própria) que coleta URLs de fontes públicas, aplica filtro BR + filtro de qualidade, e escreve numa planilha Excel "mestra" (`Lupa-BR_Anotacao_v2_mestra.xlsx`) com abas: `base` (dados coletados), `anotador_1`/`anotador_2_import` (anotação manual dupla para kappa de Cohen), `consolidado`. Existe uma segunda planilha, `Lupa-BR_Espelho_Revisor_v2.xlsx`, para o segundo anotador trabalhar numa cópia isolada.

**Estado atual da coleta** (verificado nos arquivos, não documentado em nenhum lugar do repo):
- `base` da mestra principal: **484 URLs** coletadas (target configurado: 2000 maliciosas + 150 benignas = 2150 — ou seja, ~22% do caminho).
- `anotador_2_import`/`base_import` no espelho do revisor: **vazios** (2 linhas = só header) — a segunda planilha nunca foi sincronizada com os dados reais da `base`. A dupla anotação para calcular kappa de Cohen não começou de fato.
- Existe um pipeline alternativo não integrado ainda: `fetch_phishdb.py` (busca no feed `mitchellkrogza/Phishing.Database` do GitHub, ~800K URLs, sem chave) gerou `phishdb_mestra.xlsx` com **1387 URLs** BR de qualidade filtrada — bem mais produtivo que o pipeline principal (URLScan.io como fonte tem rate limit apertado no free tier). Esse arquivo é uma cópia separada da mestra, ainda não mesclado na mestra oficial.
- `URLHAUS_ENABLED = False` no `config.py` — URLhaus foi desabilitado como *fonte de coleta do dataset* porque é majoritariamente malware/botnet, não phishing direcionado ("taxa de qualidade para o TG: 0%", comentário no código). Isso é diferente de URLhaus como *fonte de threat intel em runtime* — essa continua ativa em `phishTankUrlhaus.ts` e é consultada normalmente na análise de cada link.
- `dataset/` (as CSVs versionadas... exceto que não estão — ver `.gitignore`/`git status`) contém a saída de `backend/scripts/collect-dataset.ts` (Marco 10): esse script lê a `base` exportada em CSV e submete cada URL para a própria API do Lupa rodando localmente, coletando o score real que o sistema deu. **A rodada mais recente tem só 47 URLs avaliadas (40 benignas, 7 maliciosas)** — não é o dataset final, é uma amostra de teste pequena e desbalanceada, muito aquém dos 300/300 do PTG e desatualizada frente às 484 (ou 1387) URLs já coletadas na mestra.

## Progresso vs. cronograma do PTG (16 semanas)

Histórico de commits mapeia limpo em "Marcos" (mensagens de commit literalmente dizem "Marco N"):

| Marco | Entrega | Status |
|---|---|---|
| 0 | Estrutura do monorepo, Docker validado, chaves de API | ✅ |
| 1 | Esqueleto API + banco (schema 6 tabelas) | ✅ |
| 2 | Fila BullMQ dummy + logging (pino) | ✅ |
| 3 | Análise por hop com `followRedirects` | ✅ |
| 4 | Integração VirusTotal (cache + rate limit) | ✅ |
| 5 | Safe Browsing, urlscan, PhishTank/URLhaus, WHOIS | ✅ |
| 6 | Análise léxica brasileira (0–15 pts) | ✅ |
| 7 | Algoritmo de scoring agregado + endpoint de consulta | ✅ |
| 8 | Frontend React + auth JWT | ✅ |
| 9 | Fricção adaptativa (3 telas de preview) | ✅ |
| 10 | Coleta/avaliação do Lupa-BR Dataset | 🟡 parcial — infra pronta (`collect-dataset.ts`), mas dataset real ainda pequeno (484 na mestra, 47 avaliadas) |
| 11 | Experimento comparativo BR vs. sem-BR | ❌ não iniciado — não existe nem flag para desligar `lexicalBR.ts` |
| 12 | Empacotamento e publicação do dataset (Zenodo/DOI/CC-BY) | ❌ não iniciado |
| 13–16 | Capítulos de implementação/resultados, conclusão, defesa | ❌ não iniciado (fora do escopo de código) |

Ou seja: a **plataforma está funcionalmente completa e testada** (Marcos 0–9), mas a **validação científica da hipótese central do TG (Marco 11) não existe ainda** — é o maior gap em relação ao que a banca vai cobrar.

## Lacunas identificadas

Agrupadas por tipo, para decidirmos prioridade juntos.

### A. Inconsistência nos pesos do score (bug de baixo risco, alta visibilidade)
Ver tabela na seção "Algoritmo de scoring" acima. `SOURCE_MAX` em `scoring.ts` não bate com os tetos reais em `virusTotal.ts`, `urlscan.ts` e `phishTankUrlhaus.ts`. Fácil de corrigir (escolher um dos dois conjuntos de números e propagar), mas se a banca comparar o Quadro 3 do PTG com o código-fonte durante a defesa, a discrepância aparece na hora.

### B. Validação experimental da hipótese — não existe (crítico para o TG)
O PTG promete: (1) comparação com/sem features BR sobre 4 conjuntos de 300 URLs cada (maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais — 1200 URLs no total); (2) ganho de acurácia ≥8pp; (3) FP em benignas BR <5%, aumento de FP com features BR ligadas ≤2pp. Hoje: não há flag para desativar `lexicalBR.ts` no pipeline de análise, não há coleta de URLs internacionais (nem maliciosas nem benignas), e a amostra avaliada (47 URLs, 40/7) é pequena e desbalanceada demais para qualquer conclusão estatística. Isso é o núcleo da "hipótese" do capítulo 1.2 do PTG e é o que falta construir.

### C. `docs/` vazio
O README promete que `docs/` guarda "documentação do modelo de ameaças e decisões do projeto" — está vazio. `DECISIONS.md` cobre parte disso (decisões técnicas), mas o modelo de ameaças em si só existe no PDF do PTG (fora do repo) e espalhado nos comentários de `lexicalBR.ts`/`quality.py`. Não há JSON Schema do dataset, nem README do dataset, nem instruções de citação — todos prometidos na seção 3.4 do PTG.

### D. Dataset: schema de anotação incompleto frente ao Quadro 5 do PTG
O Quadro 5 pede: `url, label, tipo_golpe, marca_impersonada, vetor_distribuicao, fonte_coleta, data_observacao, idioma_conteudo, tld, features_lexicas`. O CSV real gerado por `collect-dataset.ts` tem: `pipeline_id, url, ground_truth, source, domain, tld, url_length, subdomain_count, has_ip_in_url, encoding_obfuscation, ssl_valid_capture, redirect_chain_capture, url_alive_at_capture, discovery_date, slug, status, score_final, tier, total_hops, score_*, erro, coletado_em`. Faltam especificamente: `tipo_golpe`, `marca_impersonada`, `vetor_distribuicao`, `idioma_conteudo` — os campos que dão "profundidade contextual brasileira" ao dataset (diferencial alegado sobre o Piracema no PTG). Podem estar cobertos na planilha de anotação manual (`anotador_1` tem 25 colunas, não inspecionei o conteúdo célula a célula), mas não chegam ao CSV final exportado.

### E. Dataset não publicado
Sem Zenodo, sem DOI, sem licença CC-BY em arquivo, sem script de validação de schema — tudo isso é entregável explícito da seção 3.4/Resultados Esperados do PTG e ainda não existe.

### F. Funcionalidade divergente: tabela `denuncias` não é usada
O schema tem uma tabela dedicada `denuncias` (sessao_anonima, motivo, descricao) pensada para denúncias estruturadas de links suspeitos. Mas o botão "Reportar" da `PreviewPage` chama `POST /links/:slug/event` com `tipo=clique_denunciar`, que grava em `analises` (só um log de evento, sem motivo/descrição) — a tabela `denuncias` está morta no código atual.

### G. Criação anônima de link é suportada no backend mas não exposta no frontend
`POST /links` aceita `optionalAuth` (usuário anônimo pode criar link, `usuario_id` fica null), mas a única forma de chegar em `DashboardPage` (onde fica o formulário de criação) é logado — `App.tsx` não tem nenhuma rota pública de criação. Se o produto quer permitir "encurtar sem cadastro" (como Bitly/TinyURL fazem), falta a tela; se não quer, a lógica `optionalAuth`/`usuario_id` nullable no backend é código morto.

### H. Meta de desempenho (P95 ≤ 8s) provavelmente inatingível como está
VirusTotal free tier é limitado a 4 req/min e o rate limit é **serializado globalmente no processo do worker** (`lastVtRequestAt` é uma variável de módulo, não por link). Cada hop novo (sem cache) já leva ≥5s de espera fixa pós-submissão dentro de `analyzeWithVirusTotal`, mais o rate limit de 15s entre requests — um link com 2+ hops facilmente estoura os 8 segundos prometidos no critério de avaliação (seção 3.6). Vale medir e, se necessário, revisar a meta no texto do TG ou paralelizar/cachear mais agressivamente.

### I. Segredos de dev expostos como default
`env.ts` tem fallback `jwtSecret: process.env.JWT_SECRET ?? 'lupa-dev-secret-change-in-production'` — inofensivo em ambiente local isolado, mas se o projeto for exposto publicamente (demo para a banca acessível pela internet, por exemplo) isso precisa de um secret real via env var.

### J. Cobertura de testes
11 arquivos de teste no backend (services + worker + slug + health), mas nada para: `routes/auth.ts`, `middleware/requireAuth.ts`, `services/hops.ts` (persistência), `worker/reanalysis.ts` (scheduler). Frontend não tem nenhum framework de teste configurado (`frontend/package.json` não tem script `test`).

### K. Docker cobre só infraestrutura
`docker-compose.yml` sobe Postgres+Redis; API, worker e frontend rodam via `npm run dev:*` fora de container. Coerente com o estágio atual (dev local), mas se a demonstração para a banca precisar rodar "com um comando", falta Dockerfile de app.

## Decisões em aberto — para conversarmos

Dado o que foi levantado, os pontos que mais valem uma decisão explícita antes de continuar:

1. **Prioridade #1 provável: Marco 11 (validação experimental).** É a lacuna que ataca a hipótese central do TG. Decidir: como coletar URLs internacionais (maliciosas + benignas) já que o pipeline hoje só busca BR; como implementar o toggle "com/sem features BR" no algoritmo de scoring para rodar o experimento comparativo.
2. **Consolidar a coleta do dataset**: mesclar `phishdb_mestra.xlsx` (1387 URLs, fonte mais produtiva) na mestra oficial, decidir se `URLScan.io` como fonte principal vale a pena manter dado o rate limit, e destravar a segunda rodada de anotação (`Espelho_Revisor` está vazio).
3. **Corrigir a inconsistência de pesos (lacuna A)** — mudança pequena e mecânica, só decidir qual conjunto de números é a fonte da verdade.
4. **Escopo do produto**: decidir se criação anônima de link é uma feature real (e então construir a tela) ou se deve ser removida do backend para não ter código morto (lacuna G), e o mesmo para `denuncias` (lacuna F).
5. **O que documentar em `docs/`** antes da entrega — pelo menos o modelo de ameaças e o schema do dataset, já que são citados no README mas não existem no repo.

Nenhuma dessas ações foi tomada ainda — este arquivo é só o levantamento. Qual você quer atacar primeiro?
