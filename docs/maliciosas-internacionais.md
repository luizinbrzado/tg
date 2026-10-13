# Maliciosas internacionais (300 URLs) com seleção independente

Coleta de 13/10/2026 (`fetch_independent.py --region intl` → `lupa_pipeline/intl_independent_export.csv`). Substitui, para o experimento,
o conjunto internacional antigo (`intl_malicious_export.csv`).

## 1. Por que refazer
O conjunto antigo (300 URLs) vinha do **começo do feed Phishing.Database**, sem captura: não se sabia quantas estavam vivas, e a origem
equivalente no lado BR teve só 3% de URLs vivas. Num experimento A/B entre grupos, **se os dois grupos de maliciosas diferem em quantas URLs estão vivas,
a diferença de detecção pode vir do estado da URL e não do léxico brasileiro**. Esse viés (confusão) precisava ser reduzido antes de gastar a cota do VirusTotal.

## 2. Método
- **Mesmo critério das BR**: seleção por **país de hospedagem** (PhishStats `countrycode ≠ BR` e urlscan com tag `phishing` e `NOT page.country:BR`),
  sem nenhum filtro por marca ou palavra.
- **Recentes primeiro** (mais chance de estarem vivas); **limite de 3 URLs por domínio registrável** para uma campanha não dominar o conjunto
  (1.083 URLs descartadas por isso, de 1.442 únicas).
- **Grupo realmente "internacional"**: descarta sinais brasileiros na URL (marca, palavra, `.br`: 7 URLs) **e páginas cujo conteúdo está em português**
  (11 URLs: golpes direcionados ao Brasil hospedados fora dele, sem sinal na URL; só o `idioma_conteudo` revelou).
- Captura HTTP e leitura de conteúdo (idioma e snapshot do HTML) das URLs vivas.
- Executado no container `pipeline` (Docker).

## 3. Resultado
| Item | Valor |
|---|---|
| Total | **300** |
| Fontes | PhishStats 202, urlscan 98 |
| Vivas na captura | **180 (60%)** |
| `idioma_conteudo` (só vivas) | en 98, desconhecido 42, es 14, outro 12, misto 6 |
| Passariam no filtro léxico antigo | 0 de 300 (por construção) |
| Domínios distintos | 204 |
| Sobreposição com as BR | 0 |

## 4. Limites (ameaças à validade)
- **Comparabilidade ainda imperfeita:** vivas BR 36% (250 de 704) × internacionais 60%. Para o A/B, **reportar também a análise restrita às URLs vivas**
  e declarar a diferença.
- A tag `phishing` do urlscan e o PhishStats trazem **ruído** (ex.: links de redirecionamento do VK, repetições do mesmo IP); sem revisão manual, nem tudo é phishing.
- 128 das 300 não responderam (`indisponivel`): servem para análise de lista, mas não de conteúdo.
- O PhishStats limitou a taxa (HTTP 429) na página 10; coletou-se 1.000 de até 4.000 registros possíveis. Rodar de novo outro dia amplia o conjunto.
- "Fora do Brasil" é **hospedagem**, não necessariamente alvo: o filtro de idioma só pega páginas em português; golpes em inglês contra brasileiros, ou em
  outro idioma, passam.
- O conjunto antigo (`intl_malicious_export.csv`) segue no repositório, sem captura, e **não deve ser usado no experimento** sem antes capturá-lo.

## 5. Como reproduzir
```bash
docker compose run --rm pipeline lupa_pipeline.fetch_independent --region intl --target 300 --max-pages 40
docker compose run --rm pipeline lupa_pipeline.dataset_status     # situação de todos os grupos
```
