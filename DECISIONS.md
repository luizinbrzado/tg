# Decisões do projeto Lupa

> Histórico de decisões técnicas e de processo. Útil para retomar contexto entre sessões e para a banca entender o racional.

## 2026-06-25 — Marco 0

- **Monorepo** (`backend/`, `frontend/`, `dataset/`, `docs/`) em vez de repos separados.
  Razão: dev solo, banca avalia um único repositório, mudanças que tocam backend+frontend ficam atômicas. Sem ganho real de isolar times que não existem.
- **Gerenciador de pacotes: npm** (já vem com Node, sem setup extra).
- **npm workspaces** para compartilhar `node_modules` e ter um único `npm install` na raiz cobrindo `backend` e `frontend`.
- **Worker do BullMQ vive dentro de `backend/src/worker/`**, não como workspace próprio — compartilha clientes de DB/Redis e modelos com a API, evita duplicar dependências (decisão a confirmar no Marco 2).
- **Git local iniciado** (`git init`) em 2026-06-25. Repositório remoto no GitHub ainda não criado — pendente de criação manual pelo usuário (sem `gh` CLI autenticado nesta máquina).
- **Docker Desktop não estava instalado** na máquina de desenvolvimento. WSL2 também ausente. Instalação foi feita via `wsl --install` + `winget install Docker.DockerDesktop` (ambos exigiram elevação/UAC) + reboot.
- **Docker validado em 2026-06-29**: `docker compose up -d` sobe `lupa-postgres` (postgres:16-alpine) e `lupa-redis` (redis:7-alpine), ambos `healthy`; `pg_isready` e `redis-cli ping` confirmaram conexão. Critério de "pronto" do Marco 0 atingido.
- **Chaves de API obtidas**: VirusTotal, Google Safe Browsing e urlscan.io já estão configuradas. PhishTank com cadastro de novos usuários temporariamente fechado (problema recorrente do lado deles, não bloqueia o projeto) — plano B documentado: usar o feed público sem autenticação (`data.phishtank.com/data/online-valid.csv`) quando chegar a hora de implementar essa fonte (Marco 4/5) ou a coleta do dataset (Marco 10).

## 2026-06-29 — Marco 1

- **Split de `.env`**: o `.env` da raiz ficou só com as credenciais que o `docker-compose.yml` consome (Postgres). `backend/.env` (gitignored) passou a guardar `DATABASE_URL`, `REDIS_URL`, `PORT` e as chaves de API externas — é o que a aplicação Node carrega via `dotenv`. Separa claramente infra de app.
- **Conflito de porta 5432**: a máquina já tinha um serviço nativo do Windows (`postgresql-x64-16`) ocupando a porta 5432, anterior a este projeto. Em vez de tocar nesse serviço, o Postgres do Lupa no Docker foi remapeado para a porta **5433** no host (`docker-compose.yml`: `"5433:5432"`); internamente o container continua na 5432. `DATABASE_URL` em `backend/.env`/`.env.example` ajustada para `localhost:5433`.
- **Schema das 6 tabelas do MER** criado via `node-pg-migrate` (migration única `create-core-tables`). `links.usuario_id` é nullable (`ON DELETE SET NULL`) porque autenticação só chega no Marco 8 — por ora `POST /links` cria links sem dono. IDs em UUID (`gen_random_uuid()`, extensão `pgcrypto`). `status`/`papel`/`tipo` são `VARCHAR` validados na aplicação, não `ENUM` do Postgres (mais simples de evoluir).
- **Slug**: 8 caracteres via `nanoid` com alfabeto sem caracteres ambíguos (sem `0/O`, `1/I/l`), gerado em `backend/src/services/slug.ts`. Colisão de unique constraint tratada com retry (até 5 tentativas) em `createLink`.

## 2026-10-07 — Piso de score por evidência definitiva (alteração no algoritmo do Quadro 3)

- **O que mudou:** `scoring.ts` ganhou `applyEvidenceFloor`, aplicada por hop em `processor.ts`. Safe Browsing com ameaça ou PhishTank/URLhaus (verificado/online) → score mínimo 80 (crítico); urlscan `malicious` → mínimo 50 (alto). O score aditivo puro fica em `hop.analise.scoreAditivo` / `composicao_score.score_aditivo`, e os motivos em `escalonamento`.
- **Motivo:** teste com phishing real e ativo (`anahirschle.com.br/css/domains/eovlogin.php`) deu **48/100, "Risco Baixo"**, mesmo com Safe Browsing 20/20 e urlscan 20/20. A soma ponderada diluía vereditos de listas curadas (Safe Browsing vale ≤ 20 pts e nunca chegaria a "alto" sozinho), e phishing novo costuma ter poucas detecções no VirusTotal (5/30). Era um falso negativo que liberava o acesso sem atrito. Evidências e prints em [`docs/scoring-evidencia-definitiva.md`](docs/scoring-evidencia-definitiva.md).
- **Consequência para o Marco 11:** o experimento A/B deve medir o ganho do léxico BR sobre `score_aditivo`, não `score_final`, senão URLs listadas no Safe Browsing ficam críticas com ou sem léxico e mascaram o efeito.
- **A validar com o orientador:** a regra estende o Quadro 3 (soma ponderada pura); os pisos 80/50 são escolha de projeto.
- **Correções junto:** testes de `getTier` estavam desatualizados (esperavam limiares 40/85; o código usa 50/80) e foram corrigidos.

## 2026-10-07 — Tetos exibidos por fonte alinhados aos tetos reais (lacuna A)

- **O que mudou:** `SOURCE_MAX` em `scoring.ts` passou de VT=30 / urlscan=15 / PhishTank-URLhaus=10 para **VT=25 / urlscan=20 / PhishTank-URLhaus=15** (GSB=20, WHOIS=10 e léxico=15 já batiam). Cada serviço agora exporta o seu teto (`VT_SCORE_MAX`, `URLSCAN_SCORE_MAX`, `PHISH_URLHAUS_SCORE_MAX`, `LEXICAL_SCORE_MAX`...) e um teste (`SOURCE_MAX` em `scoring.test.ts`) falha se os dois voltarem a divergir.
- **Motivo:** a interface mostrava "20/15" no urlscan e "5/30" no VirusTotal, ou seja, uma barra estourada e outra subestimada, porque o `max` exibido (vindo do `SOURCE_MAX`) não era o limite que a fonte realmente aplica. A tela mentia sobre o peso de cada fonte — evidente no print de `docs/scoring-evidencia-definitiva.md`.
- **Consequência:** a soma dos tetos reais é **105**, não 100 (o `score_parcial` continua saturado em 100). O Quadro 3 do PTG (VT=30, urlscan=15, listas=10, soma 100) passa a divergir do código por decisão consciente: o código reflete o que é efetivamente aplicado.
- **A validar com o orientador:** atualizar o Quadro 3 para os tetos reais (e explicar a saturação em 100), ou recalibrar as fontes para somar 100 — o que mudaria scores e exigiria reavaliar o dataset.
- **Links antigos:** o `max` fica gravado em `composicao_score`; links já analisados mostram os tetos antigos até serem reanalisados.

## 2026-10-07 — Denúncias estruturadas e responsáveis (fecha a lacuna F)

- **O que mudou:** denúncia deixa de ser um evento em `analises` (só no tier crítico) e passa a ser um registro na tabela `denuncias`, disponível em **qualquer tier**: `POST /links/:slug/report` com motivo (lista fechada, = `tipo_golpe` do Quadro 5), vetor (= `vetor_distribuicao`) e descrição opcional de até 500 caracteres. `clique_denunciar` foi removido de `/event`.
- **Motivo:** o caso mais valioso é o falso negativo (link malicioso com score baixo), justamente onde o botão não existia. A denúncia antiga não tinha motivo, não tinha proteção contra abuso, ninguém a revisava e erros de rede eram engolidos mostrando "registrada".
- **Responsabilidade:** sessão anônima = HMAC-SHA256(segredo, IP|user-agent|dia), sem IP em texto (LGPD); índice único (link, sessão) + limite de 10/h por IP no Redis (falha aberta); descrição sanitizada. A denúncia **não altera o score** (evita ataque de reputação): só aciona revisão humana; ≥ 3 sessões distintas marcam o link "em revisão". Só denúncias **confirmadas** por admin entram no dataset (`scripts/export-denuncias.ts`, `source = denuncia_usuario`).
- **UI:** painel de denúncia no preview (motivo obrigatório, vetor e detalhes opcionais, texto explicando o destino, erro visível, foco/Esc), e tela `/admin/denuncias` (somente admin; URL sempre não clicável).
- **Limites e riscos:** ver `docs/denuncias-responsabilidade.md` (NAT/CGNAT, limiar 3 não calibrado, revisor único, texto livre não filtrado). Migration `1783000000000_denuncias-revisao`.
