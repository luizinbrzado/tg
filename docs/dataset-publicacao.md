# Pacote de publicação do Lupa-BR Dataset (20/10/2026)

Cumpre o que o PTG promete na seção 3.4 (princípios FAIR, Zenodo com DOI, CC-BY 4.0, CSV, JSON Schema, README com critérios de coleta e citação, script de validação).
**DOI reservado em 25/10/2026: [10.5281/zenodo.23650677](https://doi.org/10.5281/zenodo.23650677)** (rascunho no Zenodo; o DOI só resolve depois de clicar em *Publish*, previsto para depois do aval do orientador). O DOI já está no README, no `CITATION.cff` e no TG (Introdução, 2.3.4, 3.4 e Referências).

### Como concluir no Zenodo
1. Abrir o rascunho e enviar os 6 arquivos de `Desktop\Zenodo_Lupa` (`lupa_br_dataset.csv`, `schema.json`, `README.md`, `validate.py`, `LICENSE`, `CITATION.cff`).
2. Metadados: tipo Dataset; título "Lupa-BR Dataset: URLs maliciosas e benignas brasileiras e internacionais anotadas"; autor Neves, Luiz Gustavo Trindade (FATEC Indaiatuba); colaborador Rodrigues, Marlon Palata Fanger (Supervisor); licença CC BY 4.0; versão 1.0.0; idiomas português e inglês.
3. *Save draft*. Depois do aval: *Publish*. Se a anotação humana voltar antes, regenerar o pacote e substituir o CSV no rascunho.

## Como gerar e validar (dentro do Docker)
```bash
docker compose run --rm pipeline lupa_pipeline.build_dataset_package          # gera a pasta e o .zip
docker compose run --rm --entrypoint python pipeline lupa_pipeline/publicacao/lupa-br-dataset/validate.py
```
Saída: `lupa_pipeline/publicacao/lupa-br-dataset/` e `lupa_pipeline/publicacao/lupa-br-dataset-v1.0.0.zip` (≈ 380 KB, 7 arquivos).
**Depois que a anotação dupla voltar** (planilhas em `lupa_pipeline/anotacao/preenchidas/` e consenso em `divergencias.csv`), basta rodar de novo: os campos humanos
(`label_humano`, `visa_brasil`, `tipo_golpe`, `marca_impersonada`) são preenchidos sozinhos.

## O que tem no pacote
| Arquivo | Conteúdo |
|---|---|
| `lupa_br_dataset.csv` | 1.200 registros, 38 campos: os 10 do Quadro 5 do PTG, metadados de seleção e captura, sugestões automáticas (identificadas como tal) e o resultado do Lupa na avaliação (`lupa_*`) |
| `schema.json` | JSON Schema draft 2020-12, gerado da mesma definição de campos (`FIELDS`) que gera o CSV e a tabela do README, para os três não divergirem |
| `validate.py` | validação só com a biblioteca padrão do Python (tipos, vocabulários, padrões, limites, campos obrigatórios e extras, id único, JSON das features) |
| `README.md` | composição, critérios de seleção, campos, anotação, avaliação, **problemas conhecidos**, fontes, citação, licença, aviso de segurança |
| `LICENSE`, `CITATION.cff`, `.zenodo.json` | licença CC BY 4.0 (aviso com link para o texto legal), citação e metadados para o upload no Zenodo |

## Decisões
- **Quadro 5 completo**, mas honesto: `tipo_golpe` e `marca_impersonada` só vêm de anotação humana (amostra de 10%); nas demais ficam vazios e existem as colunas `*_sugerido(a)`.
  `vetor_distribuicao` = `desconhecido` (os feeds não informam).
- **Rótulos de origem não corrigidos, mas sinalizados** (decisão de 21/10/2026): o `label` continua o da fonte, para o dataset reproduzir os números do TG (Tabelas 10 e 11).
  Os casos conhecidos têm `rotulo_suspeito = true` e o motivo; o README orienta usar `label_humano` (quando existir) e excluir os suspeitos para análises com rótulo limpo.
  Corrigir só os casos achados por acaso daria falsa impressão de limpeza; a amostra anotada mede a extensão real do ruído. Para acrescentar um caso: dicionário `ROTULO_SUSPEITO` no gerador.
- **Sem snapshots de HTML** no pacote (são páginas de phishing; ficam fora, como já estavam fora do git) e **sem as planilhas brutas** dos anotadores nem o gabarito.
- **URLs maliciosas publicadas sem ofuscação**, como em bases públicas (PhishTank, URLhaus), com aviso para não abrir em navegador.
- O `.zenodo.json` lista o orientador como "Supervisor"; o DOI só existe depois do upload.

## Problemas encontrados ao montar o pacote (registrados no README do dataset)
| Problema | Detalhe | Tratamento |
|---|---|---|
| `https://example.com/` está em `mal_intl` (LBR-0683) **e** em `ben_intl` | O urlscan.io a trazia com a tag `phishing` de terceiros: ruído de rótulo, como `nfe.fazenda.gov.br` (LBR-0197) em `mal_br` | **Sinalizadas** (21/10): colunas `rotulo_suspeito` e `motivo_suspeita`; `label` mantido |
| `https://ozon.ru/` com `erro_script` | O script de coleta desistiu de esperar a análise (timeout) | Publicado como `lupa_status = nao_concluido`; 315 `erro` + 1 `nao_concluido` = os 316 não analisáveis do TG |

## Conferência
- Validação: **OK, 1.200 registros válidos**. Testes do pipeline: **38** (9 novos em `test_dataset_package.py`), todos passando.
- Coerência com o TG: 884 analisadas; positivos (score ≥ 50) = 14 (`mal_br`) + 46 (`mal_intl`) + 1 (`ben_intl`) = 61, iguais à Tabela 10.
