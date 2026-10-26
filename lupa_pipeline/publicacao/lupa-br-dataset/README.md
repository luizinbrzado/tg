# Lupa-BR Dataset

Versão 1.0.0 · DOI: [10.5281/zenodo.23650677](https://doi.org/10.5281/zenodo.23650677). Conjunto anotado de **1.200 URLs** maliciosas e benignas, brasileiras e internacionais, usado na avaliação do **Lupa**, encurtador de URLs
com análise de segurança por hop e modelo de ameaças para o ecossistema brasileiro de fraude digital (Trabalho de Graduação, FATEC Indaiatuba, 2026).

> ⚠️ **Contém URLs de phishing reais.** Não abra as URLs dos grupos `mal_*` em um navegador. Use-as apenas em ambiente controlado e para pesquisa.

**English summary.** 1200 URLs in four groups of 300 (Brazilian and international, phishing and benign), with collection metadata, content language,
lexical features from a Brazilian-Portuguese threat model, a human-annotated stratified sample (10%), and the scores produced by the Lupa system. License: CC BY 4.0.

## Composição
| Grupo | URLs | Vivas na captura | Analisadas pelo Lupa |
|---|---|---|---|
| Maliciosas BR (`mal_br`) | 300 | 104 | 181 |
| Benignas BR (`ben_br`) | 300 | 245 | 276 |
| Maliciosas internacionais (`mal_intl`) | 300 | 180 | 218 |
| Benignas internacionais (`ben_intl`) | 300 | 0 | 209 |

- **Maliciosas BR:** selecionadas por **país de hospedagem = BR** (PhishStats e urlscan.io), **sem** filtro por palavras ou marcas, para não favorecer o modelo léxico (circularidade).
- **Maliciosas internacionais:** hospedagem fora do Brasil, recentes, no máximo 3 URLs por domínio registrável; descartadas as que tinham sinal brasileiro na URL ou conteúdo em português.
- **Benignas BR:** 150 páginas iniciais (Tranco `.br` e curadoria) + 71 páginas reais de bancos, governo e comércio com caminhos parecidos com golpes (`institucional_dificil`) + 79 domínios `.br` populares (`popular`).
  Sites adultos e de pirataria foram excluídos; apostas regulamentadas foram mantidas.
- **Benignas internacionais:** topo do ranking Tranco. Limitação: cerca de 30% são domínios de infraestrutura sem site na raiz.
- **Idioma do conteúdo** (todas as URLs): indisponivel 482, pt-BR 309, en 263, desconhecido 74, es 31, outro 18, pt 16, misto 7.

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| `lupa_br_dataset.csv` | os registros (UTF-8, separador vírgula, cabeçalho na primeira linha) |
| `schema.json` | JSON Schema (draft 2020-12) de cada registro |
| `validate.py` | validação do CSV contra o esquema (só biblioteca padrão do Python): `python validate.py` |
| `LICENSE` | Creative Commons Attribution 4.0 International |
| `CITATION.cff` | como citar |

## Campos
| Campo | Tipo | Descrição |
|---|---|---|
| `id` | string | Identificador estável do registro no dataset (LBR-0001...). |
| `grupo` | string | Grupo do experimento: maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais. |
| `url` | string | URL completa observada. ATENÇÃO: URLs maliciosas reais; não abrir em navegador. |
| `label` | string | Rótulo de origem (Quadro 5 do PTG): phishing (feeds públicos) ou benigna (listas curadas). |
| `rotulo_suspeito` | boolean | true se o rótulo de origem é sabidamente duvidoso (o label NÃO foi alterado; ver motivo_suspeita). |
| `motivo_suspeita` | string (pode ser vazio) | Por que o rótulo de origem é duvidoso (vazio se rotulo_suspeito = false). |
| `dominio` | string | Host da URL. |
| `tld` | string | Sufixo público do domínio, com ponto inicial (ex.: .com.br). |
| `fonte_coleta` | string | Origem da observação. |
| `criterio_selecao` | string | Como a URL entrou no grupo (seleção independente do léxico nas maliciosas). |
| `benign_stratum` | string (pode ser vazio) | Estrato das benignas BR adicionais: institucional_dificil ou popular (vazio nas demais). |
| `data_observacao` | string (pode ser vazio) | Data em que a URL foi vista na fonte (ISO 8601, AAAA-MM-DD). |
| `data_captura` | string (pode ser vazio) | Data da captura HTTP feita pelo pipeline (ISO 8601). |
| `url_viva_na_captura` | boolean (pode ser vazio) | A URL respondeu na captura (vazio = não capturada). |
| `idioma_conteudo` | string | Idioma predominante da página (indisponivel = fora do ar ou sem resposta). |
| `features_lexicas` | string | JSON com score (0 a 15) e sinais detectados pelo modelo léxico brasileiro do Lupa. |
| `anotacao_humana` | boolean | true se a URL está na amostra anotada por dois anotadores (10%). |
| `label_humano` | string (pode ser vazio) | Consenso dos anotadores para 'é phishing?' (só na amostra). |
| `visa_brasil` | string (pode ser vazio) | Consenso: o golpe visa o público brasileiro? (só na amostra). |
| `tipo_golpe` | string (pode ser vazio) | Tipo de golpe por consenso humano (só na amostra; vocabulário do Quadro 5). |
| `marca_impersonada` | string (pode ser vazio) | Marca imitada por consenso humano (só na amostra). |
| `tipo_golpe_sugerido` | string (pode ser vazio) | Sugestão automática por regras (NÃO é anotação humana). |
| `marca_impersonada_sugerida` | string (pode ser vazio) | Marca detectada pelo modelo léxico (NÃO é anotação humana). |
| `vetor_distribuicao` | string | Canal de distribuição; os feeds não informam, por isso 'desconhecido'. |
| `lupa_status` | string (pode ser vazio) | Resultado da avaliação pela API do Lupa (14 a 17/10/2026): analisado; erro (URL não pôde ser seguida); nao_concluido (o script de coleta desistiu de esperar a análise). |
| `lupa_score_final` | integer (pode ser vazio) | Score final do Lupa (0 a 100), com léxico BR e pisos por evidência. |
| `lupa_score_final_sem_br` | integer (pode ser vazio) | Mesmo score sem a contribuição do léxico BR (variante exata). |
| `lupa_score_aditivo` | integer (pode ser vazio) | Soma das fontes sem os pisos por evidência (0 a 100). |
| `lupa_tier` | string (pode ser vazio) | Nível de risco: baixo (<50), alto (50 a 79), critico (>=80). |
| `lupa_total_hops` | integer (pode ser vazio) | Número de hops da cadeia de redirecionamento. |
| `lupa_score_virustotal` | integer (pode ser vazio) | Pontos do VirusTotal (0 a 25). Ver limitação no README. |
| `lupa_score_safe_browsing` | integer (pode ser vazio) | Pontos do Google Safe Browsing (0 ou 20). |
| `lupa_score_urlscan` | integer (pode ser vazio) | Pontos do urlscan.io (0 a 20). |
| `lupa_score_phishtank_urlhaus` | integer (pode ser vazio) | Pontos do PhishTank/URLhaus (0 a 15). |
| `lupa_score_whois` | integer (pode ser vazio) | Pontos de WHOIS/SSL (0 a 10). |
| `lupa_score_lexical_br` | integer (pode ser vazio) | Pontos do léxico brasileiro (0 a 15). |
| `lupa_tempo_analise_ms` | integer (pode ser vazio) | Tempo total da análise, em milissegundos. |
| `lupa_avaliado_em` | string (pode ser vazio) | Momento da avaliação (ISO 8601, UTC). |

## Anotação
- **Automática (todas as URLs):** `fonte_coleta`, `data_observacao`, `tld`, `idioma_conteudo` (leitura do HTML sem executar JavaScript), `features_lexicas` (modelo léxico do Lupa),
  `vetor_distribuicao` = `desconhecido`. As colunas `*_sugerido(a)` são **regras automáticas, não anotação humana** (em 90% das maliciosas a sugestão de tipo é `outro`).
- **Humana (amostra estratificada de 120 URLs, 10%):** dois anotadores independentes e às cegas (sem ver grupo, rótulo de origem ou score), com o vocabulário do Quadro 5 (IA generativa usada só na redação das observações; a classificação é dos anotadores);
  campos humanos preenchidos onde os dois anotadores concordaram (ou onde houve consenso registrado); nas divergências sem consenso, ficam vazios.
  Concordância (kappa de Cohen, 120 itens): é phishing? 0,88; visa o Brasil? 0,84; tipo de golpe 1,00 (24 itens); marca 0,70 (24 itens). 112 registros com consenso humano preenchido.

## Avaliação pelo Lupa (colunas `lupa_*`)
Cada URL foi submetida à API do Lupa entre 14 e 17/10/2026, com o cache das fontes externas zerado e o algoritmo congelado. `lupa_status = erro` significa que a URL não pôde ser seguida
(em geral, domínio sem DNS). Positivo = `lupa_score_final >= 50`.
**Limitação conhecida:** o VirusTotal ficou indisponível em cerca de 24% dos hops (defeito na leitura da análise de URLs novas e cota diária do plano gratuito), e nesses casos `lupa_score_virustotal` é 0.
Somando o teto do VirusTotal (25 pontos) a esses casos, nenhuma URL mudaria de classificação.

## Problemas conhecidos (rótulos de origem e avaliação)
- **Ruído no rótulo `phishing`:** os feeds trazem URLs legítimas. As encontradas estão **sinalizadas** com `rotulo_suspeito = true` e o motivo em `motivo_suspeita`
  (2 registros: `https://www.nfe.fazenda.gov.br/...` em `mal_br` e `https://example.com/` em `mal_intl`, que também aparece em `ben_intl`).
  O `label` **não foi alterado**, para que o dataset reproduza os números do experimento. Para análises com rótulo mais limpo, use `label_humano` quando existir e exclua `rotulo_suspeito = true`.
  A amostra anotada por humanos mede a extensão desse ruído; outras URLs legítimas podem existir entre as rotuladas como `phishing`.
- **`lupa_status = nao_concluido`:** 1 URL (`https://ozon.ru/`) cuja análise não terminou dentro do prazo de espera do script de coleta.
- **VirusTotal:** ver a limitação na seção anterior.

## Fontes
PhishStats, urlscan.io, Tranco (Le Pochat et al., 2019) e curadoria manual. O CERT.br e a SaferNet não publicam listas de URLs, e o URLhaus é majoritariamente de malware; por isso não foram usados como fonte.

## Como citar
NEVES, L. G. T. **Lupa-BR Dataset**: URLs maliciosas e benignas brasileiras e internacionais anotadas. Versão 1.0.0. Indaiatuba: FATEC Indaiatuba, 2026. Dataset. Zenodo. DOI: 10.5281/zenodo.23650677. Disponível em: https://doi.org/10.5281/zenodo.23650677.

## Licença
CC BY 4.0: uso livre, inclusive comercial, com atribuição. As URLs são fatos observados em fontes públicas; as marcas citadas pertencem a seus titulares e aparecem apenas como alvo de imitação.
