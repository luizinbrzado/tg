# Perguntas prováveis da banca e respostas (TG Lupa)

Respostas escritas para serem **ditas em até 30 segundos**, em primeira pessoa. Treine em voz alta até sair com as suas palavras;
não decore palavra por palavra. Cada pergunta traz a probabilidade estimada, a resposta curta, o que dizer se insistirem e onde está o
apoio (seção do TG). Não há slides de reserva: estas respostas são para guardar de cabeça.

As versões faladas, em linguagem de TI do dia a dia, das 8 perguntas do orientador e das mais prováveis estão em
[roteiro-de-fala.md](roteiro-de-fala.md).

**Fórmula para qualquer resposta:** resposta direta → um número → o limite → o próximo passo.

Índice: [Cola de números](#cola-de-números) · [A. As 8 perguntas do orientador](#a-as-8-perguntas-do-orientador) ·
[B. Hipótese e desenho do experimento](#b-hipótese-e-desenho-do-experimento) · [C. Métricas e estatística](#c-métricas-e-estatística) ·
[D. Sistema e arquitetura](#d-sistema-e-arquitetura) · [E. Segurança e privacidade do próprio Lupa](#e-segurança-e-privacidade-do-próprio-lupa) ·
[F. Dataset e anotação](#f-dataset-e-anotação) · [G. Usuários e fricção](#g-usuários-e-fricção) ·
[H. Trabalhos relacionados e comparações](#h-trabalhos-relacionados-e-comparações) · [I. Processo, projeto e uso de IA](#i-processo-projeto-e-uso-de-ia) ·
[J. Futuro e uso real](#j-futuro-e-uso-real) · [K. Conceitos (perguntas de definição)](#k-conceitos-perguntas-de-definição) ·
[L. Pontos fracos fora do TG](#l-pontos-fracos-fora-do-tg)

---

## Cola de números

| Tema | Número |
|---|---|
| Contexto | 24 milhões de vítimas (14,3% da população ≥ 16 anos), R$ 28,8 bi, jul/2024 a jun/2025 (FBSP/Datafolha, ago. 2025); WhatsApp 29,6%, Instagram 21,4%, Facebook 13,1% (Silverguard e SOS Golpe, 2025); Pix: 63 bi transações em 2024 |
| Fontes e tetos | VirusTotal 25 · Safe Browsing 20 · urlscan.io 20 · PhishTank/URLhaus 15 · léxico BR 15 · WHOIS/SSL 10 = 105, saturado em 100 |
| Pisos | Safe Browsing com ameaça → 80 · PhishTank verificado ou URLhaus ativo → 80 · urlscan "malicious" → 50 (definidos em 07/10/2026) |
| Níveis | baixo < 50 · alto 50 a 79 (espera de 5 s) · crítico ≥ 80 (bloqueio) · link = pior hop |
| Léxico | 30 marcas (+5, uma por URL) · 37 palavras (+2 cada, até 3) · TLD alto risco +3, médio +1 · ≥ 2 hífens +1 · host > 40 caracteres +1 · IP como host +3 · teto 15 |
| Experimento | 4 × 300 URLs; coleta 14 a 17/10/2026; cache zerado; A = com léxico, B = sem; positivo = score ≥ 50 |
| Analisáveis | maliciosas BR 181 · internacionais 218 · benignas BR 276 · benignas internacionais 209 (884 de 1.200; 316 não analisáveis) |
| Detecção | maliciosas BR 7,7% (14 de 181; IC 4,7 a 12,6) · internacionais 21,1% (46 de 218; IC 16,2 a 27,0) · contando todas: 4,7% e 15,3% |
| Falsos positivos | benignas BR 0,0% (0 de 276; IC 0,0 a 1,4) · difícil 0 de 71 (IC até 5,1%) · internacionais 0,5% (1 de 209: github.io, 50 pontos, 4 hops) |
| Léxico (A − B) | 0,0 pp em todos os grupos; McNemar p = 1,0; pontuou em 55 de 181 maliciosas BR (30%), máximo 8 de 15; nenhum score aditivo ≥ 35 |
| Detecções BR | as 14 vieram dos pisos: Safe Browsing (9) e urlscan (5) |
| Acurácia | 61,5% (544 de 884) = benignas 99,8% (484 de 485) + maliciosas 15,0% (60 de 399); só grupos BR 63,5% |
| Precisão (leitura da Tabela 4) | 60 de 61 URLs marcadas como risco vinham dos grupos maliciosos (98%) |
| Falsos negativos BR | 92,3% (167 de 181) |
| Tempo | P95 83 a 89 s; mediana 13 a 33 s; meta 8 s. VirusTotal grátis: 4 por minuto, 500 por dia; PhishTank: 1 consulta a cada 20 s; urlscan: até 60 s por URL nova |
| Cobertura por hop | 887 links, 1.446 hops, maior cadeia 10, 494 de um hop só; 100% das cadeias seguidas; 73,9% dos hops com as seis fontes; VirusTotal indisponível em 347 hops (24%): 268 por defeito, 73 por cota |
| Fontes (maliciosas BR × internacionais) | VirusTotal 52% × 49% · Safe Browsing 5% × 17% · urlscan 3% × 11% · PhishTank/URLhaus 0 × 0 (1.399 consultas) · léxico 30% × 28% |
| Idioma | só 51% das maliciosas BR que responderam estavam em português (59 de 116) |
| Anotação | 120 URLs (10%), 2 anotadores às cegas; kappa 0,88 (é phishing?, 93,3%), 0,84 (visa o Brasil?), 1,00 (tipo, 24 itens), 0,70 (marca, 24 itens); concordância com o rótulo de origem 74% (A) e 72% (B) |
| Usuários | 9 participantes, nenhum de TI; SUS 85,8 (DP 12,2; mediana 87,5; 67,5 a 100); referência 68; crítico 8 de 9 "muito perigoso"; alto 6 de 9 "arriscado" (3 "muito perigoso"); baixo 9 de 9 "seguro"; 0 seguiriam no crítico e no alto |
| Testes | backend: 14 suítes, 102 testes (Jest), 80,3% das instruções, 70,4% dos desvios, 76,2% das funções, 82,8% das linhas; pipeline: 38 testes |
| Dataset | 1.200 URLs, 38 campos, JSON Schema, script de validação, CC BY 4.0, DOI 10.5281/zenodo.23650677 (publicado) |
| Pilha | Node.js 22 + Express 4 + TypeScript · React 19 + Vite + Tailwind + nginx · PostgreSQL 16 (JSONB) · Redis 7 + BullMQ (concorrência 2, 3 tentativas) · JWT + bcrypt · Python 3.13 · Docker Compose |

---

## A. As 8 perguntas do orientador

Prioridade máxima: o Prof. Marlon listou estas na Parte 3 do arquivo de correções como as que a banca vai usar.

### A1. Sua hipótese não se confirmou. O trabalho deu errado? [alta]
> Não. A hipótese foi testada com rigor e refutada, e isso é resultado. As metas foram fixadas no projeto, antes da coleta; a seleção das URLs evitou favorecer o léxico; e as duas condições foram comparadas sobre as mesmas URLs e as mesmas respostas. O ganho foi zero em todos os grupos. O que o trabalho mostra é que um léxico brasileiro aplicado só ao texto da URL não ajuda, e a causa provável é que o sinal está no conteúdo da página. Isso define o próximo passo.

**Se insistirem ("então o objetivo 2 falhou"):** o objetivo era construir e validar experimentalmente o modelo; ele foi construído e testado. O que não se confirmou foi o ganho esperado. E três dos quatro produtos (sistema, dataset e piloto de fricção) foram entregues como planejado.
**Apoio:** TG 3.2.5 e Considerações finais; slide 14.

### A2. Detecção de 7,7% nas maliciosas brasileiras serve para alguma coisa? [alta]
> Serve para mostrar onde está o problema. Quando o Lupa acusa, acerta: zero falso positivo nas 276 benignas brasileiras, e das 61 URLs que ele marcou como risco, 60 vinham dos grupos maliciosos. O que falta é cobertura: as fontes globais gratuitas conhecem pouco o golpe brasileiro recente. O Safe Browsing marcou 5% das maliciosas brasileiras e 17% das internacionais. Essa diferença é a motivação do trabalho, agora medida.

**Se insistirem ("um sistema que deixa passar 92% não protege"):** concordo que, sozinho, ele não protege contra o golpe novo. Por isso existe a denúncia em qualquer nível e por isso o próximo passo é o conteúdo da página. O papel do Lupa hoje é não atrapalhar o uso legítimo e bloquear o que as listas confiáveis já conhecem.
**Apoio:** Tabelas 4 e 6; TG 3.2.3 e 3.2.5.

### A3. Por que não corrigiu o bug do VirusTotal e rodou de novo? [alta]
> Porque a correção não mudaria nenhuma conclusão e quebraria a comparação. Fiz a análise de pior caso: somei os 25 pontos máximos do VirusTotal em todos os hops em que ele esteve indisponível, e nenhum link mudou de classificação em nenhum grupo. Já refazer a coleta mudaria quais URLs estão vivas, porque o phishing sai do ar em dias, e os grupos deixariam de ser comparáveis. Decidi manter a execução única e documentar a falha como limitação.

**Se insistirem ("qual era o defeito?"):** quando a URL era nova para o VirusTotal, o Lupa submetia e lia o resultado num campo que aquele endpoint não devolve (`last_analysis_stats` em vez de `stats`), e a fonte ficava "indisponível". Foram 268 das 348 falhas; outras 73 foram por cota diária. Não percebi durante a coleta porque o relatório registrava a situação da fonte pela pior pontuação da cadeia, e não pela resposta da API.
**Apoio:** TG 3.2.4 e 3.3.

### A4. A regra de piso foi criada depois de ver um resultado. Isso não é ajustar o modelo aos dados? [alta]
> Não, por causa da data e do motivo. O piso foi criado em 7 de outubro, durante o desenvolvimento, por causa de um teste com um phishing real que saiu com 48 pontos, risco baixo, mesmo com o Safe Browsing acusando. A coleta do experimento foi de 14 a 17 de outubro, e nenhum parâmetro mudou durante ou depois dela. Além disso, o piso não afeta a hipótese: ele age sobre as listas, não sobre o léxico, e o score aditivo puro continuou registrado.

**Se insistirem ("por que 80 e 50?"):** 80 é o início do nível crítico; uma lista curada, como o Safe Browsing ou o PhishTank verificado, é veredito e deve bloquear. O urlscan é um veredito automático de sandbox, menos confiável, então leva ao alto, com aviso, e não ao bloqueio. São escolhas de projeto, não calibradas, e estão declaradas como tal.
**Apoio:** TG 2.3.2 (Tabela 2), 2.3.5; Figuras 15 e 16; slide 10.

### A5. Qual a diferença entre o Lupa e colar a URL no VirusTotal? [alta]
> Quatro diferenças. Primeira: no VirusTotal a verificação é voluntária; no Lupa ela é obrigatória, porque o Lupa é quem recebe o clique. Segunda: o VirusTotal olha a URL que você cola; o Lupa segue a cadeia e analisa cada salto. Terceira: o Lupa combina seis fontes, e o VirusTotal é uma delas. Quarta: o Lupa decide e age, com bloqueio, espera ou divulgação, e explica o motivo para quem não é técnico.

**Apoio:** Quadro 2; TG Introdução e 1.6; slide 7.

### A6. Nove usuários, vendo imagens, sem usar o sistema. O que esse SUS mede de verdade? [alta]
> Mede usabilidade percebida das telas, não usabilidade de uso. Está escrito assim no TG. O que o formulário mede melhor é a interpretação: as telas foram mostradas sem dizer o nível, e oito de nove leram a crítica como muito perigosa, todos leram a baixa como segura, e ninguém seguiria nas telas crítica e alta. Com nove pessoas de conveniência, é um piloto exploratório; não generalizo.

**Se insistirem ("por que não fez um teste de uso?"):** o teste de uso exigiria pôr links reais de phishing na mão de participantes, o que tem um problema ético, ou montar um ambiente simulado, que ficou como trabalho futuro. O formulário foi o que o modelo de TG recomenda (seção 2.5).
**Apoio:** TG 2.5, 3.2.7 e 3.3; Tabela 8.

### A7. Como garante que o Lupa-BR Dataset não tem URL legítima rotulada como maliciosa? [alta]
> Não garanto, e o dataset diz isso. Os rótulos de origem vêm de feeds, que têm ruído: achei, por exemplo, uma página do portal da Nota Fiscal e o example.com marcados como phishing. Em vez de corrigir à mão só os casos que achei por acaso, sinalizei esses rótulos numa coluna própria, e a anotação humana mede a extensão do ruído: dois anotadores, às cegas, com kappa de 0,88, concordaram com o rótulo de origem em cerca de 73% dos itens. O README orienta usar o rótulo humano.

**Se insistirem ("então seus resultados estão contaminados"):** a comparação A × B não é afetada, porque é pareada: o mesmo rótulo vale para as duas condições. As taxas absolutas, sim, têm essa incerteza, e está declarado nas ameaças à validade.
**Apoio:** TG 2.3.4, 3.2.6 e 3.3; Tabela 7.

### A8. Você usou Claude e ChatGPT. O que exatamente foi deles e o que é seu? [alta]
> Está declarado na seção 2.2. Usei IA generativa como apoio para escrever código, para redigir e revisar o texto e para redigir as observações da anotação. As decisões são minhas: o problema, a hipótese, as metas, o desenho do experimento, a escolha das fontes, a regra de piso, o que manter como limitação. A classificação de cada URL na anotação foi feita pelos anotadores. E tudo foi revisado e testado: são 102 testes no backend e 38 no pipeline, e o registro de decisões está no repositório.

**Se insistirem ("explique esta parte do código"):** escolha um trecho que você domina para mostrar (por exemplo `applyEvidenceFloor` em `scoring.ts` ou `analyzeLexicalBR` em `lexicalBR.ts`). Reveja esses dois arquivos antes da banca.
**Se perguntarem "a IA errou alguma vez?":** sim; exemplos registrados no `DECISIONS.md`: uma expressão regular errada no limite por IP atrás do nginx, um filtro de conteúdo impróprio que excluía um site de empregos, a leitura errada do campo do VirusTotal. Foram pegos nos testes ou na conferência dos dados. Mostra que houve revisão.
**Apoio:** TG 2.2 (último parágrafo) e 3.2.6.

---

## B. Hipótese e desenho do experimento

### B1. Com peso 15 e limiar 50, o léxico conseguiria mudar alguma classificação? O experimento não estava fadado ao zero? [alta]
> É uma leitura correta, e é um dos achados. Para o léxico decidir, as outras fontes teriam de somar pelo menos 35 pontos, e nenhuma URL chegou a 35 no score aditivo, com ou sem léxico. Os pesos foram definidos antes da coleta, de propósito, para não ajustar o modelo aos dados. O resultado mostra que, numa soma ponderada em que as fontes externas cobrem pouco o golpe brasileiro, um sinal local fraco não decide nada. O próximo passo é um sinal mais forte, do conteúdo, ou um limiar próprio para o modelo brasileiro.

**Apoio:** TG 3.2.5 ("Nenhum score aditivo chegou a 35").

### B2. Por que não recalibrou os pesos depois de ver o resultado? [média]
> Porque aí eu estaria ajustando o modelo aos mesmos dados que uso para avaliá-lo, e o resultado deixaria de valer. A calibração com dados rotulados e validação cruzada está nos trabalhos futuros, e o dataset publicado permite fazê-la sobre outra amostra.

**Apoio:** TG 3.3 (pesos não calibrados) e 3.4.

### B3. Por que selecionar as maliciosas brasileiras por país de hospedagem? [alta]
> Para evitar circularidade. A primeira coleta escolhia URLs pelas marcas e palavras, os mesmos sinais que o léxico pontua, e isso favoreceria o léxico de forma artificial. Selecionar pela hospedagem é independente do léxico. O custo é que hospedagem no Brasil não garante golpe contra brasileiros: só 51% das que responderam estavam em português. Por isso a anotação humana tem o campo "visa o Brasil?".

**Se insistirem ("então você não testou golpe brasileiro, testou phishing hospedado no Brasil"):** é verdade, e é uma limitação de construção do grupo. A alternativa, filtrar por palavras, era pior, porque tornava o teste circular. Um grupo selecionado por anotação humana de "visa o Brasil" é o caminho para a próxima avaliação.
**Apoio:** TG 2.3.4 (Circularidade) e 3.2.5.

### B4. O teste tinha poder estatístico para detectar 8 pontos percentuais? [média]
> O McNemar compara só os pares discordantes, e não houve nenhum: nenhuma URL mudou de classificação entre A e B. Então não é um caso de efeito pequeno escondido pela amostra pequena; o efeito observado foi exatamente zero em 181 URLs analisáveis, e a explicação é estrutural, pelo que expliquei sobre o peso e o limiar. Um efeito de 8 pontos significaria uns 14 pares discordantes em 181, e encontramos zero.

**Apoio:** TG 2.3.5 e 3.2.1; resultado_ab.md.

### B5. Por que medir o ganho sobre o score final, e não sobre o score aditivo? [baixa]
> Usei as duas leituras. A condição B é o score final calculado sem a contribuição do léxico, a partir das mesmas respostas, e o score aditivo sem pisos também foi registrado. Nas duas, o léxico não mudou nenhuma classificação: nenhum score aditivo chegou a 35.

**Apoio:** TG 2.3.5 e 3.2.5.

### B6. Se o sinal está no conteúdo, por que não testou o conteúdo? [alta]
> Porque o projeto definiu o léxico como análise local do texto da URL, e mudar o que é medido depois de ver os dados invalidaria a avaliação. Eu tenho o material para o próximo passo: o pipeline guardou uma cópia do HTML das páginas que responderam e detectou o idioma. O plano é extrair sinais do HTML sem executar JavaScript, como Pix, CPF, pedido de senha e marca, e repetir a avaliação nos mesmos quatro grupos.

**Apoio:** TG 3.4 (primeiro item).

### B7. Por que considerar positivo a partir de 50, e não de 80? [baixa]
> Porque 50 é onde o Lupa já interfere na decisão do usuário: no nível alto há espera e aviso. Um link com 50 ou mais não flui como seguro. Com 80, a detecção seria ainda menor: nas maliciosas brasileiras, 9 das 14 detecções foram críticas e 5 altas.

### B8. Por que quatro grupos, com internacionais? [média]
> Para separar o efeito do léxico brasileiro de um efeito geral. Se o léxico ajudasse também nas internacionais, o ganho não seria do vocabulário brasileiro. E as benignas existem nos dois lados para medir falso positivo. As internacionais também mostraram a diferença de cobertura das fontes: 21% contra 7,7%.

### B9. As maliciosas internacionais tinham mais URLs vivas. A comparação BR × internacional é justa? [média]
> Não totalmente, e está dito como indício. 73% das internacionais eram analisáveis contra 60% das brasileiras. Por isso a leitura principal é sobre as analisáveis, e a comparação BR × internacional é apresentada como indício, não como prova. A comparação central do trabalho, A × B, não sofre esse viés porque é dentro do mesmo grupo.

**Apoio:** TG 3.2.5 e 3.3.

### B10. Por que a hipótese é de 8 pontos e 5% de falsos positivos? [baixa]
> Foram metas do projeto. Oito pontos é um ganho que justificaria manter um componente a mais no sistema; 5% é um teto de falso positivo tolerável para um aviso que não bloqueia sozinho. Não são valores derivados de um estudo anterior, e não os alterei.

---

## C. Métricas e estatística

### C1. Por que 181 analisáveis, e não 300? [alta]
> Porque 119 das 300 maliciosas brasileiras já estavam fora do ar quando avaliei; 88 delas porque o domínio nem existia mais no DNS. Phishing vive pouco. Essas URLs não podem ter score, então reporto duas leituras: sobre as analisáveis, 7,7%, e sobre todas, contando as fora do ar como não detectadas, 4,7%. Nunca contei uma URL fora do ar como acerto.

**Apoio:** TG 3.2.1 e 3.2.2.

### C2. Por que intervalo de Wilson? [média]
> Porque as proporções estão perto de zero e as amostras são de algumas centenas. O intervalo tradicional, de Wald, pode dar limite negativo ou cobertura ruim nesses casos; o de Wilson se comporta bem perto de 0 e de 100%. Por isso o falso positivo de 0 em 276 tem intervalo de 0 a 1,4%, e não "zero exato".

### C3. Por que McNemar, e não qui-quadrado? [média]
> Porque os dados são pareados: cada URL é classificada nas duas condições, A e B. O qui-quadrado comum supõe amostras independentes. O McNemar olha só as URLs em que A e B discordam. Usei a versão exata porque o número de discordâncias é pequeno; aqui ele foi zero, então p = 1.

### C4. A acurácia de 61,5% não é ruim? [alta]
> É, e eu mostro por que ela engana. Ela junta dois comportamentos opostos: 99,8% de acerto nas benignas e 15% nas maliciosas. A meta de acurácia do projeto escondia isso, e o orientador pediu a decomposição, que está na tabela. O número que descreve o sistema é: quase não erra quando acusa, mas acusa pouco.

**Apoio:** Tabela 5.

### C5. O que é o P95 e por que ficou em 85 segundos? [alta]
> P95 é o tempo dentro do qual 95% das URLs foram analisadas. Ficou entre 83 e 89 segundos, contra a meta de 8; a mediana ficou entre 13 e 33. O tempo vem das fontes gratuitas: o VirusTotal grátis permite 4 consultas por minuto, o PhishTank uma a cada 20 segundos, e a sandbox do urlscan leva dezenas de segundos para uma URL nova. E cada hop repete as consultas. A meta foi definida sem prever esses limites.

**Se insistirem ("um encurtador que leva 85 segundos é inútil"):** a análise começa quando o link é criado, não quando alguém clica; entre o envio do link no WhatsApp e o primeiro clique costuma haver tempo. E a proposta para o futuro é o veredito em duas fases: as fontes rápidas (Safe Browsing ~0,2 s, léxico local, índice do URLhaus em memória) dão um veredito parcial em segundos, completado depois.
**Apoio:** TG 3.2.5 (Tempo de análise) e 3.4.

### C6. O que significa "cobertura por hop parcial"? [média]
> A meta era 95%. Medi de duas formas: 100% das cadeias foram seguidas até o fim, e nenhuma bateu no limite de 15 saltos. Mas só 73,9% dos hops tiveram resposta das seis fontes, principalmente porque o VirusTotal ficou indisponível em 24% deles, pelo defeito e pela cota. Por isso marquei como parcial, e não como atingida.

### C7. O falso positivo de 0% nas benignas difíceis comprova que fica abaixo de 5%? [média]
> Não, e eu digo isso no TG. Nas 71 páginas institucionais difíceis não houve nenhum falso positivo, mas o limite superior do intervalo de confiança é 5,1%, acima da meta. Afirmo que não houve falso positivo, não que a taxa seja comprovadamente menor que 5% nesse estrato. No grupo inteiro, com 276 URLs, o limite é 1,4%.

### C8. Por que o github.io foi falso positivo? [baixa]
> O github.io é o domínio-raiz de hospedagem de páginas de terceiros; ele redireciona por quatro saltos e recebeu 50 pontos, o limite do nível alto. É o tipo de caso em que o Lupa erra por cautela: domínios que hospedam conteúdo de qualquer pessoa são usados por golpistas. Foi o único falso positivo em 485 benignas analisáveis.

### C9. As benignas internacionais servem para alguma coisa? [baixa]
> Pouco, e declaro isso. São o topo do ranking Tranco, sem estrato difícil, e cerca de 30% são domínios de infraestrutura sem site na raiz, como windowsupdate.com. Servem só como verificação de sanidade. Um grupo com sites navegáveis e estrato difícil está nos trabalhos futuros.

### C10. Precisão de 60 em 61 não depende da proporção de maliciosas na amostra? [baixa]
> Depende. A amostra tem metade maliciosa e metade benigna; no mundo real, a maioria dos links é benigna, e a precisão tenderia a ser menor. Por isso o número mais robusto é a taxa de falso positivo nas benignas, 0 em 276 brasileiras, que não depende dessa proporção.

### C11. Como foi calculado o kappa e o que significa 0,88? [média]
> O kappa de Cohen mede a concordância entre dois anotadores descontando a concordância que aconteceria por acaso. Os dois concordaram em 93,3% dos 120 itens no campo "é phishing?", e o kappa foi 0,88, que a escala de Landis e Koch chama de quase perfeita. A meta do projeto era 0,75.

---

## D. Sistema e arquitetura

### D1. Por que Node.js e TypeScript? [média]
> Porque o trabalho do worker é esperar respostas de rede: são seis APIs externas por hop. O modelo assíncrono do Node é bom para muitas chamadas de entrada e saída em paralelo. O TypeScript dá tipos para a composição do score, que tem muitos campos. E uso a mesma linguagem no frontend, com React.

### D2. Por que uma fila (BullMQ e Redis), e não analisar na própria requisição? [média]
> Porque a análise leva de segundos a mais de um minuto. Se fosse na requisição, o criador ficaria esperando e o servidor seguraria a conexão. Com a fila, a API responde na hora com o link pendente, o worker processa em segundo plano, com concorrência 2 e três tentativas com espera exponencial, e a página de preview acompanha até o resultado sair.

### D3. Por que PostgreSQL com JSONB? [baixa]
> As entidades principais (usuários, links, hops, denúncias) são relacionais, com chaves e restrições. Mas a composição do score e a análise de cada hop variam por fonte e mudaram durante o projeto; o JSONB guarda essa parte flexível sem migração a cada mudança, e ainda permite consulta.

### D4. Por que o score do link é o pior hop, e não a média? [alta]
> Porque a cadeia é tão segura quanto o elo mais fraco. Se um link passa por três sites limpos e um malicioso, a média diluiria o malicioso e o link pareceria seguro. Golpistas usam justamente isso: encadeiam saltos limpos para esconder o destino. Com o máximo, basta um hop ruim para o link inteiro ser tratado como ruim, e a interface destaca em qual hop o risco aparece.

### D5. Por que a soma dos tetos é 105 e não 100? [média]
> Os tetos foram revisados em relação ao planejamento para refletir o que cada fonte de fato aplica, e a soma ficou 105. O score é limitado a 100. Na prática, a saturação nunca teve efeito: nenhum score aditivo passou de 53 na avaliação.

### D6. Por que o Safe Browsing vale só 20 pontos, se é tão confiável? [média]
> Esse foi exatamente o problema que levou ao piso. Na soma, o Safe Browsing é um indício com 20 pontos. Mas estar na lista dele é um veredito, não um indício. Em vez de mudar os pesos, criei o piso: quando ele acusa, o hop vai a no mínimo 80. Assim a soma continua valendo para os casos sem veredito, e o veredito não é diluído.

### D7. O que é seguir a cadeia "sem executar JavaScript"? Redirecionamento por script escapa? [alta]
> O worker segue redirecionamentos HTTP, os códigos 301 e 302, e a marcação meta refresh do HTML, até 15 saltos, lendo só os primeiros 4 KB de cada resposta. Não executa JavaScript por segurança: executar código de uma página de golpe no servidor é um risco. Então, sim, um redirecionamento feito por script não é seguido pelo Lupa. Isso é compensado em parte pelo urlscan, que abre a página numa sandbox, executa o script e dá o veredito da página final.

**Apoio:** TG 2.3.1; ver também L6.

### D8. Por que o VirusTotal é consultado em série e as outras em paralelo? [baixa]
> Pelo limite do plano gratuito: 4 consultas por minuto. Em paralelo, as chamadas estourariam o limite e voltariam com erro. As outras fontes não têm esse limite tão baixo, então rodam em paralelo.

### D9. Como o slug é gerado? E colisões? [baixa]
> Oito caracteres aleatórios com a biblioteca nanoid, num alfabeto sem caracteres ambíguos, sem 0 e O, sem 1, I e l. Se houver colisão com um slug existente, a restrição de unicidade do banco falha e o sistema tenta de novo, até cinco vezes.

### D10. Como funciona a autenticação? [baixa]
> Cadastro e login devolvem um token JWT assinado pelo servidor; as senhas são guardadas com bcrypt, com custo 10. O papel de administrador é lido do banco a cada chamada das rotas de revisão, para que uma mudança de papel valha na hora.

### D11. Isso escala? Quanto custaria em produção? [média]
> Do jeito que está, não escala, e o motivo são as cotas, não o código. O VirusTotal grátis permite 500 consultas por dia, e o urlscan 1.000 submissões. Em produção seria preciso plano pago ou trocar fontes. O resto da arquitetura escala horizontalmente: a API é sem estado, com JWT, e é só subir mais workers na fila. Não fiz levantamento de custo das APIs pagas.

### D12. O que acontece se uma fonte externa cair? [média]
> A análise nunca trava por uma fonte. A fonte que falha fica marcada como indisponível, não como "limpa", e o score sai das demais. Foi uma correção importante: o URLhaus passou a exigir chave, a resposta de erro era lida como "sem registro", e a fonte deixou de pontuar sem aviso. Troquei pelo feed público e passei a marcar indisponibilidade.

### D13. Por que o critério "configurar alertas" está no diagrama e não foi implementado? [baixa]
> Ele dependia da re-análise periódica dos links, que o projeto deixava fora do escopo. Atualizei o diagrama para deixar isso explícito e registrei como trabalho futuro. A tabela de alertas ficou criada no banco, sem uso.

### D14. Tem testes de frontend? [baixa]
> Não automatizados. Os testes são do backend, 102, integrados ao banco e ao Redis, e do pipeline, 38. O frontend foi verificado por compilação e uso, e as telas do TG foram capturadas por automação.

### D15. Por que Docker? [baixa]
> Para que qualquer pessoa suba o sistema inteiro, com banco, fila, API, worker, interface e o pipeline de dados, com um comando, sem instalar nada além do Docker. Isso torna o ambiente reprodutível. Os resultados em si dependem das fontes externas, que mudam com o tempo.

---

## E. Segurança e privacidade do próprio Lupa

### E1. Mostrar a prévia de um site malicioso na tela crítica não é arriscado? [média]
> A prévia é uma imagem estática gerada pelo urlscan numa sandbox, não o site ao vivo. Nenhum código da página roda no navegador do visitante. E a URL bloqueada aparece como texto, sem link clicável.

### E2. Um atacante pode derrubar um site legítimo com denúncias em massa? [média]
> Não, porque a denúncia não altera o score. Ela só vai para uma fila de revisão humana. Além disso, há uma denúncia por link por sessão e no máximo 10 por hora por IP. Se a denúncia mexesse no score, seria um ataque de reputação fácil.

### E3. Como a denúncia trata dados pessoais (LGPD)? [média]
> A deduplicação precisa de um identificador, mas eu não guardo o IP. Guardo um HMAC do IP, do navegador e do dia, com um segredo do servidor: não dá para reverter sem a chave, e muda todo dia, então não serve para rastrear alguém. O ponto fraco é o campo livre de descrição, que pode conter dado pessoal digitado pelo usuário e não é filtrado; isso está nas limitações.

### E4. Enviar a URL do usuário para o urlscan não expõe dados? [média]
> Expõe ao urlscan, e está no TG. Uso a visibilidade "unlisted", que não lista o scan publicamente, mas o serviço recebe a URL. Se a URL tiver um token ou CPF na query, ele vai junto. Em produção, isso pediria aviso ao criador e a opção de não submeter.

### E5. Publicar 600 URLs maliciosas num dataset aberto não é perigoso? [baixa]
> Bases públicas como PhishTank e URLhaus fazem o mesmo, porque pesquisa precisa dos dados. O README tem aviso para não abrir as URLs em navegador, e a maioria já está fora do ar. Não publiquei os snapshots do HTML das páginas de golpe.

### E6. As URLs de phishing foram abertas no seu computador? [baixa]
> Não em navegador. O pipeline leu as páginas como texto, sem executar JavaScript, e com tamanho limitado. Os anotadores receberam as URLs como texto, sem link, com instrução para não abrir.

### E7. O destino pode mudar depois da análise? [alta]
> Pode, e é uma limitação. No Lupa o criador não edita o destino, mas um site intermediário controlado pelo atacante pode mudar o redirecionamento depois que a análise terminou. O código tem re-análise automática, mas ela ficou desligada porque o projeto a colocou fora do escopo; existe o botão de reanalisar. A solução seria reanalisar periodicamente ou no momento do clique, com cache curto.

**Apoio:** ver L4.

### E8. E se o próprio golpista usar o Lupa para encurtar o link dele? [alta]
> Ele pode, como pode usar qualquer encurtador. A diferença é que, no Lupa, quem clica vê a análise antes. Se uma lista conhece o golpe, o link é bloqueado. O risco é o golpe novo, que nenhuma fonte conhece: ele sai como risco baixo. Por isso a denúncia existe em qualquer nível, e é o argumento para não escrever "seguro" na tela verde (ver L2).

---

## F. Dataset e anotação

### F1. Por que não usou o CERT.br e a SaferNet, como previa o projeto? [média]
> Porque eles divulgam publicamente só indicadores agregados, sem listas de URLs. Não fiz pedido formal de dados, e digo isso no TG: não foram solicitados, não foram negados. O PhishTank está com o cadastro de novos usuários fechado, e o URLhaus é de malware: no export de 72.475 entradas, só 42 tinham domínio .br, todas de malware. Usei fontes abertas com filtro geográfico: urlscan, PhishStats, Phishing.Database e OpenPhish.

**Apoio:** TG 2.3.4.

### F2. O dataset tem 1.200 URLs. O projeto falava em 600? [baixa]
> O projeto tinha os dois números: 600 numa seção e quatro grupos de 300 em outra. Publiquei as 1.200 usadas na avaliação, para que qualquer pessoa reproduza as tabelas do TG.

### F3. Quem foi o anotador B? Ele é independente? [média]
> Um colega do curso de Análise e Desenvolvimento de Sistemas. Trabalhou na própria planilha, com os mesmos itens em outra ordem, sem ver o grupo, o rótulo de origem nem o score do Lupa, e sem conversar comigo durante a anotação. Não é especialista em segurança, e isso é uma limitação; por isso as benignas entraram na amostra como controle.

### F4. Os anotadores concordaram com o rótulo de origem em só 73%. Um quarto dos rótulos está errado? [alta]
> Não necessariamente errado. Os 26% incluem os "não sei": cada anotador marcou "não sei" em 17 itens, e um terço das maliciosas da amostra já estava fora do ar, então só havia a URL para julgar. Mas há ruído real, sim, como a página da Nota Fiscal. Por isso o dataset traz o rótulo humano onde os dois concordaram e sinaliza os rótulos suspeitos.

### F5. Kappa de 1,00 em tipo de golpe com 24 itens não é suspeito? [média]
> É um número com amostra pequena, por isso reporto o N ao lado. Só comparei tipo de golpe e marca nos 24 itens que os dois anotadores consideraram golpe, e nesses o tipo era evidente pela URL e pelo texto. A meta do projeto era sobre o campo principal, "é phishing?", com 120 itens e kappa 0,88.

### F6. A IA não influenciou a anotação? [média]
> A classificação de cada URL foi feita por cada anotador. A IA foi usada só para ajudar a redigir o texto das observações, a coluna de comentários. Está declarado na seção 2.2 e na 3.2.6.

### F7. O que é FAIR e como o dataset atende? [baixa]
> Achável, acessível, interoperável e reutilizável. O dataset tem DOI no Zenodo (achável e acessível), CSV com JSON Schema e script de validação (interoperável), licença CC BY 4.0 e README com critérios de coleta, campos, limitações e citação (reutilizável).

### F8. Como o idioma do conteúdo foi detectado? [baixa]
> Por uma heurística própria, sem biblioteca: conta palavras funcionais de português, inglês e espanhol no texto visível, e distingue português do Brasil por marcadores como R$, CPF, Pix e "você". Foi validada por testes e conferência manual de 21 páginas, sem medida formal de acurácia. Em site invadido, o idioma detectado é o do site hospedeiro.

### F9. Por que o campo "vetor de distribuição" é "desconhecido" em todas? [baixa]
> Porque os feeds não informam por onde o link circulou. Esse campo só pode vir de denúncia de usuário, que pergunta onde o link foi recebido. É uma das razões para a denúncia existir.

---

## G. Usuários e fricção

### G1. Bloquear sem botão não contradiz Thaler e Sunstein, "sem restringir a liberdade"? [média]
> No crítico, é uma exceção consciente. Nos níveis alto e baixo, a pessoa decide: no alto, com uma espera de cinco segundos; no baixo, livremente. No crítico, uma lista confiável já confirmou a ameaça, e os estudos de Saka e de Lain mostram que a proteção não deve depender de a pessoa ler o aviso. E a URL continua visível como texto: o Lupa não impede o acesso, só não o facilita.

### G2. Por que cinco segundos? [baixa]
> É a fricção do projeto: tempo suficiente para a pessoa ler o motivo antes de o botão aparecer, curto o bastante para não punir quem tem certeza. Não foi calibrado com dados. No formulário, ninguém seguiria na tela alta.

### G3. Três de nove leram a tela alta como "muito perigosa". O nível alto é desnecessário? [média]
> Para a proteção, o erro é conservador: ninguém seguiu, e é melhor exagerar o risco do que subestimar. Para a clareza, mostra que a diferença entre alto e crítico foi menos percebida. Seria um ponto a melhorar no texto e na cor da tela, em um teste maior.

### G4. A amostra é de pessoas com pós-graduação. Isso não enviesa? [baixa]
> Enviesa para cima, provavelmente. Quatro tinham pós-graduação e nenhuma era de TI. Por isso chamo de piloto exploratório e não generalizo. Mas oito das nove já tinham recebido golpe com link, e seis já tinham clicado em um: é um público exposto ao problema.

### G5. Por que não dizer o nível de risco nas telas do formulário? [baixa]
> Para medir se a tela comunica sozinha. Se o formulário dissesse "esta é a tela crítica", eu estaria medindo a leitura do rótulo, não da tela.

---

## H. Trabalhos relacionados e comparações

### H1. O Chrome já avisa com o Safe Browsing. Para que o Lupa? [alta]
> O Chrome avisa quando a URL está na lista do Google, e só no navegador dele. O Lupa usa o Safe Browsing como uma de seis fontes, segue os saltos antes do clique e funciona em qualquer navegador, inclusive no navegador interno do WhatsApp. E explica o motivo. Na minha amostra, o Safe Browsing sozinho marcou 5% das maliciosas brasileiras; não é suficiente.

**Apoio:** TG 1.5 e 1.6; há um print do aviso do Chrome para a mesma URL da tela crítica (`tg/docs/img/chrome-safe-browsing-login-pjacesso.png`).

### H2. Os classificadores de aprendizado de máquina da literatura passam de 96% de acurácia. Por que não usar um? [alta]
> Esses números são medidos nos próprios datasets internacionais, em geral com amostras equilibradas e URLs da mesma época. Não sabemos como se comportam no golpe brasileiro recente; é justamente a lacuna de dados que o trabalho aponta. Não usei aprendizado de máquina porque o objetivo era um score explicável, em que o usuário vê a contribuição de cada fonte, e porque eu não tinha dados brasileiros rotulados para treinar. O Lupa-BR Dataset é um passo para isso.

### H3. Qual a diferença para o Gochhait, que também é um encurtador seguro? [baixa]
> O trabalho do Gochhait protege o próprio link curto contra sequestro e redirecionamento para publicidade. Ele não descreve análise por hop nem score explicável para o usuário. O Lupa analisa o destino e cada salto com fontes externas.

### H4. E o Bitly, que tem detecção de ameaças? [média]
> O Bitly e o Rebrandly verificam o link na criação, pela documentação pública deles, e bloqueiam o que consideram de risco. Não mostram ao visitante por que um link é seguro ou não, não analisam cada salto na frente do usuário e não têm modelo brasileiro. Não sei o que fazem internamente além do que documentam.

### H5. E a Cloudflare? [baixa]
> A Cloudflare tem um varredor de URLs e filtragem de DNS por categoria de risco, mas são produtos corporativos e fechados, sem encurtador, sem score explicável por hop e sem modelo brasileiro. O varredor dela está nos trabalhos futuros como possível sétima fonte.

### H6. Por que esses trabalhos, e não outros? [baixa]
> Busquei no Google Acadêmico, IEEE Xplore, ACM Digital Library, arXiv e bases de teses brasileiras, e escolhi os que tratam de encurtadores, de detecção de phishing com recorte brasileiro, de agregação de fontes e de avisos de segurança. Conferi cada citação na fonte; algumas do projeto estavam com autoria errada e foram corrigidas.

---

## I. Processo, projeto e uso de IA

### I1. O que mudou em relação ao projeto (PTG)? [média]
> Seis coisas principais. Os tetos foram revisados e a soma ficou 105. Acrescentei a regra de piso. O risco crítico bloqueia, em vez de pedir confirmação digitada. O léxico ficou em constantes no código, não em JSON. Os pesos do léxico são fixos, não calibrados por frequência. E as fontes de coleta mudaram, porque CERT.br e SaferNet não publicam URLs. Todas estão no TG.

### I2. Quanto tempo levou e como organizou? [baixa]
> Comecei em junho, com a infraestrutura e a API, depois as integrações, o score, a interface e a fricção. Em outubro vieram a coleta, o experimento, a anotação e o formulário. Registrei cada decisão técnica com data e motivo no arquivo DECISIONS do repositório.

### I3. O que foi mais difícil? [média]
> Conseguir dados brasileiros confiáveis. As fontes que o projeto previa não publicam URLs, os feeds têm ruído e o phishing sai do ar em dias. Boa parte do trabalho foi montar grupos comparáveis sem favorecer o léxico.

### I4. O que você faria diferente? [alta]
> Três coisas. Testaria o caminho completo de cada fonte, inclusive a submissão de URL nova ao VirusTotal, antes da coleta, para pegar o defeito. Faria um piloto pequeno do experimento antes de fixar os pesos, para ver que o léxico não conseguiria cruzar o limiar. E capturaria as maliciosas logo que coletadas, para perder menos URLs.

### I5. Como sabe que o código que a IA ajudou a escrever está certo? [média]
> Pelos testes e pela conferência com dados reais. São 102 testes no backend, 80% das instruções cobertas, e 38 no pipeline. E vários defeitos foram achados olhando dados reais, como a contagem inflada de saltos no WhatsApp, que caiu de 15 para 7, e o URLhaus que deixou de responder. O defeito do VirusTotal mostra que teste não pega tudo, e por isso está declarado.

---

## J. Futuro e uso real

### J1. Qual o próximo passo mais importante? [alta]
> Analisar o conteúdo da página: extrair do HTML, sem executar JavaScript, sinais como pedido de senha, menção a Pix e CPF e marca no logotipo, e repetir a avaliação nos mesmos quatro grupos. É o que o resultado nulo do léxico aponta. O segundo é o veredito em duas fases, para o tempo.

### J2. Isso vira produto? [baixa]
> Exigiria planos pagos das fontes, re-análise periódica, proteção contra uso do worker para sondar a rede interna, e revisão do texto das telas. O que o TG entrega é o protótipo funcional, a avaliação e os dados.

### J3. Como o veredito em duas fases funcionaria? [média]
> O primeiro veredito sai em poucos segundos com as fontes rápidas: Safe Browsing (cerca de 0,2 s), léxico local, índice do URLhaus em memória e WHOIS. Se uma lista já acusa, o link é bloqueado na hora. O veredito completo, com VirusTotal e urlscan, chega depois e só pode elevar o risco.

### J4. A denúncia vai alimentar o dataset? [baixa]
> Só as confirmadas por revisão humana. Existe um script que exporta as denúncias confirmadas no formato do dataset. Denúncia bruta é sinal ruidoso.

---

## K. Conceitos (perguntas de definição)

| Pergunta | Resposta curta |
|---|---|
| O que é um hop? | Cada salto de uma cadeia de redirecionamento: cada endereço por onde o clique passa até o destino final. |
| 301 × 302? | 301 é redirecionamento permanente; 302, temporário. Encurtadores usam os dois. O Lupa segue os dois e também o meta refresh do HTML. |
| Phishing × malware? | Phishing engana a pessoa para ela entregar dados (página falsa de banco). Malware é software malicioso baixado ou executado. O URLhaus é de malware; o foco do Lupa é phishing. |
| Typosquatting × ataque homográfico? | Typosquatting troca ou repete caracteres parecidos (1tau, itauu). Homográfico usa caracteres de outros alfabetos idênticos na tela (o "а" cirílico); aparece como domínio `xn--`, e o Lupa avisa quando vê. |
| Threat intelligence? | Dados, ferramentas e práticas para identificar e compartilhar informação sobre ameaças conhecidas; no Lupa, as listas e serviços consultados. |
| Fricção adaptativa? | O obstáculo entre o usuário e a ação cresce com o risco: nenhum no baixo, espera no alto, bloqueio no crítico. |
| Falso positivo × falso negativo? | Falso positivo: legítimo marcado como risco. Falso negativo: malicioso marcado como seguro. No Lupa, 0,0% e 92,3% nos grupos brasileiros. |
| Precisão × revocação (recall)? | Precisão: dos que o sistema acusou, quantos eram maliciosos (60 de 61). Revocação: dos maliciosos, quantos ele acusou (7,7% nas BR). |
| P95? | Tempo dentro do qual 95% das análises terminaram. |
| Intervalo de confiança de 95%? | Faixa de valores compatíveis com os dados; com o método repetido muitas vezes, 95% dessas faixas conteriam o valor verdadeiro. |
| Kappa de Cohen? | Concordância entre dois avaliadores descontando o acaso; 0 = acaso, 1 = perfeita. |
| HMAC? | Hash com chave secreta: só quem tem a chave consegue gerar ou conferir o valor. Diferente de um hash comum, que qualquer um recalcula. |
| JWT? | Token assinado que carrega a identidade do usuário; o servidor confere a assinatura sem consultar sessão no banco. |
| bcrypt? | Função de hash de senha lenta de propósito e com sal, para dificultar ataque por força bruta. |
| JSONB? | Tipo do PostgreSQL que guarda JSON em formato binário, com índice e consulta. |
| BullMQ? | Biblioteca de filas sobre o Redis para processar tarefas em segundo plano, com tentativas e concorrência. |
| DOI? | Identificador permanente de um objeto digital; o do dataset aponta para o registro no Zenodo. |
| CC BY 4.0? | Licença que permite usar, modificar e redistribuir, inclusive comercialmente, desde que se dê o crédito. |
| SUS? | System Usability Scale: questionário de 10 itens com nota de 0 a 100; média de referência 68. |
| Pesquisa aplicada × experimental? | Aplicada é quanto à finalidade (gera produto para um problema concreto); experimental é quanto ao procedimento (manipula uma variável e observa o efeito). O trabalho é as duas coisas. |
| Circularidade? | Escolher os dados de teste pelos mesmos sinais que o modelo usa, o que infla o resultado do modelo. |

---

## L. Pontos fracos fora do TG

Encontrados ao conferir o dataset publicado e o código. O TG não os discute; a banca pode achá-los (o dataset e o repositório são
públicos). Não precisam entrar nos slides. Se surgirem, assuma, dê o tamanho do efeito e diga o que faria.

### L1. "Seu léxico marca a operadora Oi em domínios que não têm nada a ver com ela." [baixa, mas grave se vier]
**O que acontece:** a marca é procurada como trecho do nome do host, também depois da normalização de typosquatting (por exemplo, "l" vira "i").
Marcas curtas casam por acaso: `madrugadaolanches.com.br` vira "…aoianches…" e contém "oi". Nas maliciosas BR analisadas, 31 das 55 URLs
em que o léxico pontuou tiveram `brand:oi`; nas benignas BR, 12. Está na coluna `features_lexicas` do dataset.
> É verdade: a correspondência de marca é por trecho do nome, e marcas de duas letras, como Oi, casam por acaso. Percebi isso revisando os dados e não alterei depois da coleta. Não muda a conclusão, porque o léxico nunca decidiu uma classificação; mas significa que parte dos pontos que ele deu era ruído, o que reforça que o sinal da URL é fraco. A correção é comparar por palavra inteira, separando o domínio nos hífens e pontos.

### L2. "A tela verde diz 'Link verificado'. Com 92% de falsos negativos, isso não dá falsa segurança?" [média]
**O que acontece:** a tela de risco baixo mostra selo verde, "Link verificado" e "Nenhuma ameaça detectada"; no formulário, 9 de 9 a leram como "seguro".
> É o ponto mais sério do trabalho do lado do usuário, e o próprio Saka, que eu cito, mostra que um conselho impreciso piora a decisão. A tela diz "nenhuma ameaça detectada", e não "seguro", mas o selo verde comunica segurança. Com a detecção que medi, o texto certo seria "nenhuma fonte conhece ameaça neste link; isso não garante que ele seja seguro". É a primeira mudança que eu faria na interface, e o formulário mostra por que: todos leram a tela como segura.

### L3. "O worker segue qualquer URL. Dá para usar o Lupa para acessar a rede interna (SSRF)?" [média, banca de segurança]
**O que acontece:** a validação de entrada só aceita `http` e `https`; não há bloqueio de endereços privados (`localhost`, rede do Docker, `169.254.169.254`).
> Hoje dá, e é uma limitação para produção. O worker só lê os primeiros 4 KB de cada resposta e a interface mostra o código HTTP e o endereço, não o conteúdo; mas alguém conseguiria descobrir quais endereços internos respondem. A correção é resolver o DNS e recusar endereços privados e de loopback em cada hop, inclusive depois de redirecionamentos. Como o protótipo roda em rede local, não tratei.

### L4. "No começo você critica o Bitly porque o destino pode mudar depois da criação. O Lupa não tem o mesmo problema?" [média]
> Em parte. No Lupa o criador não edita o destino, então o truque de trocar o link depois de verificado não existe. Mas, se um salto intermediário for de um site do atacante, ele pode mudar o redirecionamento depois da análise. O código tem re-análise automática, desligada porque o projeto a deixou fora do escopo. A solução é reanalisar no clique quando a análise for antiga.

### L5. "A submissão ao VirusTotal também expõe a URL, não só o urlscan." [baixa]
> Sim. Quando a URL é nova para o VirusTotal, o Lupa a submete, e ela passa a existir na base do VirusTotal, visível a assinantes. O TG trata a exposição pelo urlscan; a do VirusTotal é do mesmo tipo e deveria estar lá também. Em produção, o caminho é consultar sem submeter ou avisar o criador.

### L6. "Um redirecionamento por JavaScript passa despercebido?" [média]
> Passa pela cadeia do Lupa, sim: o worker não executa JavaScript, por segurança. O urlscan compensa em parte, porque abre a página numa sandbox e executa o script. É uma das razões para olhar o conteúdo da página no trabalho futuro.

### L7. "O experimento testou a análise por hop?" [média]
**O que acontece:** nas maliciosas BR analisadas, só 27 de 181 tinham mais de um hop (máximo 3); nas internacionais, 25 de 218.
> Não como variável: a variável do experimento foi o léxico. As URLs vieram de feeds, que em geral publicam o endereço final, então a maioria tinha um salto só. A análise por hop foi demonstrada funcionalmente: 1.446 hops analisados, 100% das cadeias seguidas até o fim, e casos reais como a cadeia de sete saltos até o WhatsApp. Medir o ganho da análise por hop exigiria um grupo de links encurtados reais, o que fica como trabalho futuro.

### L8. "Das maliciosas brasileiras anotadas, quantas eram golpe mesmo?" [baixa]
**O que acontece:** das 30 maliciosas BR da amostra anotada, o consenso dos dois anotadores confirmou golpe em 10 (8 "não", 7 "não sei", 5 sem consenso), e "visa o Brasil" em 12. Muitas estavam fora do ar e só havia a URL.
> Na amostra, os dois anotadores confirmaram golpe em 10 das 30, e a maior parte das outras estava fora do ar ou ficou em "não sei". Isso mostra que o grupo de maliciosas brasileiras tem ruído e que a taxa de detecção absoluta é incerta; por isso sinalizei os rótulos e publiquei o rótulo humano. A comparação A × B não muda, porque é pareada.

---

## Frases prontas

- Quando não souber: "Não medi isso. O que eu medi foi…"
- Quando a crítica estiver certa: "Concordo, e está nas limitações, seção 3.3." (ou "e é a primeira coisa que eu mudaria")
- Quando a pergunta for longa: "Se eu entendi, a pergunta é… É isso?"
- Quando a resposta estiver no TG: "Está na seção X do trabalho, com a tabela Y."
- Para fechar a resposta: "Isso responde?"
