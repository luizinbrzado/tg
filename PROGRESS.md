# PROGRESS.md — Lupa

Registro cronológico do que foi feito no projeto, para referência com o tutor e para rastrear o que ainda falta antes da defesa.

Última atualização: 2026-10-07

---

## Fase 1 — Plataforma (29–30 jun 2026)

### Marco 0 — Estrutura inicial
- Monorepo criado: `backend/` + `frontend/` com npm workspaces
- Docker Compose com Postgres 16 (porta 5433) + Redis 7
- Chaves de API configuradas (VirusTotal, Google Safe Browsing, URLScan)

### Marco 1 — API e banco
- API REST com Express + TypeScript
- Schema com 6 tabelas: `usuarios`, `links`, `hops`, `analises`, `alertas`, `denuncias`, `cache_externo`
- 5 migrations com node-pg-migrate

### Marco 2 — Fila de análise
- Worker BullMQ com concorrência 2 e backoff exponencial (3 tentativas)
- Logging estruturado com Pino

### Marco 3 — Análise por hop
- `redirects.ts` segue a cadeia de redirecionamento (até 15 hops)
- Detecta HTTP redirect e `<meta refresh>`
- Cada hop analisado individualmente (não só o destino final)

### Marco 4 — VirusTotal
- Integração VirusTotal v3
- Cache de resultados no Postgres (`cache_externo`)
- Rate limiting respeitando free tier (4 req/min)

### Marco 5 — Integrações de threat intelligence
- Google Safe Browsing v4
- urlscan.io (busca + screenshot)
- PhishTank (endpoint anônimo)
- URLhaus
- WHOIS via `whoiser` + verificação SSL + país de hospedagem

### Marco 6 — Análise léxica brasileira
- `lexicalBR.ts`: score 0–15, 100% local, sem chamada de rede
- 30 marcas BR mapeadas com domínios oficiais e normalização de typosquatting (`1→i`, `0→o` etc.)
- ~25 palavras de risco PT-BR (pix, boleto, cpf, fgts, pedagio…)
- TLDs suspeitos com peso variável
- Padrões estruturais: hífens excessivos, hostname longo, IP como host

### Marco 7 — Scoring agregado
- Agregação pelo **máximo** entre hops (princípio do elo mais fraco)
- Pesos alinhados com Quadro 3 do PTG: VT=30, GSB=20, urlscan=15, listas=10, léxico BR=15, WHOIS/SSL=10
- Tiers: `baixo` (<50) · `alto` (50–79) · `crítico` (≥80)

### Marco 8 — Frontend
- React 19 + Vite 8 + Tailwind CSS 4 + React Router 7
- Autenticação JWT (login/cadastro)
- Dashboard com listagem de links e polling automático para status `pendente`
- Página de detalhe do link com composição do score por fonte e por hop

### Marco 9 — Fricção adaptativa
- 3 telas de preview implementadas:
  - `LowRiskScreen`: prosseguir direto + screenshot do site via urlscan.io
  - `HighRiskScreen`: countdown de 5s antes de habilitar botão "Prosseguir mesmo assim"
  - `CriticalRiskScreen`: sem opção de prosseguir, só voltar ou reportar
- Screenshot automático sem chamada extra (campo `screenshotUrl` do resultado urlscan)

### Refinamentos pós-Marco 9
- Botão copiar link encurtado (dashboard + detalhe)
- Botão remover link disponível para todos os status
- Polling reinicia automaticamente quando novo link pendente é adicionado
- Tratamento de erros com mensagem + retry
- Redesign com LupaLogo e UI simplificada
- Scheduler de reanálise automática (`reanalysis.ts`)
- `collect-dataset.ts`: script que submete URLs do dataset para a própria API do Lupa e coleta scores reais

---

## Fase 2 — Pipeline do Dataset (6–13 jul 2026)

### Pipeline Python criado (`lupa_pipeline/`)
- Módulos: `sources`, `features`, `quality`, `capture`, `writer`, `config`
- Planilha mestra Excel com abas: `base`, `anotador_1`, `anotador_2_import`, `consolidado`
- Estrutura preparada para dupla anotação e cálculo de kappa de Cohen

### Fontes integradas no pipeline
| Fonte | Tipo | Observação |
|---|---|---|
| URLScan.io | Maliciosas | Fonte principal — ~200–300 URLs BR/dia no free tier |
| OpenPhish | Maliciosas | Feed público, ~300 URLs brutas/rodada |
| Phishing.Database | Maliciosas | Feed estático ~789K URLs, sem chave necessária |
| Tranco top-1M `.br` | Benignas | Domínios mais acessados com TLD brasileiro |
| CSV manual SaferNet | Benignas | Placeholder — não preenchido ainda |

### Filtro de qualidade implementado e refinado
Aceita URLs que tenham pelo menos um sinal BR:
- TLD `.br`
- Marca BR exclusiva no hostname (Itaú, Bradesco, Nubank, Magalu, INSS etc.)
- Keyword financeira/gov no domínio registrado com word-boundary regex (pix, boleto, cpf, fgts, pedagio…)

Rejeita:
- Hosting genérico sem sinal de marca (EdgeOne, Vercel, Netlify, Cloudflare Workers, GitHub Pages…)
- TLDs de apostas (`.casino`, `.bet`, `.poker`…)
- Padrões de banco espanhol (CaixaBank ES, BBVA ES — aparecem nos queries URLScan por "caixa")
- Downloads de arquivo

### Scripts adicionais criados
- `fetch_phishdb.py`: baixa Phishing.Database (~789K URLs), aplica filtro BR + qualidade, salva em cópia separada da mestra
- `consolidate.py`: mescla a mestra principal + PhishDB em arquivo consolidado, deduplicando por URL normalizada

---

## Fase 3 — Consolidação do Dataset (17 ago 2026)

### Rodadas de coleta realizadas (dias diferentes)
| Rodada | Maliciosas na mestra | Incremento |
|---|---|---|
| Início coleta | 301 | — |
| Rodada 2 | 311 | +10 |
| Rodada 3 | 315 | +4 |
| Rodada 4 | 327 | +12 |
| Rodada 5 | 333 | +6 |
| Rodada 6 | 354 | +21 |

### Arquivo consolidado gerado
`Lupa-BR_Consolidado_URLScan_PhishDB_v1.xlsx`

| Fonte | URLs |
|---|---|
| Mestra principal (URLScan + OpenPhish) | 354 maliciosas + 150 benignas |
| Phishing.Database | 1.386 maliciosas |
| **Total consolidado** | **1.740 maliciosas + 150 benignas = 1.890 URLs** |

Distribuição por fonte: `phishing_database` (1.386) · `urlscan` (346) · `tranco` (125) · `manual` (25) · `openphish` (8)

Duplicatas entre as duas fontes: **0** (fontes complementares — URLScan traz URLs recentes/vivas, PhishDB traz URLs antigas com domínios já derrubados).

---

## Estado atual vs. cronograma do PTG

| Marco | Entrega | Status |
|---|---|---|
| 0 | Monorepo, Docker, chaves | ✅ |
| 1 | API + banco | ✅ |
| 2 | Fila BullMQ | ✅ |
| 3 | Análise por hop | ✅ |
| 4 | VirusTotal | ✅ |
| 5 | Safe Browsing, urlscan, PhishTank/URLhaus, WHOIS | ✅ |
| 6 | Léxico brasileiro | ✅ |
| 7 | Scoring agregado | ✅ |
| 8 | Frontend + auth JWT | ✅ |
| 9 | Fricção adaptativa | ✅ |
| 10 | Coleta do dataset | 🟡 1.890 URLs coletadas; `collect-dataset.ts` ainda não rodou na base completa |
| 11 | Experimento comparativo BR vs. sem-BR | 🟡 infraestrutura completa (ver seção abaixo); coleta com VT não iniciada |
| 12 | Publicação do dataset (Zenodo/DOI/CC-BY) | ❌ não iniciado |
| 13–16 | Capítulos, conclusão, defesa | ❌ fora do escopo de código |

---

## Fase 4 — Experimento comparativo Marco 11 (01 set 2026)

### O que foi feito (infraestrutura completa, dados ainda não coletados)

Toda a infraestrutura para o experimento A/B (com/sem features BR) foi construída numa sessão de trabalho em 01/09/2026, mas **nenhum dado válido foi coletado** porque o VirusTotal free tier esgotou a quota (429) durante as tentativas de coleta. As runs foram interrompidas ou rodaram inteiras sem VT, produzindo scores sem a componente VirusTotal — dados inválidos para o experimento.

#### Scripts criados/modificados

| Arquivo | O que faz |
|---|---|
| `lupa_pipeline/fetch_intl_malicious.py` | Baixa Phishing.Database (~789K URLs), pula URLs BR, pega as 300 primeiras não-BR → `intl_malicious_export.csv` |
| `lupa_pipeline/fetch_intl_benign.py` | Baixa Tranco top-1M (9.3 MB), pega 300 domínios não-.br → `intl_benign_export.csv` |
| `lupa_pipeline/run_dataset_safe.py` | Wrapper para `npm run dataset` que monitora o log do worker e **para automaticamente** quando detecta `QuotaExceededError` ou `VT API erro 429` |
| `backend/scripts/collect-dataset.ts` | Adicionado `'phishing_database'` ao `MALICIOUS_SOURCES` (sem isso, os 1.386 PhishDB URLs eram ignorados silenciosamente) |

#### CSVs prontos (em `lupa_pipeline/`)

| Arquivo | Conteúdo | Status |
|---|---|---|
| `sample_mal_br.csv` | 300 maliciosas BR (seed=42, amostrado de 1.740) | ✅ pronto |
| `intl_malicious_export.csv` | 300 maliciosas internacionais (Phishing.Database) | ✅ pronto |
| `intl_benign_export.csv` | 300 benignas internacionais (Tranco top-316) | ✅ pronto |
| `ben_br_export.csv` | 150 benignas BR | ❌ **FALTA CRIAR** |

#### Como criar `ben_br_export.csv` (missing piece)

```bash
# Filtra base_export_consolidado.csv por ground_truth=benign
# As benignas têm source=tranco ou source=manual no consolidado
python -c "
import csv
with open('lupa_pipeline/base_export_consolidado.csv', newline='', encoding='utf-8') as f_in, \
     open('lupa_pipeline/ben_br_export.csv', 'w', newline='', encoding='utf-8') as f_out:
    reader = csv.DictReader(f_in)
    writer = csv.DictWriter(f_out, fieldnames=reader.fieldnames)
    writer.writeheader()
    count = 0
    for row in reader:
        if row.get('ground_truth') == 'benign':
            writer.writerow(row)
            count += 1
    print(f'{count} benignas BR exportadas')
"
```

### Como retomar o experimento (pós-formatação)

#### Pré-requisitos

```bash
# 1. Subir infraestrutura
docker compose up -d   # Postgres :5433, Redis :6379

# 2. Instalar dependências
npm install            # da raiz do tg/

# 3. Aplicar migrations
npm run migrate --workspace=backend

# 4. Verificar .env do backend (DATABASE_URL, REDIS_URL, JWT_SECRET, VIRUSTOTAL_API_KEY, etc.)
```

#### Iniciar API e worker com log em caminho conhecido

```powershell
# Terminal 1 — API
cd backend
npm run dev

# Terminal 2 — Worker com log em caminho fixo (necessário para o run_dataset_safe.py)
cd backend
npm run dev:worker *> C:\Temp\lupa-worker.log
# ou no Bash/PowerShell que suporte redirecionamento:
npm run dev:worker 2>&1 | Tee-Object -FilePath C:\Temp\lupa-worker.log

# IMPORTANTE: anote o caminho exato do log — vai ser passado para --worker-log
```

#### Rodar os 4 lotes (em dias diferentes se necessário — VT: 500 req/dia, reset 21h BRT)

```bash
# Criar ben_br_export.csv primeiro (ver acima)

# Lote 1: Maliciosas BR (300 URLs)
python lupa_pipeline/run_dataset_safe.py \
  --input lupa_pipeline/sample_mal_br.csv \
  --worker-log C:\Temp\lupa-worker.log

# Se interrompido por 429, retomar no dia seguinte com --resume:
python lupa_pipeline/run_dataset_safe.py \
  --input lupa_pipeline/sample_mal_br.csv \
  --worker-log C:\Temp\lupa-worker.log \
  --resume

# Lote 2: Benignas BR (150 URLs)
python lupa_pipeline/run_dataset_safe.py \
  --input lupa_pipeline/ben_br_export.csv \
  --worker-log C:\Temp\lupa-worker.log

# Lote 3: Maliciosas internacionais (300 URLs)
python lupa_pipeline/run_dataset_safe.py \
  --input lupa_pipeline/intl_malicious_export.csv \
  --worker-log C:\Temp\lupa-worker.log

# Lote 4: Benignas internacionais (300 URLs)
python lupa_pipeline/run_dataset_safe.py \
  --input lupa_pipeline/intl_benign_export.csv \
  --worker-log C:\Temp\lupa-worker.log
```

Cada lote gera um CSV em `dataset/` com: `url, ground_truth, score_final, score_lexical_br, score_virustotal, tier, total_hops, ...`

#### Análise A/B (após coletar todos os lotes)

O cálculo do experimento usa:
- `score_sem_BR = score_final - score_lexical_br` (conservador, exato para 1 hop)
- Threshold de detecção: `score ≥ 50` = detectado como malicioso

Métricas a calcular por grupo:

| Grupo | N | Métrica |
|---|---|---|
| Maliciosas BR | 300 | detecção_com_BR, detecção_sem_BR → **ganho_BR ≥ 8pp?** |
| Benignas BR | 150 | FP_com_BR → **< 5%?** |
| Maliciosas INT | 300 | detecção_com_BR, detecção_sem_BR → delta deve ser ≈0 |
| Benignas INT | 300 | FP_com_BR, FP_sem_BR → delta_FP ≤ 2pp? |

Script de análise ainda não existe — criar `backend/scripts/analyze-experiment.ts` ou `lupa_pipeline/analyze_experiment.py`.

### Lição aprendida sobre VT quota

- Free tier: **500 req/dia**, reset às **00:00 UTC (21h BRT)**
- Cada URL com 1 hop = 2 requests VT (submit + result poll)
- 300 URLs de 1 hop = ~600 req → **um lote esgota o dia inteiro**
- `run_dataset_safe.py` para automaticamente no primeiro 429 — use sempre
- Se o score_virustotal de uma URL saiu como 0 e a URL não é claramente benigna, desconfie — pode ter sido analisada sem VT

---

## Lacunas conhecidas

### Crítica para a banca
**B. Marco 11 — Experimento comparativo não existe.**
O PTG promete: comparar acurácia com/sem features BR em 4 grupos de 300 URLs (maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais). Hoje: não há flag para desativar `lexicalBR.ts`, não há URLs internacionais coletadas, `collect-dataset.ts` não rodou na base consolidada.

### Alta visibilidade
**L. Falso negativo por soma ponderada — CORRIGIDO, validar com orientador.**
Phishing real (`anahirschle.com.br/css/domains/eovlogin.php`) saiu como "Risco Baixo, 48/100" com Safe Browsing 20/20 e urlscan 20/20. Motivo: a soma diluía vereditos de listas curadas. Correção: piso de score por evidência definitiva (Safe Browsing/PhishTank/URLhaus → 80; urlscan malicious → 50), com `score_aditivo` preservado para o experimento A/B. Detalhes, prints e pontos a validar em `docs/scoring-evidencia-definitiva.md`. Impacto: o Marco 11 deve usar `score_aditivo`.

**A. Inconsistência nos pesos do score — CORRIGIDO em 07/10/2026 (exibição); decisão sobre o Quadro 3 pendente com o orientador.** `SOURCE_MAX` agora reflete os tetos reais (VT 25, urlscan 20, listas 15; soma 105), com teste de consistência. Falta decidir se o Quadro 3 do PTG é atualizado ou se as fontes são recalibradas para somar 100. Antes:
`SOURCE_MAX` em `scoring.ts` (valores exibidos na UI) não bate com os tetos reais dentro de cada service (`virusTotal.ts`: 25 vs 30 declarado; `urlscan.ts`: 20 vs 15; `phishTankUrlhaus.ts`: 15 vs 10). Soma real dos tetos = 105, não 100.

**D. Schema do dataset incompleto.**
Quadro 5 do PTG pede `tipo_golpe`, `marca_impersonada`, `vetor_distribuicao`, `idioma_conteudo`. Esses campos não são coletados automaticamente.

### Auditoria do PTG (07/10/2026)
O levantamento completo do que foi feito, do que falta e de onde divergimos do PTG está em `docs/auditoria-ptg-vs-implementacao.md`; o roteiro de prints, diagramas, tabelas e seções do TG (Modelo TG ADS) está em `docs/roteiro-tg.md`. Resumo das pendências críticas: experimento A/B sem dados; benignas BR insuficientes (150 de 300); kappa e anotação manual; publicação no Zenodo; métricas de 3.6 (P95, cobertura por hop) não medidas; avaliação com usuários (recomendada pelo Modelo); texto do Quadro 3 a corrigir.

**Benignas BR completas (08/10/2026):** 300 (150 iniciais + 150 novas em 2 estratos), ver `docs/benignas-br-adicionais.md`. **Fontes prometidas (CERT.br, SaferNet, PhishTank, URLhaus):** verificação e justificativa em `docs/fontes-prometidas-no-ptg.md`.

**Conteúdo já definido para o TG** (decisões de escopo, o que entra por capítulo, números verificados e o que não afirmar): `docs/conteudo-do-tg.md`.

**Feito em 07/10/2026 a partir da auditoria:** urlscan passou a submeter URLs sem scan recente (`docs/urlscan-submissao.md`); `idioma_conteudo` e snapshot do HTML entram no pipeline do dataset (`lupa_pipeline/content.py`).

### Docker (item K): CONCLUÍDO em 08/10/2026
Tudo roda em containers (API, worker, frontend, banco, Redis, migrations, e as ferramentas do dataset em perfil `tools`), com reinício automático.
Detalhes, validação e limites em `docs/docker.md`.

### Menores
- `docs/` vazio (prometido no README)
- ~~Tabela `denuncias` nunca usada~~ — CORRIGIDO em 07/10/2026: denúncia estruturada em qualquer tier, com revisão por admin (ver `docs/denuncias-responsabilidade.md`)
- Criação anônima de link suportada no backend mas não exposta no frontend
- Meta P95 ≤ 8s provavelmente inatingível com VT free tier serializado globalmente
- Frontend sem framework de testes configurado

---

## Pauta sugerida para conversa com o tutor

### 1. O que mostrar (já feito)
A plataforma está funcionalmente completa (Marcos 0–9): encurtamento de URL com análise por hop, 6 fontes de threat intelligence integradas, modelo léxico brasileiro com 30 marcas, fricção adaptativa em 3 níveis. O pipeline de coleta do dataset gerou **1.890 URLs brasileiras** anotadas (1.740 maliciosas + 150 benignas) de duas fontes complementares.

### 2. Decisão: escopo do experimento (Marco 11)
O PTG promete 4 grupos de 300 URLs (incluindo internacionais). Perguntar ao tutor: *o experimento precisa das URLs internacionais ou pode ser restrito a BR?* A coleta de URLs internacionais exigiria um pipeline separado ou remoção do filtro BR.

### 3. Decisão: volume de benignas
Com 150 benignas BR e 1.740 maliciosas BR, o dataset está desbalanceado. Perguntar: *150 benignas são aceitáveis para o experimento, ou precisa ampliar?*

### 4. Decisão: anotação manual
Os campos `tipo_golpe`, `vetor_distribuicao`, `idioma_conteudo` do Quadro 5 não foram coletados automaticamente. Perguntar: *é necessário anotar manualmente um subconjunto (e qual tamanho), ou o dataset pode ser simplificado para os campos disponíveis?*

### 5a. Denúncias como fonte de rótulos
Denúncia confirmada por revisor humano alimenta o dataset (campos `tipo_golpe` e `vetor_distribuicao` do Quadro 5). Perguntar: *é metodologicamente aceitável? precisa de dupla revisão com kappa? precisa citar LGPD?* (ver seção 8 de `docs/denuncias-responsabilidade.md`).

### 5. Mudança no algoritmo de scoring (piso por evidência definitiva)
Mostrar o print (`docs/img/score-aditivo-phishing-classificado-baixo.png`): phishing real classificado como baixo. Perguntar: *a extensão do Quadro 3 com pisos 80/50 é aceitável? Como descrever no texto do TG?*

### 6. Prazo
O Marco 11 é o único gap científico que a banca vai cobrar. Perguntar ao tutor: *qual é a data limite para ter os resultados do experimento antes da entrega do TG?*
