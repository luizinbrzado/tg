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
