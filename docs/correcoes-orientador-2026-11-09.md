# Correções do orientador (09/11/2026)

Arquivo do Prof. Marlon: [Correcoes_TG_Lupa_Luiz.pdf](Correcoes_TG_Lupa_Luiz.pdf). Cópia com a coluna OK marcada:
[Correcoes_TG_Lupa_Luiz_marcado.pdf](Correcoes_TG_Lupa_Luiz_marcado.pdf).
Resultado: [TG_Lupa_rascunho_v4.docx](TG_Lupa_rascunho_v4.docx) e `.pdf` (60 páginas).

**Como o v4 foi feito:** o gerador `build.js` usado até o v3 ficava na pasta temporária da sessão e foi apagado (~03/11).
O v4 foi produzido editando o `document.xml` do v3 com [`tg-fonte/patch_v4.py`](tg-fonte/patch_v4.py)
(`python patch_v4.py document.xml saida.xml --siglas`), e o Word atualizou o sumário e exportou o PDF.
A partir daqui, o `.docx` v4 é a fonte do texto: as próximas edições podem ser feitas direto nele.

| Nº | Correção | O que foi feito |
|---|---|---|
| 1 | Palavras-chave (máx. 3) | "encurtador de URL; phishing; threat intelligence." e as mesmas no abstract |
| 2 | LAMMOGLIA | Corrigido na capa e na folha de rosto |
| 3 | Considerações finais | Deixou de ser 3.5: virou CONSIDERAÇÕES FINAIS (Título 1, sem número, nova página); Organização dos capítulos e sumário ajustados |
| 4 | Tabela x Quadro | Quadros 1 a 6 (antigas Tabelas 1, 2, 5, 7, 8, 9), Tabelas 1 a 8 (antigas 3, 4, 6, 10 a 14), Lista de Quadros criada, 46 chamadas e legendas renumeradas (com artigo: "o Quadro", "no Quadro"); tabelas numéricas com laterais abertas |
| 5 | Referências ao PTG | 2.3.1, 2.3.2 e 2.3.4 sem citar Quadro/figura do projeto; os tetos aparecem como "revisados em relação ao planejamento inicial" com os valores da Tabela 1 |
| 6 | Regra de piso | 2.3.2: definida em 07/10/2026, antes da coleta (14 a 17/10), sem alteração de parâmetros durante ou depois; 2.3.5 amarrado a isso |
| 7 | Cinco x seis fontes | "Seis fontes" em todo o texto, sempre as mesmas; 2.2 diz que PhishTank/URLhaus é uma fonte composta; Objetivo 1 ajustado |
| 8 | Acurácia geral | Tabela 5 e texto do 3.2.1: benignas 99,8% (484 de 485), maliciosas 15,0% (60 de 399) |
| 9 | P95 | Explicado na 1ª vez (2.5) e na Tabela 4 (3.2.1) |
| 10 | Conceitos-chave | Título 1.1 e texto |
| 11 | Fonte primária | FBSP/Datafolha (ago. 2025), p. 15 e 17: 24.076.168 vítimas (14,3%), R$ 28,8 bi; citado na Introdução e no 1.3 e incluído nas Referências; a notícia do Senado ficou como apoio. Os 28 milhões da ADDP não têm documento primário acessível: mantido como dado de imprensa |
| 12 | Siglas | Retiradas as não usadas (CC-BY, FN, GSB, REST, VT) e as usadas uma vez (FP, LGPD, SHAP, TG), que passaram a vir por extenso no texto |

**Divergência com o modelo de 2022:** o `Modelo TG ADS 2022 v1.doc` desta pasta numera "3.5 Considerações finais" e chama os
comparativos de "Tabela". Seguiu-se o orientador (itens 3 e 4), que se baseia no Manual (4.1.1.8) e no modelo atual do curso.

**Ainda falta (Próxima entrega):** link do repositório com README (como subir e rodar a avaliação), dataset publicado no Zenodo,
slides no modelo do TG e ensaio cronometrado de até 10 minutos.
