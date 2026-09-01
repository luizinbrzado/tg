# PROGRESS.md — Lupa

Registro cronológico do que foi feito no projeto, para referência com o tutor e para rastrear o que ainda falta antes da defesa.

Última atualização: 2026-08-17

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
| 11 | Experimento comparativo BR vs. sem-BR | ❌ não iniciado |
| 12 | Publicação do dataset (Zenodo/DOI/CC-BY) | ❌ não iniciado |
| 13–16 | Capítulos, conclusão, defesa | ❌ fora do escopo de código |

---

## Lacunas conhecidas

### Crítica para a banca
**B. Marco 11 — Experimento comparativo não existe.**
O PTG promete: comparar acurácia com/sem features BR em 4 grupos de 300 URLs (maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais). Hoje: não há flag para desativar `lexicalBR.ts`, não há URLs internacionais coletadas, `collect-dataset.ts` não rodou na base consolidada.

### Alta visibilidade
**A. Inconsistência nos pesos do score.**
`SOURCE_MAX` em `scoring.ts` (valores exibidos na UI) não bate com os tetos reais dentro de cada service (`virusTotal.ts`: 25 vs 30 declarado; `urlscan.ts`: 20 vs 15; `phishTankUrlhaus.ts`: 15 vs 10). Soma real dos tetos = 105, não 100.

**D. Schema do dataset incompleto.**
Quadro 5 do PTG pede `tipo_golpe`, `marca_impersonada`, `vetor_distribuicao`, `idioma_conteudo`. Esses campos não são coletados automaticamente.

### Menores
- `docs/` vazio (prometido no README)
- Tabela `denuncias` no banco nunca é usada (botão Reportar grava em `analises`)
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

### 5. Prazo
O Marco 11 é o único gap científico que a banca vai cobrar. Perguntar ao tutor: *qual é a data limite para ter os resultados do experimento antes da entrega do TG?*
