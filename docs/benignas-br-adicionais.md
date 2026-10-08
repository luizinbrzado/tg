# Benignas BR adicionais (150 URLs) e o estrato "difícil"

Coleta de 08/10/2026 (`lupa_pipeline/fetch_benign_br.py` → `lupa_pipeline/benign_br_extra_export.csv`). Soma-se às 150 benignas
iniciais e leva o grupo **benignas BR a 300**, a meta do PTG (3.3: 4 grupos de 300).

## 1. Por que acrescentar mais do que "mais 150"
As 150 benignas iniciais eram **páginas iniciais** de sites populares (Tranco) e de instituições curadas. Esse conjunto é fácil:
quase nenhuma URL contém marca, Pix, boleto ou CPF no caminho, então um falso positivo do léxico BR dificilmente apareceria, e
a taxa de FP medida (meta do PTG: < 5%) seria otimista. Por isso a coleta foi dividida em dois estratos, **reportados separadamente**.

## 2. Os dois estratos
| Estrato (`benign_stratum`) | N | Como foi escolhido | Papel no experimento |
|---|---|---|---|
| `institucional_dificil` | 71 em 26 domínios | Páginas **reais** de bancos, governo, e-commerce, telecom e seguros do Brasil cujo caminho traz palavras que um golpe imitaria (`/pix`, `/seguranca`, `/atendimento`, `/cartoes`, `/emprestimo`, `/fgts`, `/boleto`...). 30 das 71 têm palavra de golpe explícita no caminho | **Adversarial de propósito**: mede falso positivo em páginas legítimas que se parecem com golpes |
| `popular` | 79 | Próximos domínios `.br` do ranking **Tranco**, em ordem de ranking (sem sorteio), ainda não usados | Representa a navegação comum |

**Não misturar os dois ao reportar FP.** Um FP no estrato difícil não é "erro grave": é o caso para o qual o teste foi desenhado.

## 3. Como o estrato difícil foi montado e verificado
1. 79 domínios oficiais × 20 caminhos típicos de golpe = 1.231 URLs candidatas.
2. **Teste anti soft-404:** 18 domínios responderam 200 a um caminho inexistente (devolvem a home ou uma busca); para eles, nenhum caminho foi aceito.
3. **Verificação ao vivo:** HTTP < 400, resposta HTML e **domínio registrável inalterado** após os redirecionamentos → 135 URLs.
4. **Relevância pelo texto:** a página precisa conter a palavra do caminho ≥ 3 vezes (ex.: `/pix` exige "pix") → **92 URLs**, para não aceitar páginas que só "respondem 200".
5. No máximo 2 a 4 URLs por domínio, na ordem de preferência dos caminhos → **71 selecionadas** (alvo era 75; o número oscila de 70 a 74 entre execuções porque os sites mudam).

## 4. Estrato popular: exclusões registradas
De 320 domínios `.br` examinados no ranking:
| Motivo | Domínios |
|---|---|
| Fora do ar, ou redirecionou para outro domínio registrável | 108 (34%) |
| Excluído por nome (adulto/pirataria explícitos) | 6 |
| Excluído pelo conteúdo da página (adulto/pirataria) | 1 |

Dos 320, 80 foram aceitos (a última, `gocase.com.br`, foi descartada para fechar exatamente 150).

### O filtro de adulto e pirataria (decisão e erros corrigidos)
- **Adulto e pirataria são excluídos** porque não é adequado publicar sites explícitos como "benignos" num dataset acadêmico aberto
  (CC-BY). Efeito numérico pequeno: 7 de 300 candidatos (2,3%).
- **Apostas reguladas NÃO são excluídas.** Elas são legais no Brasil e usam o vocabulário que o léxico BR penaliza ("ganhe", "prêmio",
  "bônus", "resgate"); removê-las esconderia falsos positivos reais e baixaria artificialmente a taxa de FP.
- **Erro meu, corrigido (08/10/2026):** a primeira versão do filtro bloqueava por trechos do nome e **excluiu por engano
  `riovagas.com.br`, que é um site de empregos**, além de deixar passar sites adultos. O filtro por trecho ainda bloquearia
  `transparencia.gov.br` ("trans"), Betim ("bet") e apostilas ("apost"). Foi trocado por trechos longos e inequívocos, palavras
  curtas só como palavra inteira do host e checagem do conteúdo; testado com 16 casos (inclui os falsos positivos conhecidos).
  Na versão final, `riovagas.com.br` está **incluído**.

## 5. Resultado
| Item | Valor |
|---|---|
| Total | **150** (71 difíceis + 79 populares) |
| Domínios distintos | 105 |
| URLs repetidas / já presentes nas 1.890 existentes | 0 / 0 |
| TLDs | `.com.br` (120), `.gov.br` (17), `.jus.br` (7), `.com` (2), `.bradesco` (2), `.mil.br` (1), outros |
| `idioma_conteudo` | `pt-BR` 146, `pt` 2, `desconhecido` 2 |
| Certificado "inválido" na captura | 4 (sites legítimos com cadeia incompleta; ver falso positivo de SSL em `prints-do-sistema.md`) |
| Fonte (`source`) | `manual` (difíceis) e `tranco` (populares): ambas reconhecidas como **benignas** pelo `collect-dataset.ts` |

Grupo **benignas BR** completo: 150 iniciais (125 populares + 25 curadas) + 150 novas = **300**.

## 6. Limites (para a seção de ameaças à validade)
- **Seleção automática, sem curadoria manual de todas as URLs.** A relevância pelo texto é uma heurística (≥ 3 ocorrências). Revisar uma
  amostra de 10% a 20% antes de publicar e registrar o resultado.
- **O estrato popular segue a ordem do ranking**, não um sorteio: favorece sites grandes. O ranking Tranco muda diariamente; para
  reproduzir, registrar a data da coleta (08/10/2026).
- **A lista é do dia:** páginas legítimas mudam e saem do ar (34% dos candidatos populares já não serviam).
- **O estrato difícil depende de eu ter escolhido os 79 domínios** (bancos, governo, varejo, telecom, seguros): não é uma amostra
  aleatória de todo o ecossistema. Os domínios estão listados no código e podem ser citados como apêndice.
- **Sem leitura de JavaScript:** páginas que só mostram conteúdo por JS podem falhar na relevância e ficar de fora.
- O número do estrato difícil varia (70 a 74) entre execuções; o arquivo gravado é a referência.

## 7. Como reproduzir
```bash
python -m lupa_pipeline.fetch_benign_br --hard 75 --popular 80   # gera benign_br_extra_export.csv
```
O `collect-dataset.ts` repassa as colunas `benign_stratum` e `idioma_conteudo` ao CSV final de resultados.
