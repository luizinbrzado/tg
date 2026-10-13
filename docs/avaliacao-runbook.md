# Roteiro de execução da avaliação (início em 14/10/2026)

Tudo roda em Docker. Pré-requisito: `docker compose ps` com `api` saudável e `worker` de pé.

## 0. O que já está pronto
- 4 conjuntos de 300 URLs em `lupa_pipeline/experimento/` (sorteio com seed 42, reprodutível): `mal_br_300`, `ben_br_300`, `mal_intl_300`; `mal_br_filtro_300` é opcional (viés de seleção).
  **Falta `ben_intl_300`** (depende do fetch das benignas internacionais).
- O worker grava, por URL: `tempo_analise_ms`, a latência por fonte e as **variantes exatas** `score_aditivo`, `score_aditivo_sem_br`, `score_aditivo_sem_whois` e `score_final_sem_br`.
- O `collect` grava um CSV/JSON **por grupo** em `dataset/` (`lupa_br_dataset_<grupo>_<data>.csv`), com `status_virustotal` e `status_urlscan`.
- Se o VirusTotal ficar indisponível 3 vezes seguidas, a execução **para sozinha** (sai com código 2), descarta as 3 últimas e salva o que valeu.

## 1. Antes de começar (uma vez)
```bash
# Limpar o cache das fontes: todas as URLs do experimento têm de ser analisadas pelo mesmo código, sem resultados antigos
docker exec lupa-postgres psql -U lupa -d lupa -c "TRUNCATE cache_externo;"
# Conferir os conjuntos
docker compose run --rm pipeline lupa_pipeline.build_experiment_sets
```
**Não alterar o algoritmo de pontuação depois de iniciar** (nem pesos, pisos ou o teste de SSL): misturaria versões nos dados.

## 2. Rodar um grupo
```bash
docker compose run --rm collect --input ../lupa_pipeline/experimento/mal_br_300.csv
docker compose run --rm collect --input ../lupa_pipeline/experimento/ben_br_300.csv
```
Ordem recomendada: **BR primeiro** (`mal_br_300`, `ben_br_300`), pois responde à hipótese central; depois `mal_intl_300` e `ben_intl_300`.

## 3. Quando parar por cota ("PARADO: o VirusTotal ficou indisponível...")
A cota do VirusTotal é de **500 consultas por dia** (~250 URLs) e renova às **21h (Brasília)**. Retome o **mesmo grupo** depois disso:
```bash
docker compose run --rm collect --input ../lupa_pipeline/experimento/mal_br_300.csv --resume
```
A retomada refaz o que ficou sem VirusTotal ou com erro, e só vale para o grupo informado (cada grupo tem os próprios arquivos).

## 4. Estimativa de tempo
- ~250 URLs por dia (cota do VirusTotal). Os 1.200 URLs levam **~5 dias**: 14/10 a 19/10.
- Cada URL nova leva 30 a 65 s (o VirusTotal domina: ~30 s de 32 s numa medida), então o dia de 250 URLs ocupa ~2 a 4 horas de relógio.
- O urlscan aceita 100 submissões por hora; o PhishTank, 1 consulta a cada 20 s (≈ 6,7 h para 1.200 URLs). Os dois correm junto com o VirusTotal.

## 5. Conferir durante a coleta
```bash
docker compose run --rm pipeline lupa_pipeline.dataset_status          # situação dos grupos
docker logs --tail 20 lupa-worker                                      # o que o worker está fazendo
```
Sinais de problema: muitos `status_virustotal = unavailable` (cota), `status_urlscan = unavailable` (cota de 100 por hora), `erro_script` (API fora do ar).

## 6. Depois da coleta
O script de análise A/B lê o CSV mais recente de cada grupo e calcula: detecção com e sem léxico BR (`score_aditivo` × `score_aditivo_sem_br`, limiar 50), falsos positivos por
estrato, intervalo de confiança, sensibilidade sem WHOIS/SSL (`score_aditivo_sem_whois`), análise só das URLs vivas, P95 de `tempo_analise_ms` e cobertura do PhishTank
(`score_phishtank_urlhaus`).
