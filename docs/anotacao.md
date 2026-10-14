# Anotação do Lupa-BR Dataset: protocolo, o que é automático e o que precisa de gente

Preparado em 13/10/2026. Atende ao Quadro 5 do PTG (esquema de anotação) e à meta de **kappa de Cohen ≥ 0,75** sobre **10% do dataset** por
**dois anotadores independentes** (PTG 3.4). Código: `lupa_pipeline/build_annotation_sheets.py`, `annotation.py`, `kappa.py`.

## 1. Campos do Quadro 5: quem preenche
| Campo do PTG | Quem preenche | Como |
|---|---|---|
| `url` | automático | do conjunto |
| `label` (phishing/benigna) | automático (rótulo de origem) | maliciosas vêm de feeds; benignas de listas curadas. **Validado por humanos na amostra** |
| `fonte_coleta` | automático | coluna `source` |
| `data_observacao` | automático | data da coleta |
| `tld` | automático | extraído da URL |
| `idioma_conteudo` | automático | `content.py` (só onde a página responde; fora do ar = `indisponivel`) |
| `features_lexicas` | automático | **o próprio modelo léxico BR do Lupa** (`lexicalBR.ts`): score e sinais detectados |
| `vetor_distribuicao` | automático = `desconhecido` | feeds públicos não informam por onde o link circulou; só as denúncias de usuários trazem isso |
| `tipo_golpe` | **humano** na amostra; sugestão automática nas demais | ver seção 3 |
| `marca_impersonada` | **humano** na amostra; sugestão automática nas demais | ver seção 3 |

Resultado automático para as 1.200 URLs: `lupa_pipeline/anotacao/dataset_auto_anotado.csv`.

## 2. Amostra de anotação humana (120 URLs, 10%)
Estratificada e sorteada com seed fixa (reprodutível): **60 maliciosas** (30 BR + 30 internacionais; em cada grupo 20 vivas e 10 fora do ar) e **60 benignas**
(30 BR, sendo 15 do estrato `institucional_dificil`, e 30 internacionais). As benignas funcionam como **controle**: sem elas, quem anota tenderia a marcar tudo como golpe.
Cada anotador recebe uma planilha com **os mesmos itens em ordem diferente**, e **não vê** o grupo, o rótulo de origem, as sugestões automáticas nem a pontuação do Lupa.

O que cada anotador responde por URL: **É phishing/golpe?** (sim, não, não-sei), **Visa o Brasil?** (sim, não, indeterminado), **Tipo de golpe**, **Marca imitada**,
**Confiança** e observações. Tempo estimado: 1 a 1,5 min por item → **2 a 3 horas** por pessoa.

### Segurança de quem anota
As URLs aparecem como **texto** (nunca como link) e as planilhas gravam tudo como texto puro (uma página não consegue injetar fórmula no Excel). A instrução é
**não abrir** as URLs; julga-se pela URL e por um trecho do texto da página, lido sem executar JavaScript. As colunas de leitura são protegidas (sem senha).

## 3. Limite importante: as sugestões automáticas são fracas (medido)
Como as maliciosas independentes foram escolhidas por **país de hospedagem** e não por vocabulário, a maioria das URLs **não tem sinal brasileiro na própria URL**.
Nas 600 maliciosas: tipo de golpe sugerido = `outro` em **538 (90%)**; marca sugerida em **88 (15%)**. Portanto:
- **`tipo_golpe` e `marca_impersonada` só têm anotação confiável na amostra de 120.** Nas demais, são sugestões e devem ser tratadas como tal (campo `*_sugerido`).
- A concordância entre as sugestões e o consenso humano da amostra será **reportada** (`kappa.py`), como medida da qualidade da anotação automática.
- Texto para o TG: *"A anotação rica (tipo de golpe e marca) foi feita manualmente em uma amostra estratificada de 10% e usada para validar as sugestões automáticas; os
  demais registros contêm os campos objetivos e as sugestões, identificados como tal."* Isso é menos que "cada URL receberá anotação rica" (PTG 3.4): declarar como desvio.

## 4. Fluxo
1. Entregar a planilha **A** a você e a **B** à segunda pessoa (pasta `Anotacao_Lupa`, fora do Docker). Anotar **sem conversar**.
2. Devolver as duas planilhas preenchidas; colocá-las em `lupa_pipeline/anotacao/preenchidas/` (mesmos nomes).
3. Rodar `docker compose run --rm pipeline lupa_pipeline.kappa`: gera `resultado_kappa.md` (para o TG) e `divergencias.csv`.
4. Os dois resolvem as **divergências** juntos (coluna "consenso"); o consenso vira o rótulo final da amostra.
5. Se o kappa do campo principal ficar < 0,75: revisar as instruções nos casos divergentes e **reanotar só os divergentes**, registrando as duas rodadas.

## 5. Limites (ameaças à validade)
- Só 120 itens: o intervalo de confiança do kappa é largo; reportar também a concordância observada.
- A segunda pessoa não é especialista: declarar o perfil (formação e familiaridade com golpes digitais).
- Páginas fora do ar (um terço das maliciosas da amostra) só têm a URL para julgar: ficam com mais "não-sei" e confiança baixa.
- O rótulo de origem das maliciosas (feeds) tem ruído (ex.: links de redirecionamento legítimos marcados como phishing); a amostra mede isso.

## 6. O que a leitura de idioma das 1.200 URLs mostrou (para o TG)
`idioma_conteudo` preenchido em 1.200 de 1.200 (fora do ar ou sem resposta = `indisponivel`).
| Grupo | Fora do ar / sem resposta | Português | Inglês | Espanhol | Outros |
|---|---|---|---|---|---|
| Maliciosas BR | 184 | 59 (pt-BR) | 32 | 15 | 10 |
| Maliciosas internacionais | 128 | 0 | 98 | 14 | 60 |
| Benignas BR | 44 | 237 | 4 | 0 | 15 |
| Benignas internacionais | 126 | 27 (16 pt-BR + 11 pt) | 129 | 0 | 18 |
- **Hospedagem no Brasil não é golpe em português:** das maliciosas BR que responderam, só **59 de 116 (51%)** estão em português; o resto está em inglês (32) ou espanhol (15), em geral
  sites comprometidos de empresas brasileiras servindo kits em outro idioma. Isso sustenta a decisão de **anotar "visa o Brasil?"** em vez de presumir pela hospedagem.
- **`ben_intl` não é puramente estrangeiro:** 27 das benignas "internacionais" respondem em português (sites brasileiros em domínios `.com`), e **126 (42%) não responderam à nossa leitura** (grandes sites bloqueiam
  robôs). Declarar como limitação do grupo, que já é fraco por ser o topo do Tranco.
