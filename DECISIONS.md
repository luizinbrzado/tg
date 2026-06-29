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
- **Chaves de API obtidas**: VirusTotal, Google Safe Browsing e urlscan.io já estão no `.env`. PhishTank com cadastro de novos usuários temporariamente fechado (problema recorrente do lado deles, não bloqueia o projeto) — plano B documentado: usar o feed público sem autenticação (`data.phishtank.com/data/online-valid.csv`) quando chegar a hora de implementar essa fonte (Marco 4/5) ou a coleta do dataset (Marco 10).
