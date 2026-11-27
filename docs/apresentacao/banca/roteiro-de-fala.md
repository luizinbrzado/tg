# Roteiro de fala da banca (versão final, 27/11/2026)

Para usar com [Apresentacao_TG_Lupa_v3.pptx](Apresentacao_TG_Lupa_v3.pptx) (modelo 2026, 20 slides). As mesmas falas estão nas
anotações de cada slide, com o tempo calculado a 135 palavras por minuto (ritmo calmo). Total: **1.147 palavras, cerca de 8:32**,
o que deixa 1:28 de folga para trocar de slide e respirar.

O tom é o de quem trabalha com TI conversando com colegas: "a gente", "rodei", "bateu na API", "deu zero". Nada de gíria
pesada. Não precisa decorar palavra por palavra: decore a ordem das ideias e os números.

**Pontos de controle no ensaio:** chegar no slide 8 até **3:10**, no slide 14 (resultado) até **5:40** e no slide 18 (considerações)
até **8:00**. Se o ensaio passar de 10 minutos, o orientador sugere juntar os slides 8 e 9 (método e arquitetura).

---

## 1. O que falar em cada slide

| Slide | Tempo | Fala |
|---|---|---|
| 1. Capa | 19 s | Boa noite. Eu sou o Luiz Gustavo e vou apresentar o Lupa: um encurtador de link que, antes de mandar a pessoa pro destino, analisa cada salto do link em seis fontes de segurança, pensando nos golpes daqui. Orientação do Prof. Marlon. |
| 2. Estrutura | 4 s | "Vou seguir a estrutura do trabalho." E já passa. |
| 3. Contexto | 40 s | Pra dar contexto: em doze meses, 24 milhões de brasileiros caíram em golpe de Pix ou boleto falso, com prejuízo de 28,8 bilhões, segundo o Datafolha pro Fórum Brasileiro de Segurança Pública. Quase 30% desses golpes começam no WhatsApp. E o link encurtado esconde o domínio, que é o que a pessoa olharia pra desconfiar. Os encurtadores comerciais checam o link quando ele é criado, as ferramentas que seguem os redirecionamentos são avulsas, e a detecção pelas palavras da URL foi estudada quase sempre em inglês. A ideia saiu daí. |
| 4. Problema | 26 s | Parti de três perguntas. Dá pra colocar a análise de cada salto dentro do próprio encurtador, e não numa ferramenta à parte? Um vocabulário de golpe brasileiro melhora a detecção de um jeito que dê pra medir? E como bloquear o que é crítico sem depender da pessoa ler o aviso, e só informar quando o risco é baixo? |
| 5. Hipótese | 20 s | A hipótese, em número: ligando o léxico brasileiro, a detecção das maliciosas brasileiras sobe pelo menos 8 pontos percentuais, com menos de 5% de falso positivo. E os objetivos foram três: o sistema, o modelo de ameaças testado num experimento e um dataset aberto. |
| 6. Conceitos | 21 s | Quatro conceitos seguram o trabalho: a cadeia de redirecionamento, em que cada salto é um hop; o golpe brasileiro, que tem vocabulário próprio; a agregação de várias fontes, porque cada uma erra de um jeito; e a fricção adaptativa, que é aumentar o obstáculo conforme o risco. |
| 7. Trabalhos relacionados | 31 s | Na literatura, os trabalhos brasileiros mais próximos, como o PhishKiller, o Piracema e o Phishing Guardian, são classificador, proxy ou base de dados; nenhum é encurtador. No mercado, o quadro mostra o buraco: quem encurta não analisa cada salto, e quem analisa cada salto não encurta. Colar a URL no VirusTotal, por exemplo, é opcional e olha um salto só. O Lupa é o único com as cinco colunas. |
| 8. Método | 26 s | Quanto ao método: é pesquisa aplicada, porque gera produto, com delineamento experimental. Só uma variável muda: o léxico ligado, que é a condição A, ou desligado, a condição B, em cima das mesmas URLs e das mesmas respostas das fontes. Na estatística usei intervalo de Wilson, McNemar pra comparar A com B e kappa de Cohen na anotação. |
| 9. Arquitetura | 28 s | A arquitetura: o criador manda a URL, a API grava o link como pendente e joga a análise numa fila no Redis. Um worker pega o job, segue a cadeia sem executar JavaScript, até 15 saltos, e consulta as seis fontes em cada um. Quem clica no link curto cai na preview, com a tela do nível de risco. Tudo em Docker. |
| 10. Pontuação | 41 s | Cada hop ganha uma nota: a soma das seis fontes, cada uma com teto, limitada a 100. Testando com um phishing real, o link saiu com 48, risco baixo, mesmo com Safe Browsing e urlscan no máximo: a soma tratava veredito como indício. Aí criei o piso: se uma lista confiável acusa, o hop vai pra 80, crítico. Isso foi em 7 de outubro, uma semana antes do experimento, e não mexi em parâmetro nenhum depois. E o link fica com a nota do pior hop: a corrente arrebenta no elo mais fraco. |
| 11. Experimento | 30 s | No experimento foram quatro grupos de 300 URLs. As maliciosas brasileiras eu escolhi pelo país onde estão hospedadas, e não pelas palavras da URL, senão eu ia favorecer o próprio léxico. Nas benignas brasileiras coloquei 71 páginas difíceis, de banco e de governo, com caminho tipo /pix e /boleto. Rodei de 14 a 17 de outubro. E o backend tem 102 testes automatizados, com 80% de cobertura. |
| 12. Telas | 23 s | Essas são as telas que quem clica vê antes de ir pro destino. No crítico, bloqueia, sem botão pra seguir. No alto, o botão "Prosseguir mesmo assim" só aparece depois de cinco segundos. No baixo, mostra as informações e a pessoa segue normal. E em qualquer nível dá pra denunciar o link. |
| 13. Hops na prática | 26 s | Aqui é a análise por hop num caso real: um link de feed de phishing que passa por sete saltos e termina numa conversa de WhatsApp. Todos os saltos foram analisados e nenhuma fonte acusou: 3 pontos, falso negativo. É pra isso que existe a denúncia em qualquer nível; ela vai pra revisão humana e não mexe na nota. |
| 14. Resultados | 48 s | Agora o resultado. Nas benignas brasileiras, zero falso positivo em 276. E das 61 URLs que o Lupa marcou como risco, 60 eram dos grupos maliciosos: quando acusa, acerta. O problema é que acusa pouco: pegou 7,7% das maliciosas brasileiras e 21% das internacionais, o que confirma a motivação: as fontes globais conhecem pouco o golpe brasileiro. E o léxico não mudou nenhuma classificação: ganho zero, McNemar com p igual a 1. A hipótese não se confirmou. A explicação provável: muitas dessas URLs são sites legítimos invadidos, sem palavra de golpe na URL, e só metade tava em português. O sinal deve estar no conteúdo da página. |
| 15. Metas | 31 s | Batendo com as metas do projeto: atingi falso positivo, marcas mapeadas e kappa. Não atingi o ganho do léxico, os falsos negativos, a acurácia e o tempo. A acurácia de 61,5% mistura duas coisas: 99,8% de acerto nas benignas e 15% nas maliciosas. E o tempo vem dos limites das APIs gratuitas: metade das URLs saiu em até 13 a 33 segundos, mas o P95 ficou perto de 85. |
| 16. Usuários | 24 s | Nove pessoas de fora da TI viram as três telas sem saber o nível de risco. Ninguém seguiria nas telas crítica e alta, todo mundo seguiria na baixa, e o SUS deu 85,8. É um piloto, com imagens das telas. Na anotação, dois anotadores classificaram 120 URLs sem ver o rótulo, com kappa de 0,88. |
| 17. Limitações | 25 s | As principais limitações: 40% das maliciosas brasileiras já tinham caído quando eu rodei; os feeds têm rótulo errado, que eu marquei no dataset; o VirusTotal ficou fora em 24% dos hops, por um bug e por cota, mas, no pior caso, nenhuma classificação mudaria; e foi uma execução só, porque as fontes mudam com o tempo. |
| 18. Considerações | 43 s | Voltando às três perguntas. Primeira: sim, dá pra ter a análise por hop dentro do encurtador; o preço é o tempo das APIs gratuitas. Segunda: só na URL, o léxico não trouxe ganho e a hipótese não se confirmou; o próximo passo é olhar o conteúdo da página. Terceira: a fricção em três níveis funcionou no piloto, e o piso garante o bloqueio quando uma lista confiável acusa. Resumindo: quando o Lupa acusa, acerta, mas ele pega pouco do golpe brasileiro recente. Falta dado nacional, e o Lupa-BR Dataset, aberto e com DOI, é uma contribuição nisso. |
| 19. Referências | 3 s | As referências completas estão no trabalho. |
| 20. Obrigado | 3 s | Obrigado. Fico à disposição pras perguntas. |

**Palavras que valem a pena usar** (soam naturais e são precisas): hop/salto, worker, fila, job, bater na API, cota estourou,
cache, falso positivo/negativo, rodar o experimento, pior hop, veredito, deu zero, subir em Docker, bug.

**Evite** na frente da banca: "deu ruim", "flopou", "gambiarra", "o Claude fez", "faltou tempo", "deu errado".

---

## 2. Respostas para a banca, no mesmo tom

O orientador escreveu que a primeira pergunta "é a que decide a banca" e que a resposta já está no texto (seção 3.3 e
Considerações finais): "é só falar com a mesma calma que escreveu". As respostas longas e formais, com o apoio de cada uma,
continuam em [perguntas-e-respostas-banca.md](perguntas-e-respostas-banca.md).

### As 8 do orientador

**1. "Sua hipótese não se confirmou. O trabalho deu errado?"**
> Não deu errado: a hipótese foi testada e não se confirmou, e isso também é resultado. Eu fixei as metas no projeto, antes de rodar; escolhi as URLs sem favorecer o léxico; e comparei com e sem léxico nas mesmas URLs, com as mesmas respostas das fontes. Deu zero em todos os grupos. O que o trabalho mostra é que olhar só o texto da URL não resolve pro golpe brasileiro, e que o próximo passo é olhar o conteúdo da página.

**2. "7,7% de detecção serve pra alguma coisa?"**
> Serve pra mostrar onde tá o problema. Quando o Lupa acusa, ele acerta: zero falso positivo nas 276 benignas brasileiras, e das 61 que ele marcou, 60 eram maliciosas. O que falta é cobertura: o Safe Browsing pegou 5% das maliciosas brasileiras e 17% das internacionais. As fontes globais conhecem pouco o golpe daqui, que era justamente a motivação do trabalho.

**3. "Por que não corrigiu o bug do VirusTotal e rodou de novo?"**
> Porque corrigir não mudaria nada e ainda quebraria a comparação. Eu fiz o pior caso: somei os 25 pontos do VirusTotal em todos os hops em que ele ficou fora, e nenhum link mudou de classificação. E rodar de novo mudaria quais URLs estão no ar, porque phishing cai em dias, e aí os grupos deixam de ser comparáveis. O bug era ler o campo errado da resposta quando a URL era nova pro VirusTotal; tá documentado como limitação.

**4. "O piso foi criado depois de ver um resultado. Não é ajustar o modelo aos dados?"**
> Não, pela data e pelo motivo. Criei o piso no dia 7 de outubro, ainda desenvolvendo, porque um phishing real tirou 48 e passou como risco baixo mesmo com o Safe Browsing acusando. O experimento rodou de 14 a 17, e não mexi em nenhum parâmetro depois. E o piso nem toca no léxico, que era o que eu tava testando.

**5. "Qual a diferença entre o Lupa e colar a URL no VirusTotal?"**
> No VirusTotal você só checa se lembrar de checar; no Lupa a checagem é obrigatória, porque é ele que recebe o clique. O VirusTotal olha a URL que você colou; o Lupa segue todos os saltos. O VirusTotal é uma das seis fontes que eu uso. E o Lupa toma uma ação, bloqueia, segura ou libera, e explica o porquê pra quem não é de TI.

**6. "Nove pessoas vendo imagens: o que esse SUS mede?"**
> Mede a usabilidade percebida das telas, não o uso de verdade; tá escrito assim no TG. O que o formulário mostra melhor é a leitura das telas: eu mostrei sem dizer o nível, e ninguém seguiria no crítico e no alto, e todo mundo seguiria no baixo. Com nove pessoas é um piloto; não generalizo.

**7. "Como garante que o dataset não tem URL legítima marcada como maliciosa?"**
> Não garanto, e o dataset deixa isso claro. Feed de phishing tem ruído: achei até página da Nota Fiscal marcada como golpe. Em vez de corrigir na mão só os casos que achei por acaso, marquei esses rótulos numa coluna própria e fiz a anotação humana: dois anotadores às cegas, kappa de 0,88. A comparação com e sem léxico não é afetada, porque é a mesma URL nos dois lados.

**8. "Você usou Claude e ChatGPT. O que é seu?"**
> Usei como apoio pra escrever código e revisar texto, e tá declarado na seção 2.2. O que é meu: o problema, a hipótese, as metas, o desenho do experimento, as fontes, a regra do piso e as decisões sobre o que fica como limitação. A classificação na anotação foi dos anotadores. E tudo passou por teste: são 102 no backend e 38 no pipeline. E o que escapou do teste, como o bug do VirusTotal, eu achei conferindo os dados e documentei.

### Outras com chance alta

**"Com peso 15 e limiar 50, o léxico nunca ia decidir nada, né?"**
> É isso, e virou um achado. Pro léxico decidir, as outras fontes teriam que somar pelo menos 35, e nenhuma URL chegou em 35. Eu fixei os pesos antes de rodar justamente pra não ajustar depois. A lição é que, numa soma em que as fontes externas quase não conhecem o golpe brasileiro, um sinal fraco da URL não decide nada.

**"Por que 181 e não 300?"**
> Porque 119 das 300 já tinham caído quando eu rodei; 88 nem tinham mais domínio no DNS. Phishing dura pouco. Eu mostro as duas leituras: 7,7% nas que responderam e 4,7% contando as que caíram como não detectadas. URL fora do ar nunca contou como acerto.

**"Escolher por país de hospedagem não testa golpe brasileiro, testa phishing hospedado no Brasil."**
> Verdade, e foi uma troca consciente. Se eu filtrasse pelas palavras, ia escolher justamente o que o léxico pontua, e o teste viraria circular. O custo é esse que você falou: só metade tava em português. Por isso a anotação tem o campo "visa o Brasil?", e o próximo teste pode usar esse rótulo.

**"Por que não testou o conteúdo da página, então?"**
> Porque o projeto definia o léxico só sobre a URL, e mudar o que eu tô medindo depois de ver o resultado invalidaria o teste. Mas o material tá pronto: o pipeline guardou o HTML das páginas que responderam. O próximo passo é tirar sinal do HTML, sem executar script, tipo Pix, CPF, pedido de senha e marca, e rodar os mesmos quatro grupos.

**"Acurácia de 61,5% não é ruim?"**
> É, e ela engana. Ela mistura 99,8% de acerto nas benignas com 15% nas maliciosas. O número que descreve o sistema é: quase não erra quando acusa, mas acusa pouco.

**"85 segundos pra analisar um link não inviabiliza?"**
> Pra URL nova, com API gratuita, sim, fica lento: o VirusTotal grátis deixa 4 consultas por minuto, e a sandbox do urlscan leva dezenas de segundos. Mas a análise começa quando o link é criado, não no clique, e a mediana ficou entre 13 e 33 segundos. A proposta é o veredito em duas fases: as fontes rápidas respondem em segundos e as lentas completam depois.

**"Por que o pior hop, e não a média?"**
> Porque golpista encadeia salto limpo pra esconder o ruim. Na média, o ruim some; no pior hop, basta um salto ruim pra o link inteiro ser tratado como ruim. A interface ainda mostra em qual salto o risco aparece.

**"Redirecionamento por JavaScript passa?"**
> Na cadeia do Lupa passa, sim: o worker não executa JavaScript, por segurança; rodar script de página de golpe no servidor é pedir problema. O urlscan compensa em parte, porque abre a página numa sandbox e executa o script.

**"E se o destino mudar depois da análise?"**
> Pode acontecer, e é uma limitação. O criador não edita o destino, mas se um salto do meio é de um site do atacante, ele pode mudar o redirecionamento depois. Tem reanálise automática no código, mas deixei desligada porque o projeto colocou fora do escopo. A solução é reanalisar no clique quando a análise for antiga.

**"O Chrome já avisa com o Safe Browsing. Pra que o Lupa?"**
> O Chrome avisa quando a URL tá na lista do Google, e só no Chrome. O Lupa usa o Safe Browsing como uma de seis fontes, segue os saltos antes do clique e funciona em qualquer navegador, inclusive o do WhatsApp. E na minha amostra o Safe Browsing sozinho pegou 5% das maliciosas brasileiras.

**"Por que não usou machine learning, se a literatura passa de 96%?"**
> Esses números são medidos nos datasets internacionais, que não representam o golpe brasileiro recente; essa falta de dado é justamente o que o trabalho aponta. Eu queria uma nota explicável, que mostre quanto cada fonte pesou, e não tinha dado brasileiro rotulado pra treinar. O Lupa-BR Dataset é um passo pra isso.

**"A tela verde diz 'Link verificado'. Com 92% de falso negativo, isso não dá falsa segurança?"**
> É o ponto mais sério do lado do usuário. A tela diz "nenhuma ameaça detectada", não "seguro", mas o selo verde passa segurança, e no formulário todo mundo leu como segura. Com a detecção que eu medi, o texto certo seria "nenhuma fonte conhece ameaça neste link; isso não garante que ele seja seguro". É a primeira coisa que eu mudaria na interface.

**"O que você faria diferente?"**
> Três coisas: testaria o caminho completo de cada API antes de rodar, pra pegar o bug do VirusTotal; faria um piloto pequeno antes de fixar os pesos, pra ver que o léxico não ia cruzar o limiar; e capturaria as URLs maliciosas assim que coletadas, pra perder menos.

---

## 3. Entrega final (lista do orientador)

| Item | Situação |
|---|---|
| TG em DOCX e PDF com os ajustes | Feito: [tg-final/TG_Lupa_v5.docx](tg-final/TG_Lupa_v5.docx) e [tg-final/TG_Lupa_v5.pdf](tg-final/TG_Lupa_v5.pdf) (60 páginas, 31 fontes com "(2026)") |
| Termo de Ciência e Compromisso assinado | Seu: precisa da sua assinatura |
| Anexo C – Termo de autorização, se for o caso | Seu: decidir com o orientador se precisa |
| Slides finais e ensaio cronometrado | Slides prontos ([Apresentacao_TG_Lupa_v3.pptx](Apresentacao_TG_Lupa_v3.pptx)); o ensaio é seu |
