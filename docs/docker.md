# Lupa em Docker

Decisão de 08/10/2026: **tudo roda em containers**; nada precisa rodar por fora do Docker (o item estava em stand-by desde 07/10).
Cumpre a promessa de "Containerização: Docker e Docker Compose para reprodutibilidade do ambiente" (PTG, seção 3.1), que antes valia só para
o banco e o Redis.

## 1. Como usar
```bash
# 1) Segredos: copie backend/.env.example para backend/.env e preencha as chaves (VirusTotal, Safe Browsing, urlscan)
# 2) Subir tudo (primeira vez constrói as imagens)
docker compose up -d --build

# Aplicação:        http://localhost:5173      (frontend; nginx faz o proxy de /api para a API)
# API direta:       http://localhost:3001      (links curtos: http://localhost:3001/<slug>)
# Parar:            docker compose down        (os dados ficam nos volumes)
```
`DATABASE_URL` e `REDIS_URL` do `backend/.env` são **sobrescritos** pelo compose para apontar para os serviços (`postgres`, `redis`).
O `.env` com as chaves **não entra nas imagens** (`.dockerignore`); é lido em tempo de execução.

## 2. Serviços
| Serviço | Imagem | Papel |
|---|---|---|
| `postgres`, `redis` | oficiais (alpine) | banco e fila; dados em volumes |
| `migrate` | `lupa-backend` | aplica as migrations e termina; os demais esperam o término com sucesso |
| `api` | `lupa-backend` | API REST (porta 3001 no host; healthcheck em `/health`) |
| `worker` | `lupa-backend` | análise por hop (BullMQ), reanálise agendada |
| `frontend` | `lupa-frontend` | build do Vite servido pelo nginx (porta 5173) |
| `pipeline` *(perfil `tools`)* | `lupa-pipeline` | coleta e anotação do dataset (Python) |
| `collect` *(perfil `tools`)* | `lupa-backend` | avaliação do dataset contra a API (`collect-dataset.ts`) |

Todos os serviços de longa duração têm `restart: unless-stopped`: **voltam sozinhos quando o Docker Desktop reinicia**. O Docker Desktop
inicia no login do Windows, então o Lupa sobe sem comando manual.

## 3. Ferramentas (não sobem com `up`)
```bash
# Coleta do dataset (código e saídas ficam no repositório, via volume)
docker compose run --rm pipeline lupa_pipeline.fetch_independent --target 500
docker compose run --rm pipeline lupa_pipeline.fetch_benign_br --hard 75 --popular 80
docker compose run --rm pipeline lupa_pipeline.enrich_content lupa_pipeline/indep_br_export.csv

# Avaliar o dataset contra a API (gera CSVs em ./dataset)
docker compose run --rm collect --input ../lupa_pipeline/base_export_consolidado.csv
```
Testes dentro dos containers:
```bash
docker compose exec api npx jest                                                       # backend
docker compose run --rm --entrypoint python pipeline -m unittest lupa_pipeline.test_content   # pipeline
```

## 4. Validação (08/10/2026)
- `docker compose up -d --build`: todos os serviços saudáveis; `migrate` termina com código 0.
- Fluxo completo pelo nginx: criação de link → análise pelo worker (25 s) → link curto redireciona (302) para `/preview/<slug>`.
- Rota do React (`/dashboard`) devolve o `index.html` (fallback de SPA).
- **93 testes do backend (14 suítes)** e **13 do pipeline** passam **dentro dos containers**.
- `collect` lê os CSVs montados e reconhece as 150 benignas novas.

## 5. Defeito encontrado ao containerizar (corrigido)
Atrás do nginx, a API enxergava o IP do gateway do Docker (`172.19.0.1`) como se fosse o de **todos** os usuários. Isso quebraria o limite de
denúncias por IP e o hash de sessão (todos virariam a mesma sessão, e a segunda denúncia de qualquer pessoa seria rejeitada como "duplicada").
- **Correção:** variável `TRUST_PROXY=1` (confiar em 1 salto) e `app.set('trust proxy', ...)`.
- **Segunda falha, minha:** a conversão da variável para número ficou com uma regex errada (`/^d+$/`), então `"1"` chegava como texto, e para o Express
  `"1"` é um **nome de proxy**, não um número de saltos. Detectado ao testar com IPs diferentes (todos caíam na mesma sessão). Corrigido, com
  teste (`tests/env.test.ts`).
- **Verificação final:** 3 IPs distintos → 3 sessões; o mesmo IP repetido → "duplicada"; o Redis registra os IPs reais.

## 5b. Segundo defeito: nginx guardava o IP antigo da API (502 Bad Gateway)
- **Sintoma (09/10/2026):** a tela de login mostrava "HTTP 502" ao entrar ou criar conta, com a API saudável quando acessada direto.
- **Causa:** o `proxy_pass http://api:3000/` do nginx resolve o nome `api` **uma única vez, ao iniciar**. Quando a API foi recriada
  (reconstruída para corrigir o `trust proxy`), ela ganhou outro IP e o nginx continuou usando o antigo → `connect() failed (111:
  Connection refused)`. O mesmo ocorreria a cada reinício ou queda da API.
- **Por que não apareceu nos meus testes:** os testes pelo nginx foram feitos **antes** de recriar a API; depois dela, testei só a porta direta.
- **Correção:** `resolver 127.0.0.11 valid=10s` (DNS interno do Docker) e o destino em **variável** (`set $api_upstream` + `rewrite` do prefixo
  `/api`), o que obriga o nginx a resolver o nome de novo a cada 10 s.
- **Validação:** com o IP da API trocado de verdade (`172.19.0.5 → 172.19.0.7`, forçado ocupando o endereço antigo com outro container), o
  nginx respondeu 200 sem ser reiniciado. Uma recriação comum não serve de teste (o IP voltou a ser o mesmo).

## 6. Limites (para o TG)
- **Confiança no cabeçalho `X-Forwarded-For`:** com `TRUST_PROXY=1`, quem acessa a API **diretamente** (porta 3001, sem passar pelo nginx) pode forjar o
  cabeçalho e burlar o limite por IP. Para uma demonstração local é aceitável; em produção, publicar só o nginx e deixar a API na rede interna.
- **Imagens executam TypeScript com `tsx`** (como no desenvolvimento), sem etapa de compilação; simples e reprodutível, menos enxuto que um build `tsc`.
- **O sistema não tem TLS**: nginx em HTTP. Adequado para o escopo do TG, não para internet aberta.
- **Segredos padrão:** o `JWT_SECRET` e o segredo das denúncias têm valores de desenvolvimento se não forem definidos no `.env`.
- O Docker Desktop precisa estar em execução; se for encerrado, o Lupa para.
