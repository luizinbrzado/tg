# Sugestões para a apresentação do TG Lupa (até 10 minutos)

Base da análise (lida em 25/11/2026): `TG_Lupa_rascunho_v4.pdf` (60 páginas), `Apresentacao_TG_Lupa.pptx` (21 slides e notas de fala),
o arquivo de correções do Prof. Marlon (`Correcoes_TG_Lupa_Luiz.pdf`, Parte 3 "Para a banca"), `DECISIONS.md`, `o-que-falta.md`,
a auditoria PTG × implementação, os resultados (`resultado_ab.md`, `resultado_kappa.md`), o dataset publicado e trechos do código.

Arquivo complementar: [perguntas-e-respostas-banca.md](perguntas-e-respostas-banca.md) (banco de perguntas com respostas de 30 s).

> **Aplicado em 25/11/2026** em [Apresentacao_TG_Lupa_v2.pptx](Apresentacao_TG_Lupa_v2.pptx) (20 slides), gerado por [aplicar_sugestoes.py](aplicar_sugestoes.py) a partir do original, que não foi alterado. Decisões do autor: arquitetura redesenhada, sem linha de IA no slide, card "60 de 61" nos resultados e **nenhum slide de reserva** (as respostas ficam de cabeça). Os slides 7, 12 e 13 do original saíram do deck. Fica com você: os ensaios cronometrados.
>
> **Ajustes finais do orientador (27/11/2026):** TG v5 em [tg-final/](tg-final/) com "Fonte: Autor do trabalho (2026)" nas 31 fontes;
> nos slides, as fontes passaram a citar o quadro, a tabela ou a figura do TG (o slide 7 é mesmo o Quadro 2, de ferramentas); falas
> reescritas em linguagem de TI do dia a dia, ~8:32 a 135 palavras por minuto. Roteiro e respostas nesse tom: [roteiro-de-fala.md](roteiro-de-fala.md).
> As falas e tempos da seção 3 abaixo são da versão anterior; valem as do roteiro.
>
> **Versão no modelo 2026 (período eleitoral):** [Apresentacao_TG_Lupa_v3.pptx](Apresentacao_TG_Lupa_v3.pptx), 16:9, só com os slides
> de fundo branco do modelo, gerada do v2 por [migrar_modelo.py](migrar_modelo.py) (conteúdo ampliado 1,2x e centralizado; notas mantidas).

---

## 0. Resumo: as 12 mudanças, em ordem de prioridade

| # | Mudança | Por quê | Esforço |
|---|---|---|---|
| 1 | **Trocar "Conclusão: o sinal está no conteúdo"** (slides 16 e 19) por "explicação provável" | O TG diz, na 3.2.5, que é "explicação provável, não testada". O slide afirma mais do que o texto. É a primeira coisa que um avaliador atento aponta | 2 min |
| 2 | **Pôr os denominadores nos números** do slide 16 ("7,7%: 14 de 181 analisáveis") | Sem eles, a primeira pergunta é "por que 181 e não 300?" | 5 min |
| 3 | **Mostrar o caso 48 → 80** no slide de pontuação | Responde antes da pergunta 4 do orientador ("o piso foi criado depois de ver um resultado?") e é a melhor história do trabalho | 15 min |
| 4 | **Criar um slide de limitações** (decaimento, ruído de rótulo, VirusTotal em 24% dos hops, execução única) | O defeito do VirusTotal não aparece em nenhum slide, mas está no TG (3.2.4); a banca que leu vai perguntar. Dito por você, vira rigor; perguntado, vira falha | 15 min |
| 5 | **Dizer a precisão:** das 61 URLs marcadas como risco, 60 vinham dos grupos maliciosos | É o argumento mais forte contra "7,7% não serve para nada" (pergunta 2 do orientador) e não aparece nos slides | 2 min |
| 6 | **Tirar os slides 12 (casos de uso) e 13 (MER)** | Juntos custam 30 s e não respondem a nenhuma pergunta de pesquisa; estão no TG (Figuras 2 e 4) se a banca perguntar | 5 min |
| 7 | **Juntar os slides 7 e 8** (trabalhos relacionados + quadro) | O quadro já diz o que a lista diz; economiza ~25 s | 5 min |
| 8 | **Estudar os 14 temas da seção 5** (sem slides de reserva, por decisão do autor) | É o jeito de "não ter gaps" sem gastar tempo de apresentação | 1 a 2 h |
| 9 | **Completar a lista de referências** (Gochhait, Guarizi, Landis e Koch, Le Pochat) | Os slides citam autores que não estão no slide de referências | 5 min |
| 10 | **Simplificar o diagrama de arquitetura** (slide 10) | No projetor, o texto do diagrama fica com ~5 pt: ilegível | 20 min |
| 11 | **Numerar os slides** | A banca vai dizer "volta no slide 14"; sem número, você perde tempo procurando | 2 min |
| 12 | **Enviar o repositório ao GitHub antes da banca** (`git push`) | O `main` local está **54 commits à frente** do `origin/main`; quem abrir o GitHub não vê o README final nem a avaliação | 1 min |

O conteúdo da apresentação está bom e fiel ao TG. Quase tudo acima é de precisão, tempo e prevenção de perguntas, sem refazer nada.

---

## 1. Diagnóstico

### O que já está muito bom (manter)
- **Segue a estrutura do TG** (Introdução, Cap. I, II, III, Considerações finais), como o orientador pediu ("slides no modelo do TG").
- **Assume o resultado negativo sem rodeio** (slides 16, 17 e 19). O orientador escreveu que banca boa valoriza isso. Não suavize.
- **Tabela de metas × resultados** (slide 17): mostra cada meta do projeto confrontada. Poucos TGs fazem isso.
- **Notas de fala completas**, com tempo e acumulado em cada slide.
- **Números conferem com o TG** (conferi slide a slide: 24 mi, R$ 28,8 bi, 29,6%, 7,7%, 21,1%, 0,0 pp, 61,5%, 99,8%, 15,0%, 83 a 89 s, 73,9%, 0,88, 85,8, 102 testes, 80,3%).
- **Visual limpo e coerente** com o modelo da Fatec (cabeçalho, rodapé de logos, vermelho e azul).

### Os três riscos reais
1. **Tempo.** As notas somam **1.145 palavras**. Lidas a 130 palavras por minuto, dão **8,8 min**; com 21 trocas de slide, pausas e o nervoso
   da banca, a apresentação real tende a ficar entre **9,5 e 10,5 min**. Não sobra margem. A meta deve ser **8:30 de fala** com o
   conteúdo novo, ou seja, cortar ~1 min do que existe para pôr o que falta.
2. **Afirmações mais fortes que o TG** (seção 4 abaixo). A banca compara slide e texto. Onde o slide é mais categórico, a pergunta vem.
3. **Lacunas que o orientador já previu.** Das 8 perguntas da Parte 3 do arquivo de correções, os slides atuais respondem bem a 3
   (hipótese, 7,7%, piso); parcialmente a 2 (SUS por imagens, VirusTotal × Lupa); e **não tocam** em 3 (defeito do VirusTotal,
   ruído dos rótulos do dataset, uso de IA).

| Pergunta do orientador (Parte 3) | Hoje nos slides | Com as mudanças |
|---|---|---|
| 1. A hipótese não se confirmou: deu errado? | slide 16 e 19 | idem, com "explicação provável" |
| 2. 7,7% serve para alguma coisa? | parcial (0% de FP) | + precisão 60 de 61 |
| 3. Por que não corrigiu o bug do VirusTotal? | **ausente** | slide de limitações (pior caso) |
| 4. O piso foi criado depois de ver um resultado? | slide 11 (data) | + caso 48 → 80 no mesmo slide |
| 5. Diferença entre o Lupa e colar no VirusTotal? | implícita no quadro | uma frase na fala do quadro |
| 6. O que o SUS por imagens mede? | "piloto, por imagens" | idem + resposta A6 treinada |
| 7. Como garante que o dataset não tem legítima como maliciosa? | **ausente** | limitações ("rótulos sinalizados") |
| 8. O que foi do Claude/ChatGPT e o que é seu? | **ausente** | resposta treinada (ver arquivo de perguntas); linha opcional no slide 9 |

---

## 2. Roteiro proposto (cronometrado)

Tempo de fala com as notas revisadas da seção 3 (a ~130 palavras por minuto). Os números entre parênteses são os slides atuais.

| Novo | Atual | Slide | O que muda | Fala | Acumulado |
|---|---|---|---|---|---|
| 1 | 1 | Capa | nada | 15 s | 0:15 |
| 2 | 2 | Estrutura | não falar; só passar | 3 s | 0:18 |
| 3 | 3 | Contexto e relevância | "só verificam" → "verificam na criação" | 40 s | 0:58 |
| 4 | 4 | Problema de pesquisa | nada | 25 s | 1:23 |
| 5 | 5 | Hipótese e objetivos | "validado" → "testado" | 20 s | 1:43 |
| 6 | 6 | Conceitos-chave | fala mais curta | 20 s | 2:03 |
| 7 | 7 + 8 | Trabalhos relacionados e quadro | slide 7 sai; o quadro fica, com uma linha dos acadêmicos | 35 s | 2:38 |
| 8 | 9 | Natureza e padrões da pesquisa | "experimento reprodutível" → "ambiente reprodutível" | 25 s | 3:03 |
| 9 | 10 | Arquitetura | diagrama simplificado | 25 s | 3:28 |
| 10 | 11 | Pontuação por hop e piso | + recortes 48 → 80 | 40 s | 4:08 |
| — | 12 | Casos de uso | **sai** (Figura 2 do TG) | 0 s | |
| — | 13 | Modelo entidade-relacionamento | **sai** (Figura 4 do TG) | 0 s | |
| 11 | 14 | Experimento e testes | + "seleção sem circularidade" | 30 s | 4:38 |
| 12 | 15 | O sistema: três telas | nada | 25 s | 5:03 |
| 13 | novo | Análise por hop na prática | cadeia real de 7 hops (Figura 12) e denúncia (Figura 13) | 25 s | 5:28 |
| 14 | 16 | Resultados do experimento | denominadores, precisão, "explicação provável" | 50 s | 6:18 |
| 15 | 17 | Metas × resultados | + mediana do tempo; nota na cobertura | 30 s | 6:48 |
| 16 | 18 | Usuários e anotação | nada | 25 s | 7:13 |
| 17 | novo | Limitações e ameaças à validade | novo (TG 3.3) | 25 s | 7:38 |
| 18 | 19 | Considerações finais | "provavelmente no conteúdo"; contribuições | 45 s | 8:23 |
| 19 | 20 | Referências | completar | 3 s | 8:26 |
| 20 | 21 | Obrigado | + link do repositório e DOI | 4 s | **8:30** |

**Folga: 1:30** para trocas de slide, pausas e respiração. É a folga certa: com nervoso, quase todo mundo fala mais e não menos.

**Pontos de controle no ensaio** (olhe o cronômetro nestes slides):
- ao entrar no slide 8 (Natureza): **3:00** ou menos;
- ao entrar no slide 14 (Resultados): **5:30** ou menos;
- ao entrar no slide 18 (Considerações finais): **7:45** ou menos.

**Se o ensaio passar de 9:30, corte nesta ordem:**
1. Slide 13 (cadeia de 7 hops) sai do deck (−25 s).
2. Slide 6 (Conceitos-chave): mostrar e dizer uma frase só (−10 s).
3. Slide 17 (Limitações): fundir com as Considerações finais, em uma frase: "as limitações principais estão no TG, seção 3.3" (−20 s). Só faça este corte em último caso: é ele que fecha as perguntas 3 e 7 do orientador.

**Não corte** o caso 48 → 80, os denominadores nem a precisão: são eles que evitam as perguntas mais prováveis.

---

## 3. Slide a slide: o que mudar e a fala revisada

As falas abaixo substituem as notas atuais. Estão escritas para serem ditas, não lidas; treine até sair com as suas palavras.

### Slide 1. Capa (15 s)
**Manter.**
> Boa noite. Sou o Luiz Gustavo e vou apresentar o Lupa: um encurtador de links que, antes de redirecionar quem clica, analisa cada salto do link com seis fontes de segurança, pensado para os golpes brasileiros. Orientação do Prof. Marlon.

### Slide 2. Estrutura (3 s)
**Manter** (o modelo do TG costuma pedir), mas **não falar** sobre ele: "Sigo a estrutura do trabalho." e avance.

### Slide 3. Contexto e relevância (40 s)
**Mudar:**
- "Encurtadores comerciais (Bitly, Rebrandly) **só** verificam o link no momento em que ele é criado" →
  "Encurtadores comerciais (Bitly, Rebrandly) verificam o link **na criação**, segundo a documentação pública". O "só" convida a pergunta
  "como você sabe que eles não verificam depois?", e o TG não afirma isso.
- Opcional: no texto do terceiro marcador, trocar "foi estudada com dados em inglês" por "foi estudada **sobretudo** com dados em inglês" (o TG diz "dominada pelo vocabulário em inglês").

> Em doze meses, 24 milhões de brasileiros caíram em golpes com Pix ou boleto falso, com prejuízo de 28,8 bilhões de reais, segundo a pesquisa Datafolha para o Fórum Brasileiro de Segurança Pública. Quase 30% desses golpes começam no WhatsApp. E o link encurtado esconde justamente o domínio, que é o principal sinal de alerta. Os encurtadores comerciais verificam o link quando ele é criado, as ferramentas que seguem cada salto são avulsas, e a detecção por palavras da URL foi estudada sobretudo em inglês. O trabalho parte dessa lacuna.

### Slide 4. Problema de pesquisa (25 s)
**Manter.**
> Três perguntas guiaram o trabalho. Primeira: dá para colocar a análise de cada salto dentro do próprio encurtador? Segunda: um vocabulário de golpe brasileiro melhora, de forma mensurável, a detecção de URLs maliciosas brasileiras? Terceira: como proteger no risco crítico sem depender de a pessoa ler o aviso, e só informar quando o risco é baixo?

### Slide 5. Hipótese e objetivos (20 s)
**Mudar:** no card 2, "Vocabulário PT-BR, 30 marcas e typosquatting, **validado** em experimento" → "**testado** em experimento".
O modelo foi testado e não confirmou a hipótese; "validado" sugere o contrário e contradiz o slide de resultados.
> A hipótese mensurável era: o léxico brasileiro aumentaria a detecção das maliciosas brasileiras em pelo menos 8 pontos percentuais, com menos de 5% de falsos positivos. Os objetivos foram três: o sistema, o modelo de ameaças testado em experimento e um dataset público.

### Slide 6. Conceitos-chave (20 s)
**Mudar (opcional):** "Fontes divergem e têm ruído (Choo et al., 2023): combinar várias é mais confiável" →
"Fontes divergem e têm ruído (Choo et al., 2023): por isso o Lupa **agrega** várias". O TG diz que a divergência "justifica estratégias formais
de agregação"; "mais confiável" é uma conclusão que o artigo não mede.
> Quatro conceitos sustentam o trabalho: a cadeia de redirecionamento, em que cada salto é um hop; o golpe brasileiro, com vocabulário próprio; a agregação de várias fontes, porque elas divergem entre si; e a fricção adaptativa, em que o obstáculo cresce com o risco.

### Slide 7. Trabalhos relacionados e quadro comparativo (35 s) — atuais 7 e 8
**Mudar:** apresentar só o **quadro** (slide 8 atual). Acima ou abaixo da tabela, uma linha: "Acadêmicos brasileiros mais próximos
(PhishKiller, Piracema, Phishing Guardian): classificadores, proxies ou bases, não encurtadores." O slide 7 atual sai.
> Na literatura, os trabalhos brasileiros mais próximos, como PhishKiller, Piracema e Phishing Guardian, são classificadores, proxies ou bases de dados, e não encurtadores. No mercado, o quadro mostra a lacuna: quem encurta não analisa cada salto, e quem analisa cada salto não encurta. Colar a URL no VirusTotal, por exemplo, é voluntário e olha um salto só. O Lupa junta as cinco colunas.

(A frase do VirusTotal responde de antemão à pergunta 5 do orientador.)

### Slide 8. Natureza e padrões da pesquisa (25 s) — atual 9
**Mudar:** "Tudo em contêineres Docker: **experimento reprodutível**" → "Tudo em contêineres Docker: **ambiente reprodutível**".
O próprio TG lista "execução única: as fontes externas mudam com o tempo" como ameaça à validade; repetir a coleta não daria os mesmos números.
**Opcional (pergunta 8 do orientador):** uma linha pequena no rodapé do card "Estatística e ambiente":
"Uso de IA declarado na seção 2.2 (apoio em código e redação; classificação da anotação feita pelos anotadores)."
Só inclua se você estiver confortável em detalhar quando perguntarem. A resposta está pronta no arquivo de perguntas (pergunta A8).
> É uma pesquisa aplicada, porque gera produto, com delineamento experimental. A única variável manipulada é o léxico: ligado, a condição A, ou desligado, a condição B, sobre as mesmas URLs e as mesmas respostas das fontes. Usei intervalo de Wilson para as proporções, McNemar para os pares A e B e kappa de Cohen para a anotação.

### Slide 9. Arquitetura (25 s) — atual 10
**Mudar:** o diagrama do TG tem texto pequeno demais para projetor. Duas opções:
- (recomendada) redesenhar em **cinco caixas grandes**, numeradas como o fluxo da fala:
  `1 Criador → API Express` · `2 Fila (Redis + BullMQ)` · `3 Worker: segue os hops e consulta 6 fontes` · `4 PostgreSQL (score por hop em JSONB)` · `5 Visitante → página de preview com fricção`;
  o diagrama original fica no TG (Figura 1);
- (rápida) manter o diagrama e sobrepor cinco círculos numerados grandes nos pontos do fluxo.
> O criador envia a URL; a API grava o link como pendente e coloca a análise numa fila. Um worker segue a cadeia sem executar JavaScript, até 15 saltos, e consulta as seis fontes em cada um. Quem clica no link curto cai na página de preview, com a tela de fricção do nível de risco. Tudo roda em contêineres Docker.

### Slide 10. Pontuação por hop e piso (40 s) — atual 11
**Mudar:** no lugar do quadro de texto "Piso por evidência definitiva", pôr o **antes e depois** com os recortes que já existem em
`tg/docs/img/`: `score-aditivo-fontes-recorte.png` (48, baixo) → seta → `score-piso-fontes-recorte.png` (80, crítico), com a legenda
"Mesmas respostas das fontes: 48 (baixo) → 80 (crítico)". As três regras do piso podem ficar em uma linha embaixo.
Trocar "Tetos e pisos definidos antes da coleta (07/10/2026)" por
**"Piso definido em 07/10, antes da coleta (14 a 17/10). Nenhum parâmetro mudou depois."**
(Os tetos vêm do projeto, revisados antes; a data de 07/10 é a do piso.)
> Cada hop recebe a soma das seis fontes, com tetos fixos, limitada a 100. Nos testes, um phishing real e ativo saiu com 48 pontos, risco baixo, mesmo com Safe Browsing e urlscan no máximo: a soma tratava como indício o que é veredito. Por isso criei o piso: se uma lista curada acusa, o hop vai a 80, crítico. A regra foi definida em 7 de outubro, uma semana antes da coleta, e nenhum parâmetro mudou depois. O link fica com o pior hop: a cadeia vale o elo mais fraco.

Cuidado: as duas capturas mostram o teto do urlscan como "20/15" (defeito de exibição já corrigido, explicado no TG, 3.1). Se usar os
recortes, saiba explicar; ou recorte só a linha do score.

### Slide 11. Experimento e testes (30 s) — atual 14
**Mudar:** no card "Maliciosas BR", trocar "hospedagem no Brasil, sem filtro por palavras" por
"hospedagem no Brasil, **sem filtro por palavras (evita circularidade)**". É a palavra que a banca de metodologia procura.
> Foram quatro grupos de 300 URLs. As maliciosas brasileiras foram escolhidas pelo país de hospedagem, e não pelas palavras da URL, para não favorecer o léxico. As benignas brasileiras incluem 71 páginas difíceis, de bancos e do governo, com caminhos como /pix e /boleto. A coleta foi de 14 a 17 de outubro, e o backend tem 102 testes automatizados, com 80% de cobertura.

### Slide 12. O sistema: três telas (25 s) — atual 15
**Manter.** Saiba responder (arquivo de perguntas, seção E):
- a prévia da tela crítica é uma **imagem estática** gerada pelo urlscan em sandbox, não o site ao vivo;
- o exemplo de risco **baixo** é o `fatecid.com.br`, que perdeu 3 pontos no WHOIS/SSL porque o certificado não cobre o `www` (nome divergente). A banca é da Fatec Indaiatuba: é provável que alguém note.
> Estas são as telas que o visitante vê antes de ser redirecionado. No crítico, o acesso é bloqueado, sem botão de seguir. No alto, o botão "Prosseguir mesmo assim" só aparece depois de cinco segundos. No baixo, a pessoa vê as informações e segue direto. Em qualquer nível dá para denunciar.

### Slide 13. NOVO: análise por hop na prática (25 s)
**Conteúdo:** Figura 12 do TG (`tg/docs/img/tela-detalhe-hops-whatsapp-2026-10-21.png`) grande, e a Figura 13 (painel de denúncia,
`tela-denuncia-painel-2026-10-21.png`) pequena ao lado. Título: "Análise por hop na prática". Legenda: "Cadeia real de 7 hops: cada salto
analisado; nenhuma fonte acusou (3 pontos, falso negativo). A denúncia vai para revisão humana e não altera o score."
**Por que:** o diferencial do trabalho é "por hop", e hoje ele só aparece em diagrama. Este slide mostra o sistema funcionando, mostra
um erro com honestidade e justifica a denúncia em qualquer nível. Se o tempo apertar, é o primeiro a sair.
> Aqui, a análise por hop numa cadeia real de sete saltos: um link de feed de phishing que passa por três domínios e termina numa conversa do WhatsApp. Cada salto foi analisado, mas nenhuma fonte acusou: 3 pontos, um falso negativo. É para esse caso que a denúncia existe em qualquer nível; ela vai para revisão humana e não altera o score.

### Slide 14. Resultados do experimento (50 s) — atual 16
**Mudar:**
- **Denominadores** sob cada número:
  "0,0% falsos positivos em benignas BR · **0 de 276**" · "7,7% detecção de maliciosas BR · **14 de 181 analisáveis**" ·
  "21,1% detecção de maliciosas internacionais · **46 de 218**" · "0,0 pp ganho do léxico (meta: 8 pp) · **McNemar p = 1,0**".
- Uma linha de rodapé: "Analisáveis = URLs que responderam (884 de 1.200); as demais estavam fora do ar (principalmente DNS)."
- **Quinto número (recomendado):** "**60 de 61** URLs marcadas como risco vinham dos grupos maliciosos". Fonte: soma da Tabela 4
  (14 + 46 detecções; 0 + 1 falso positivo). Não é uma métrica nova, é a leitura da tabela; diga "calculado da Tabela 4" se perguntarem.
- Último marcador: "**Conclusão:** o sinal brasileiro está no conteúdo da página, e não no texto da URL." →
  "**Explicação provável (não testada):** o sinal está no conteúdo da página, e não no texto da URL."
- Primeiro marcador: "Muitas maliciosas brasileiras são sites legítimos invadidos" → "Na amostra, muitas maliciosas brasileiras são sites legítimos invadidos".
> Agora os resultados. Nas benignas brasileiras, zero falso positivo em 276 analisadas; e das 61 URLs que o Lupa marcou como risco, 60 vinham dos grupos maliciosos. Quando acusa, acerta. Mas a detecção foi baixa: 7,7% das maliciosas brasileiras, contra 21% das internacionais, o que reforça a motivação: as fontes globais cobrem pouco o golpe brasileiro. E o léxico não mudou nenhuma classificação: ganho zero, McNemar p igual a 1. A hipótese não se confirmou. A explicação provável é que muitas dessas URLs são sites legítimos invadidos, sem palavra de golpe na URL; só metade estava em português. O sinal deve estar no conteúdo da página.

### Slide 15. Metas × resultados (30 s) — atual 17
**Mudar:**
- Linha "Tempo de análise (P95)": resultado "83 a 89 s **(mediana 13 a 33 s)**".
- Linha "Cobertura por hop": nota curta "VirusTotal indisponível em 24% dos hops (ver Limitações)".
- Opcional: separar visualmente as quatro "atingida" das cinco "não atingida/parcial" (já estão em verde e vermelho; basta manter a ordem).
> Frente às metas do projeto: atingi falsos positivos, marcas mapeadas e kappa. Não atingi o ganho do léxico, os falsos negativos, a acurácia e o tempo. A acurácia de 61,5% esconde dois comportamentos: 99,8% nas benignas e 15% nas maliciosas. O tempo vem dos limites das APIs gratuitas: metade das URLs saiu em até 13 a 33 segundos, mas o P95 ficou perto de 85.

### Slide 16. Usuários e anotação (25 s) — atual 18
**Manter.** Opcional: no bloco do formulário, "Tela alta: 6 de 9 'arriscado', 3 de 9 'muito perigoso' (erro conservador)". É a resposta
para "os usuários diferenciam alto de crítico?".
> Nove pessoas fora da área de TI viram as três telas sem saber o nível. Ninguém seguiria nas telas crítica e alta, todos seguiriam na baixa, e o SUS foi 85,8. É um piloto, por imagens. Na anotação, dois anotadores classificaram 120 URLs às cegas, com kappa de 0,88.

### Slide 17. NOVO: limitações e ameaças à validade (25 s)
**Conteúdo** (quatro marcadores curtos, tirados da seção 3.3 do TG):
- **Decaimento:** 40% das maliciosas BR e 27% das internacionais já estavam fora do ar na avaliação.
- **Ruído nos rótulos dos feeds:** casos conhecidos sinalizados no dataset (coluna `rotulo_suspeito`), sem alterar o rótulo.
- **VirusTotal indisponível em 24% dos hops** (defeito para URLs novas + cota). Pior caso: somar 25 pontos em todos esses hops não muda nenhuma classificação.
- **Execução única** (14 a 17/10) e **pesos definidos a priori**, sem calibração depois dos dados.

Rodapé: "Demais limitações: TG, seção 3.3."
> As principais limitações: 40% das maliciosas brasileiras já estavam fora do ar; os feeds têm rótulos com ruído, que sinalizei no dataset; o VirusTotal ficou indisponível em 24% dos hops, mas, no pior caso, nenhuma classificação mudaria; e a execução foi única, porque as fontes mudam com o tempo.

### Slide 18. Considerações finais (45 s) — atual 19
**Mudar:**
- Card 2: "Sem ganho aplicado só à URL: hipótese não confirmada. **O sinal está no conteúdo.**" → "… hipótese não confirmada. **O sinal está provavelmente no conteúdo.**"
- Card 1: "Viável: cada link é analisado ao ser criado. O custo é o tempo (APIs gratuitas)." Manter.
- Faixa vermelha final: manter. Opcional: acrescentar "Contribuições: sistema funcional, experimento com resultado documentado, dataset público com DOI e piloto de usabilidade." se couber sem poluir.
> Respondendo às três perguntas. Primeira: sim, a análise por hop pode ser nativa do encurtador; o custo é o tempo das APIs gratuitas. Segunda: aplicado só à URL, o léxico não trouxe ganho, e a hipótese não se confirmou; o próximo passo é analisar o conteúdo da página. Terceira: a fricção em três níveis funcionou no piloto, e o piso garante o bloqueio quando uma lista confiável acusa. Em resumo: o Lupa quase não erra quando acusa, mas detecta pouco do golpe brasileiro recente. Faltam dados e sinais nacionais, e o Lupa-BR Dataset, público com DOI, é uma contribuição nessa direção.

### Slide 19. Referências (3 s) — atual 20
**Completar.** Os slides citam e o slide de referências não traz:
- GOCHHAIT, S. et al. URL shortener for web consumption: an extensive and impressive security algorithm. IJEECS, v. 35, n. 1, 2024. (slide 7)
- GUARIZI, B.; MASCARENHAS, D. M.; MORAES, I. M. Phishing Guardian. SBSeg 2025. (slide 7)
- LANDIS, J. R.; KOCH, G. G. The measurement of observer agreement for categorical data. Biometrics, 1977. (slide 9)
- LE POCHAT, V. et al. Tranco. NDSS 2019. (slide 14, "ranking Tranco")
- Opcional, por coerência: WILSON (1927), McNEMAR (1947), COHEN (1960), BROOKE (1996, SUS).
Se não couber, diminua a fonte ou divida em dois slides (no v2, a fonte foi para 10 pt). Mantenha a frase "Referências completas no TG".

### Slide 20. Obrigado (4 s) — atual 21
**Mudar:** acrescentar o **link do repositório** (`github.com/luizinbrzado/tg`) e o **DOI do dataset** (`10.5281/zenodo.23650677`).
Um QR code para cada um é opcional. Antes, faça o `git push` (item 12 do resumo) e confirme que o repositório está público.
> Obrigado. Fico à disposição para as perguntas.

---

## 4. Afirmações dos slides mais fortes que o TG

| Slide (atual) | Texto no slide | O que o TG diz | Sugestão |
|---|---|---|---|
| 3 | "Encurtadores comerciais **só** verificam o link no momento em que ele é criado" | "responderam ao problema com verificação na criação do link" (Bitly e Rebrandly, pela documentação pública) | "verificam o link na criação" |
| 5 | "**validado** em experimento" | o modelo foi testado e a hipótese não se confirmou | "testado em experimento" |
| 6 | "combinar várias é **mais confiável**" | "justifica estratégias formais de agregação" | "por isso o Lupa agrega várias" |
| 7 | "Encurtadores brasileiros: segurança restrita a HTTPS" | "nos encurtadores brasileiros **examinados pelo autor**" (cinco) | "nos 5 examinados" (ou dizer na fala) |
| 9 | "experimento **reprodutível**" | ameaça à validade "execução única"; o Docker torna o **ambiente** reprodutível | "ambiente reprodutível" |
| 11 | "**Tetos e pisos** definidos antes da coleta (07/10/2026)" | piso definido em 07/10; tetos revisados antes (do planejamento) | "Piso definido em 07/10, antes da coleta; nenhum parâmetro mudou depois" |
| 16 | "**Conclusão:** o sinal brasileiro está no conteúdo" | "explicação provável, não testada com a leitura do conteúdo" | "Explicação provável (não testada)" |
| 16 | "Muitas maliciosas brasileiras são sites legítimos invadidos" | "Muitas maliciosas brasileiras **da amostra**" (causa provável) | "Na amostra, muitas…" |
| 19 | "**O sinal está no conteúdo.**" | idem | "O sinal está provavelmente no conteúdo." |

Nenhum número dos slides diverge do TG.

---

## 5. Temas para ter de cabeça (sem slides de reserva)

Por decisão do autor, não há slides de reserva. Esta tabela é o roteiro de estudo: para cada tema, saiba onde está no TG e qual pergunta do arquivo de perguntas ele responde.

| # | Tema | O que saber (tudo está no TG ou em `tg/docs/img/`) | Responde a |
|---|---|---|---|
| 1 | Arquitetura completa | Figura 1 do TG (diagrama original) | perguntas de arquitetura (D) |
| 2 | Casos de uso | atual slide 12 (Figura 2); nota "configurar alertas: não implementado" | D, alertas |
| 3 | Modelo entidade-relacionamento | atual slide 13 (Figura 4); nota "tabela `alertas` criada, sem uso" | D |
| 4 | Trabalhos relacionados (lista) | atual slide 7 | H |
| 5 | Modelo léxico brasileiro | Quadro 3 do TG (30 marcas, 37 palavras, TLDs, estrutura, pontos) | B |
| 6 | Por que o léxico nunca decidiu | "Nenhum score aditivo chegou a 35; o léxico vale no máximo 15; limiar 50"; Tabela 6 (cobertura das fontes) | B, C |
| 7 | URLs não analisáveis | 316 de 1.200; motivos (DNS 88 de 119 nas maliciosas BR…) e leituras "analisáveis" × "todas" (4,7% e 15,3%) | C |
| 8 | Defeito do VirusTotal e pior caso | 347 de 1.446 hops; 268 por defeito, 73 por cota; "+25 em todos os hops indisponíveis: nenhuma mudança" | A3 |
| 9 | Concordância da anotação | Tabela 7 (kappa por campo) e concordância com o rótulo de origem (74% e 72%) | A7, F |
| 10 | Interpretação das telas | Tabela 8 (n = 9) e perfil dos participantes | A6, G |
| 11 | Lupa × aviso do Chrome | `chrome-safe-browsing-login-pjacesso.png` ao lado da tela crítica do Lupa para a mesma URL | H, G |
| 12 | Denúncias e LGPD | HMAC de sessão, 10 por hora por IP, não altera o score, revisão humana; urlscan "unlisted" | E |
| 13 | Tempo de análise por fonte | `uol.com.br` 8,6 s (urlscan 7,4 s); URL nova ≈ 32 s, 30,4 s no VirusTotal; limites (4 por minuto, 1 a cada 20 s) | C, J |
| 14 | Lupa-BR Dataset | campos (Quadro 4), 38 colunas, JSON Schema, validação, CC BY 4.0, DOI | F |


---

## 6. Ajustes visuais e de formato

- **Numeração dos slides** no rodapé (Inserir > Número do slide).
- **Tamanho mínimo de fonte** no projetor: 18 pt no corpo; tabelas até 14 pt. Hoje a tabela de metas (slide 17) e as referências estão
  abaixo disso; as referências podem ficar pequenas (ninguém lê), a tabela de metas não.
- **Telas do sistema** (slide 15): as capturas estão boas, mas o texto interno fica ilegível. Os rótulos coloridos embaixo resolvem;
  aponte para o elemento que importa (o botão ausente no crítico, a contagem no alto).
- **Formato 4:3.** Os slides são 4:3. Se o projetor da sala for 16:9, eles aparecem com faixas laterais; não é erro, mas teste antes.
- **Evite animações** de entrada: cada clique a mais é tempo e risco de pular slide.
- **Leve o PDF** dos slides além do `.pptx` (pen drive e e-mail), caso a máquina da sala não tenha as fontes.

---

## 7. Logística antes da banca

| Item | Situação verificada em 25/11/2026 | Ação |
|---|---|---|
| DOI do dataset | **resolve**: `doi.org/10.5281/zenodo.23650677` → `zenodo.org/records/23650677` | nenhuma |
| Repositório no GitHub | `main` local **54 commits à frente** de `origin/main`; `docs/apresentacao/` e `docs/tg-fonte/build_slides.py` sem versionar | `git push`; conferir se o repositório está público |
| Sistema rodando | o Docker Desktop não estava ativo nesta máquina | só se for mostrar algo ao vivo (ver abaixo) |
| Ensaio cronometrado | o orientador pediu "ensaio cronometrado em até 10 minutos" | 3 ensaios em voz alta, com cronômetro; gravar um em áudio |

**Demonstração ao vivo: não recomendo** dentro dos 10 minutos. Uma análise nova leva de 13 a 90 segundos (P95 de 83 a 89 s), e a rede da
sala é imprevisível. As capturas já mostram tudo. Se quiser ter o sistema à mão para as perguntas: subir o Docker antes, deixar o
dashboard aberto com links **já analisados** (um de cada nível) e nunca criar link novo na frente da banca.

**Durante as perguntas:**
- Anote cada pergunta em uma palavra antes de responder (ganha 3 segundos e evita responder outra coisa).
- Responda em até 30 segundos: **resposta direta → número → limite → próximo passo**. Se quiserem mais, eles pedem.
- "Não medi isso" e "não testei isso" são respostas aceitáveis, seguidas de "o que eu medi foi…".
- Evite: "deu errado", "faltou tempo", "o Claude fez", "não sei" (sem complemento), discutir com o avaliador.
- Quando a resposta estiver no TG: "Está na seção X do trabalho."

---

## 8. Pontos fracos que não estão no TG (conheça antes que a banca ache)

Encontrei, ao conferir o dataset publicado e o código, pontos que o TG não discute. Não precisam entrar nos slides; precisam de
resposta pronta. As respostas estão no arquivo de perguntas (seção L).

1. **Correspondência espúria de marcas no léxico.** A marca é procurada como **trecho do nome do host**, com a normalização de
   typosquatting. Marcas curtas casam por acaso: nas maliciosas BR analisadas, **31 das 55 URLs** em que o léxico pontuou tiveram o sinal
   `brand:oi` (por exemplo `madrugadaolanches.com.br`, `point-raka.com`). Está visível na coluna `features_lexicas` do dataset público.
   Não altera a conclusão (o léxico nunca decidiu uma classificação), mas mostra que parte dos pontos do léxico era ruído.
2. **Tela de risco baixo com "Link verificado" e selo verde.** Com 92% de falsos negativos nas maliciosas BR, a tela verde pode dar falsa
   confiança; no formulário, 9 de 9 leram a tela C como "segura". O próprio TG cita Saka et al. (conselho impreciso piora a decisão).
3. **SSRF.** O worker segue qualquer URL `http` ou `https`, sem bloquear endereços internos (`localhost`, rede do Docker, `169.254.169.254`).
   Em produção, alguém poderia usar o encurtador para sondar a rede interna.
4. **O destino pode mudar depois da análise.** A análise roda na criação do link; a re-análise automática existe no código mas está
   desligada. Um atacante que controle um hop intermediário pode trocar o redirecionamento depois. O TG usa esse argumento contra o Bitly
   (introdução), então a banca pode devolvê-lo.
5. **O VirusTotal também recebe as URLs submetidas.** O TG discute a exposição ao urlscan (LGPD), mas a submissão ao VirusTotal também
   compartilha a URL com a plataforma.
6. **Redirecionamento por JavaScript não é seguido.** Decisão de segurança declarada ("sem executar JavaScript"), mas golpes que
   redirecionam por script escapam da cadeia do Lupa (o urlscan, que executa a página em sandbox, compensa em parte).
7. **O experimento quase não exercitou a análise por hop.** Nas maliciosas BR analisadas, só **27 de 181** tinham mais de um hop (máximo 3).
   O experimento testou o léxico; a análise por hop foi demonstrada funcionalmente (1.446 hops, 100% das cadeias seguidas, caso de 7 hops).
8. **Ruído do grupo de maliciosas BR na amostra anotada.** Das 30 maliciosas BR anotadas, os anotadores confirmaram golpe por consenso em 10,
   e "visa o Brasil" em 12 (muitas estavam fora do ar e só tinham a URL para julgar). A taxa de detecção absoluta é incerta; a comparação A × B,
   pareada, não é afetada.
