# Lupa

Encurtador de URLs com análise multifatorial de segurança **por hop**: cada salto da cadeia de redirecionamento é analisado individualmente, e não só o destino final. O sistema usa um modelo de ameaças adaptado ao ecossistema brasileiro de fraude digital (Pix, gov.br falso, bancos e fintechs nacionais).

Trabalho de Graduação de **Luiz Gustavo Trindade Neves**, curso de Tecnologia em Análise e Desenvolvimento de Sistemas, Faculdade de Tecnologia de Indaiatuba (Dr. Archimedes Lammoglia), sob orientação do Prof. Marlon Palata Fanger Rodrigues.

- **Texto do TG:** [`docs/TG_Lupa_rascunho_v4.pdf`](docs/TG_Lupa_rascunho_v4.pdf) (e `.docx`).
- **Dataset:** Lupa-BR Dataset, DOI [10.5281/zenodo.23650677](https://doi.org/10.5281/zenodo.23650677), CC BY 4.0. Os arquivos estão em [`lupa_pipeline/publicacao/lupa-br-dataset/`](lupa_pipeline/publicacao/lupa-br-dataset/).

## O que o sistema faz

```
POST /links  →  link "pendente" e análise enfileirada (BullMQ)
       │
       ▼
worker segue a cadeia de redirecionamento
(redirecionamento HTTP e <meta refresh>, sem executar JavaScript, até 15 hops)
       │
       ▼
cada hop é analisado por 6 fontes:
  VirusTotal · Google Safe Browsing · urlscan.io ·
  PhishTank/URLhaus (fonte composta) · WHOIS/SSL · léxico brasileiro (local)
       │
       ▼
score do hop = soma das fontes (tetos 25/20/20/15/10/15, saturada em 100)
             + piso por evidência definitiva (Safe Browsing ou PhishTank/URLhaus → 80; urlscan "malicious" → 50)
score do link = MAIOR score entre os hops ("a cadeia é tão segura quanto o elo mais fraco")
       │
       ▼
quem acessa /:slug vê a tela de preview, com fricção adaptativa:
  crítico (≥ 80): bloqueio sem botão de prosseguir
  alto (50–79): botão "Prosseguir mesmo assim" após 5 s
  baixo (< 50): informações e prosseguimento direto
```

Também há denúncia de links em qualquer nível de risco (com fila de revisão para administradores) e um dashboard do criador com o detalhe de cada fonte e de cada hop.

## Resultados (avaliação de 14 a 17/10/2026)

Foram 1.200 URLs em quatro grupos de 300 (maliciosas e benignas, brasileiras e internacionais), comparando o score **com e sem** o léxico brasileiro. Os detalhes estão no Capítulo III do TG.

| Métrica | Meta | Resultado |
|---|---|---|
| Falsos positivos em benignas BR | até 5% | 0,0% (IC 95% até 1,4%) |
| Ganho de detecção com o léxico (maliciosas BR) | ≥ 8 pp | 0,0 pp (hipótese não confirmada) |
| Detecção de maliciosas BR / internacionais | n/a | 7,7% / 21,1% (analisáveis) |
| Tempo de análise (P95) | até 8 s | 83 a 89 s (limites das APIs gratuitas) |
| Kappa de Cohen da anotação | ≥ 0,75 | 0,88 |
| SUS (9 participantes, por imagens das telas) | n/a | 85,8 |

## Estrutura do repositório

```
backend/            API REST (Express) e worker de análise (BullMQ), em TypeScript
frontend/           React 19 + Vite + Tailwind: login, dashboard, detalhe do link, preview e revisão de denúncias
lupa_pipeline/      Python: coleta das URLs, conjuntos do experimento, análise A/B, anotação/kappa e pacote do dataset
  experimento/      os 4 conjuntos de 300 URLs da avaliação (sorteio com seed 42)
  anotacao/         planilhas dos anotadores A e B, kappa e divergências
  resultados/       resultado_ab.md (saída da análise A/B)
  publicacao/       pacote do Lupa-BR Dataset publicado no Zenodo
dataset/            saídas brutas da avaliação (geradas localmente, não versionadas)
docs/               TG, PTG, roteiros, correções do orientador e notas de cada etapa
DECISIONS.md        histórico de decisões técnicas
docker-compose.yml  todos os serviços (banco, fila, API, worker, frontend e ferramentas)
```

## Como subir o sistema

Pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) rodando (no Windows, com WSL2). Não é preciso instalar Node nem Python: tudo roda em contêineres.

```bash
cp backend/.env.example backend/.env    # preencha JWT_SECRET e as chaves da tabela abaixo
docker compose up -d --build            # postgres, redis, migrate, api, worker e frontend
```

- **Aplicação:** http://localhost:5173
- **API:** http://localhost:3001 (saúde em `/health`)
- **Parar:** `docker compose down` (os dados ficam nos volumes)

| Variável em `backend/.env` | Onde obter |
|---|---|
| `JWT_SECRET` | qualquer texto aleatório longo |
| `VIRUSTOTAL_API_KEY` | [virustotal.com](https://www.virustotal.com/gui/join-us), depois a chave em *API key* |
| `GOOGLE_SAFE_BROWSING_API_KEY` | ativar a [Safe Browsing API](https://console.cloud.google.com/apis/library/safebrowsing.googleapis.com) num projeto do Google Cloud e criar uma credencial |
| `URLSCAN_API_KEY` | [urlscan.io](https://urlscan.io/user/signup), depois a chave no perfil |

PhishTank, URLhaus (feed público) e WHOIS não precisam de chave. No plano gratuito, o VirusTotal aceita 4 consultas por minuto e 500 por dia, por isso links novos com vários hops podem levar de 30 s a mais de 1 min para serem analisados.

Detalhes do Docker (portas, volumes, problemas conhecidos): [`docs/docker.md`](docs/docker.md).

### Testes

```bash
docker compose exec api npx jest                                                              # backend (Jest)
docker compose run --rm --entrypoint python pipeline -m unittest discover -s lupa_pipeline -t .   # pipeline (unittest)
```

## Como rodar a avaliação

O roteiro completo, com a retomada após o limite de cota, está em [`docs/avaliacao-runbook.md`](docs/avaliacao-runbook.md). Resumo:

```bash
# 1. Zerar o cache das fontes, para que todas as URLs sejam analisadas pelo mesmo código
docker exec lupa-postgres psql -U lupa -d lupa -c "TRUNCATE cache_externo;"

# 2. Avaliar os quatro grupos pela API (cada um grava CSV/JSON em dataset/)
docker compose run --rm collect --input ../lupa_pipeline/experimento/mal_br_300.csv
docker compose run --rm collect --input ../lupa_pipeline/experimento/ben_br_300.csv
docker compose run --rm collect --input ../lupa_pipeline/experimento/mal_intl_300.csv
docker compose run --rm collect --input ../lupa_pipeline/experimento/ben_intl_300.csv
#    Se parar pela cota do VirusTotal, repita o mesmo grupo com --resume depois das 21h (Brasília).

# 3. Análise A/B (com × sem léxico): detecção, falsos positivos, IC 95% de Wilson, McNemar e P95
docker compose run --rm pipeline lupa_pipeline.analyze_ab     # grava lupa_pipeline/resultados/resultado_ab.md

# 4. Kappa de Cohen entre os anotadores (planilhas em lupa_pipeline/anotacao/preenchidas/)
docker compose run --rm pipeline lupa_pipeline.kappa
```

Com as cotas gratuitas, a coleta das 1.200 URLs leva cerca de 4 a 5 dias. Uma nova execução **não reproduz exatamente** os números do TG, porque as URLs de phishing saem do ar e as fontes externas mudam com o tempo. Os resultados da coleta original (score de cada fonte, score com e sem léxico, tempo de análise) estão no Lupa-BR Dataset, nas colunas `lupa_*`.

Não altere o algoritmo de pontuação (pesos, pisos, teste de SSL) depois de iniciar uma coleta: isso misturaria versões nos dados.

## Licença

Código para uso acadêmico (Trabalho de Graduação). O Lupa-BR Dataset é distribuído sob CC BY 4.0.
