# Lupa

Encurtador de URLs com análise multifatorial de segurança **por hop** — cada salto da cadeia de redirecionamento é analisado individualmente, não só o destino final — e um modelo de ameaças calibrado para o ecossistema brasileiro de fraude digital (Pix, gov.br falso, bancos/fintechs nacionais, WhatsApp como vetor de distribuição).

Trabalho de Graduação de **Luiz Gustavo Trindade Neves**, curso de Tecnologia em Análise e Desenvolvimento de Sistemas, FATEC Indaiatuba (Dr. Archimedes Lamoglia), orientação do Prof. Marlon Palata Fanger Rodrigues.

## Por que existe

Encurtadores de URL tradicionais (Bitly, TinyURL) escondem o destino sem avaliar risco. Ferramentas de threat intelligence genéricas (VirusTotal, Safe Browsing) são majoritariamente treinadas/calibradas em ameaças anglófonas e não reconhecem bem o vocabulário, as marcas e os padrões de golpe específicos do Brasil. O Lupa tenta preencher essa lacuna combinando várias fontes de threat intel com um modelo léxico próprio para PT-BR, e expõe o risco ao usuário de forma proporcional — sem fricção desnecessária em casos de baixo risco, mas bloqueando o que é claramente malicioso.

**Hipótese central (a provar):** features léxicas brasileiras produzem ganho de acurácia ≥ 8 pontos percentuais na detecção de URLs maliciosas brasileiras (comparado a um modelo só com features anglófonas), mantendo falsos positivos em URLs benignas BR abaixo de 5%. Essa validação experimental é o maior gap em aberto do projeto hoje — ver [Estado do projeto](#estado-do-projeto).

## Contribuição central

1. **Score por hop, agregado pelo máximo** — "a cadeia é tão segura quanto o elo mais fraco", não uma média que dilui um redirecionamento malicioso escondido no meio do caminho.
2. **Modelo de ameaças brasileiro** — vocabulário PT-BR de risco, ~30 marcas nacionais mapeadas (bancos, fintechs, órgãos de governo) com detecção de typosquatting, TLDs de risco.
3. **Fricção adaptativa em 3 níveis** — bloqueio automático (crítico), fricção visual com delay (alto), divulgação informada sem atrito (baixo), baseado em Thaler & Sunstein (*Nudge*) e Saka et al. (CHI 2025).
4. **Lupa-BR Dataset** — dataset público de URLs maliciosas/benignas brasileiras anotadas, a ser publicado no Zenodo (DOI, CC-BY 4.0) como subproduto do trabalho.

## Como funciona

```
POST /links  →  status "pendente", job enfileirado (BullMQ)
       │
       ▼
worker segue a cadeia de redirecionamento
(HTTP redirect + <meta refresh>, sem executar JS, máx. 15 hops)
       │
       ▼
cada hop passa por 6 fontes de análise:
  VirusTotal · Google Safe Browsing · urlscan.io ·
  PhishTank + URLhaus · WHOIS/SSL · Léxico BR (local, sem rede)
       │
       ▼
score do link = MÁXIMO entre os scores de todos os hops
       │
       ▼
visitante acessa /:slug → redireciona para /preview/:slug
frontend faz polling até sair de "pendente" e mostra
uma das 3 telas de fricção adaptativa (baixo/alto/crítico risco)
```

Tiers de risco: **baixo** (score < 50) · **alto** (50–79) · **crítico** (≥ 80).

O modelo léxico brasileiro (`lexicalBR.ts`) roda 100% local, sem chamada de rede: detecta impersonação de marca (com normalização de typosquatting, ex. `1`→`i`), palavras de risco em PT-BR (pix, boleto, cpf, fgts...), TLDs suspeitos e padrões estruturais (hostname longo, IP como host, excesso de hífens).

## Estrutura do repositório

```
backend/          API REST (Express) + worker de análise (BullMQ) — TypeScript
frontend/         React 19 + Vite + Tailwind — dashboard, detalhe de link, tela de preview
dataset/          Saídas do script de avaliação do dataset (gerado localmente, não versionado)
lupa_pipeline/    Pipeline Python de coleta/anotação do Lupa-BR Dataset (venv própria)
docker-compose.yml   Postgres 16 + Redis 7 (infraestrutura — app roda via npm, não containerizada)
DECISIONS.md      Histórico de decisões técnicas por marco do TG
PROGRESS.md       Registro cronológico do progresso, para acompanhamento com o orientador
```

## Stack técnica

- **Backend**: Node.js + Express 4 + TypeScript, `tsx`, `node-pg-migrate`, Jest, ESLint/Prettier.
- **Frontend**: React 19, TypeScript, Vite 8, Tailwind CSS 4, React Router 7.
- **Banco**: PostgreSQL 16 (JSONB para dados semiestruturados).
- **Fila**: Redis 7 + BullMQ.
- **Auth**: JWT + bcrypt.
- **Pipeline de dataset**: Python 3.x (venv em `lupa_pipeline/.venv`) — `requests`, `beautifulsoup4`, `tldextract`, `openpyxl`.
- **Fontes de threat intelligence**: VirusTotal v3, Google Safe Browsing v4, urlscan.io, PhishTank, URLhaus, WHOIS (`whoiser`) + verificação SSL.

## Setup local

### Pré-requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e rodando (no Windows, com backend WSL2 habilitado — se `wsl --status` falhar, rode `wsl --install` ou habilite as features "Subsistema do Windows para Linux" e "Plataforma de Máquina Virtual" e reinicie).
- Node.js 20+ e npm (só para o modo sem Docker).
- Python 3.x — **só necessário** se for mexer no `lupa_pipeline/` (coleta do dataset); não é usado para rodar a plataforma.

### Com Docker (recomendado: nada roda fora dos containers)
```bash
cp backend/.env.example backend/.env     # preencha JWT_SECRET e as chaves de API (tabela abaixo)
docker compose up -d --build             # banco, Redis, migrations, API, worker e frontend
```
Aplicação em `http://localhost:5173`; API em `http://localhost:3001`. Os serviços reiniciam sozinhos com o Docker Desktop.
Ferramentas do dataset (`docker compose run --rm pipeline ...`, `collect`) e detalhes: [`docs/docker.md`](docs/docker.md).

### Sem Docker (apenas para desenvolvimento do código)
Passo a passo

```bash
# 1. Infraestrutura — Postgres (porta 5433 no host) + Redis (6379)
docker compose up -d

# 2. Dependências (workspaces: backend + frontend)
npm install

# 3. Variáveis de ambiente do backend
cp backend/.env.example backend/.env
# preencha: JWT_SECRET (qualquer string aleatória) e as chaves de API abaixo
```

Preencha `backend/.env` com suas próprias chaves — PhishTank, URLhaus e WHOIS não exigem chave:

| Variável | Onde obter |
|---|---|
| `VIRUSTOTAL_API_KEY` | [virustotal.com/gui/join-us](https://www.virustotal.com/gui/join-us) → chave em [virustotal.com/gui/my-apikey](https://www.virustotal.com/gui/my-apikey) |
| `GOOGLE_SAFE_BROWSING_API_KEY` | Ativar a [Safe Browsing API](https://console.cloud.google.com/apis/library/safebrowsing.googleapis.com) num projeto do Google Cloud, gerar credencial em [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) |
| `URLSCAN_API_KEY` | [urlscan.io/user/signup](https://urlscan.io/user/signup) → chave no [perfil](https://urlscan.io/user/profile/) |

```bash
# 4. Aplicar migrations (schema com 6 tabelas)
npm run migrate --workspace=backend

# 5. Subir os serviços (3 processos separados)
npm run dev:backend                      # API em :3000
npm run dev:worker --workspace=backend   # worker BullMQ
npm run dev:frontend                     # Vite dev server em :5173
```

Acesse o frontend em `http://localhost:5173`.

**Nota sobre rate limits**: o free tier do VirusTotal é limitado a 4 req/min e 500 req/dia — links com vários hops podem demorar para analisar completamente, e coletas em lote (dataset) esgotam a quota rápido.

## Estado do projeto

A **plataforma está funcionalmente completa** (encurtamento, análise por hop com as 6 fontes, modelo léxico BR, fricção adaptativa, dashboard/auth). O que falta é majoritariamente o lado científico do TG:

- ✅ Marcos 0–9 (infraestrutura, API, integrações, scoring, frontend, fricção adaptativa)
- 🟡 Marco 10 — coleta do dataset (1.890 URLs BR coletadas; avaliação via API ainda não rodou na base completa)
- 🟡 Marco 11 — **experimento comparativo com/sem features BR (a hipótese central do TG)**: infraestrutura pronta, coleta de dados interrompida pela quota do VirusTotal
- ❌ Marco 12 — publicação do dataset (Zenodo/DOI/CC-BY)
- ❌ Marcos 13–16 — capítulos de texto e defesa (fora do escopo de código)

Detalhes de cada marco, decisões técnicas e lacunas conhecidas: ver [`DECISIONS.md`](DECISIONS.md) e [`PROGRESS.md`](PROGRESS.md).

## Licença

Uso acadêmico — Trabalho de Graduação em desenvolvimento. O Lupa-BR Dataset será publicado sob CC-BY 4.0 quando concluído.
