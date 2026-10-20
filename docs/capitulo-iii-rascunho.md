# Rascunho do Capítulo III e do Resumo (com os números da avaliação de 14 a 17/10/2026)

> **Substituído em 17/10/2026** pelo documento completo `docs/TG_Lupa_rascunho.docx` (pendências em vermelho), que inclui a correção sobre o VirusTotal (ver `avaliacao-resultados-parciais.md` §11) e a cobertura por hop.

Rascunho para o TG, seguindo o Modelo TG ADS. Todos os números vêm de [avaliacao-resultados-parciais.md](avaliacao-resultados-parciais.md) e de `lupa_pipeline/resultados/resultado_ab.md`.
Trechos marcados com **[PENDENTE]** dependem de dados que ainda não existem (kappa, usuários, prints). Revisar o tom com o orientador. Nenhuma citação foi inventada: onde falta referência, está indicado.

---

## Resumo (versão com resultados)

O Lupa é um encurtador de URLs que analisa cada salto da cadeia de redirecionamento com seis fontes de segurança (VirusTotal, Google Safe Browsing, urlscan.io, PhishTank/URLhaus,
WHOIS/SSL e um modelo léxico para o ecossistema brasileiro de fraude digital), agrega o risco pelo elo mais fraco e aplica fricção adaptativa em três níveis. Avaliou-se o sistema sobre quatro
conjuntos de 300 URLs (maliciosas e benignas, brasileiras e internacionais), comparando o score com e sem o léxico brasileiro. Encontrou-se que o sistema não gerou falsos positivos em benignas
brasileiras (0,0%; IC 95% de 0,0 a 1,4%), mas detectou apenas 7,7% das maliciosas brasileiras analisáveis, contra 21,1% das internacionais. O léxico brasileiro não produziu ganho mensurável de
detecção (0,0 ponto percentual; meta de 8) e o tempo de análise (P95 de cerca de 85 s) ficou muito acima da meta de 8 s. Conclui-se que a hipótese central não foi confirmada com o léxico aplicado
somente à URL, e que o principal limite está na falta de sinal de conteúdo e na baixa cobertura das fontes globais sobre o phishing brasileiro.

---

## 3.2 Implementação, avaliação e análise dos testes

### 3.2.1 Desenho da avaliação
A avaliação seguiu o delineamento experimental do PTG: quatro grupos de 300 URLs (maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais), sorteados com semente fixa (42).
Cada URL foi submetida à API do Lupa pelo script `collect`, dentro de contêineres Docker, com o cache das fontes externas zerado antes do início e **sem alteração do algoritmo durante a coleta**.
Para cada URL registrou-se o score final (com léxico BR) e o score final sem a contribuição do léxico, calculado pelo próprio worker a partir das mesmas respostas das fontes (variante exata, sem
subtração posterior). Considerou-se **positiva** a URL com score ≥ 50 (tier alto ou crítico).

Para evitar circularidade, as maliciosas foram escolhidas por critérios independentes do vocabulário do léxico (país de hospedagem, no caso das brasileiras). As benignas brasileiras incluem um estrato
adversarial (`institucional_dificil`: bancos, governo, serviços com URLs parecidas com golpes) e um estrato `popular`.

Estatística: proporções com intervalo de confiança de 95% de Wilson; diferença pareada entre os dois scores com IC por aproximação normal; teste de McNemar exato para as discordâncias.
Cada resultado é apresentado em duas leituras: **analisáveis** (URLs que responderam e foram seguidas) e **todas** (erro conta como não detectada, nunca como acerto).

### 3.2.2 Resultados

**Tabela 1.** Resultados por grupo (score ≥ 50 = positivo).
| Grupo | URLs | Analisáveis | Positivas | Taxa (IC 95%) | Ganho do léxico BR (A−B) | P95 (s) |
|---|---|---|---|---|---|---|
| Maliciosas BR | 300 | 181 | 14 | detecção 7,7% (4,7–12,6) | 0,0 pp | 83,3 |
| Maliciosas internacionais | 300 | 218 | 46 | detecção 21,1% (16,2–27,0) | 0,0 pp | 84,2 |
| Benignas BR | 300 | 276 | 0 | falso positivo 0,0% (0,0–1,4) | 0,0 pp | 88,7 |
| Benignas internacionais | 300 | 209 | 1 | falso positivo 0,5% (0,1–2,7) | 0,0 pp | 83,0 |

Fonte: Autor do trabalho.

**Tabela 2.** Metas do PTG (seção 3.6) e resultado.
| Métrica | Meta | Resultado | Situação |
|---|---|---|---|
| Falso positivo em benignas BR | < 5% | 0,0% (IC superior 1,4%) | atingida |
| Aumento de FP causado pelo léxico | ≤ 2 pp | 0,0 pp | atingida |
| Ganho de detecção com o léxico em maliciosas BR | ≥ 8 pp | 0,0 pp | **não atingida** |
| Falso negativo em maliciosas BR | ≤ 7% | 92,3% (167 de 181) | **não atingida** |
| Acurácia geral | ≥ 90% | 61,5% (544 de 884 analisáveis; 63,5% só nos grupos BR) | **não atingida** |
| Tempo de análise P95 | ≤ 8 s | cerca de 83 a 89 s (mediana de 13 a 33 s) | **não atingida** |
| Marcas brasileiras mapeadas | ≥ 30 | 30 | atingida |
| Cobertura por hop ≥ 95% | ≥ 95% | **[PENDENTE]**: definir a métrica | — |

Fonte: Autor do trabalho.

**URLs não analisáveis.** Das 1.200 URLs, 316 não puderam ser seguidas (119 nas maliciosas BR, 82 nas maliciosas internacionais, 24 nas benignas BR e 91 nas benignas internacionais). O motivo dominante foi a ausência de DNS
(a URL já saiu do ar): 88 de 119 nas maliciosas BR. O decaimento de URLs de phishing é esperado e foi tratado como "não avaliado", jamais como "baixo".

**Cobertura das fontes (URLs com pelo menos 1 ponto da fonte).**
| Fonte | Maliciosas BR (181) | Maliciosas internacionais (218) |
|---|---|---|
| VirusTotal | 94 (52%) | 106 (49%) |
| Google Safe Browsing | 9 (5%) | 37 (17%) |
| urlscan.io | 5 (3%) | 23 (11%) |
| PhishTank/URLhaus | 0 | 0 |

O Safe Browsing e o urlscan sinalizaram três a quatro vezes mais phishing internacional do que brasileiro. PhishTank e URLhaus não tiveram nenhum acerto em 1.399 consultas, com a fonte disponível
(`urlhausDisponivel = true`): o phishing da amostra não está nessas bases, e o URLhaus é majoritariamente de malware. Isso é um resultado, não uma falha de integração.

### 3.2.3 Análise
1. **Falsos positivos baixos, mas o rigor é parcial.** Nenhuma benigna brasileira foi marcada. No estrato difícil (71 URLs) o limite superior do IC (5,1%) ultrapassa a meta; afirma-se que não houve
   falso positivo, não que a taxa seja comprovadamente inferior a 5% nesse estrato.
2. **O ganho do léxico foi nulo.** O léxico contribuiu com algum ponto em 55 das 181 maliciosas BR analisadas (30%), no máximo 8 de 15 possíveis. Nenhum score aditivo (soma ponderada sem pisos) chegou a 35,
   com ou sem léxico. As 14 detecções brasileiras vieram dos pisos de evidência definitiva (Safe Browsing ou urlscan malicioso levam o score a ≥ 50 ou 80), nos quais o léxico é irrelevante. Em outras
   palavras, o léxico nunca foi o fator que fez uma URL cruzar o limiar.
3. **Causa provável.** Muitas maliciosas brasileiras da amostra são sites legítimos comprometidos, servindo kits de phishing em caminhos internos; o domínio e o texto da URL não trazem vocabulário de
   golpe. Entre as BR que responderam, apenas 51% estavam em português (59 de 116), o que mostra que hospedagem no Brasil não implica golpe em português. Um léxico que lê só a URL tem pouco o que detectar nesses casos.
   Esta é uma hipótese explicativa; não foi testada com leitura do conteúdo.
4. **Cobertura desigual das fontes globais.** A detecção de maliciosas internacionais (21,1%) é quase três vezes a das brasileiras (7,7%), em linha com a motivação do trabalho (fontes globais cobrem
   pouco o phishing brasileiro). A comparação tem viés de vivacidade e de seleção (73% das internacionais analisáveis contra 60% das brasileiras); deve ser lida como indício.
5. **Tempo.** O VirusTotal em plano gratuito (4 requisições por minuto) domina a latência; a meta de 8 s não é atingível com essa fonte e a arquitetura síncrona do veredito. O resultado do PTG
   deve ser reformulado como "veredito parcial em poucos segundos, completo depois" (ver `limitacoes-ssl-e-p95.md`).
6. **Benignas internacionais.** Cerca de 30% do grupo é infraestrutura de rede sem site na raiz (`windowsupdate.com`, `ytimg.com`); o grupo foi construído a partir do topo do Tranco, sem estrato difícil,
   e serve apenas como sanidade. O único falso positivo foi `github.io` (domínio-raiz de hospedagem de terceiros, 4 hops, score 50).

### 3.2.4 Ameaças à validade
- **Decaimento temporal:** as maliciosas foram capturadas dias ou semanas antes da avaliação; 40% (BR) e 27% (internacionais) já estavam fora do ar.
- **Ruído nos rótulos de origem:** feeds contêm URLs legítimas (ex.: `nfe.fazenda.gov.br` rotulada como maliciosa, score 0). A anotação humana da amostra de 120 itens mede esse ruído **[PENDENTE: kappa]**.
- **Viés de vivacidade entre grupos** (60% contra 73% analisáveis).
- **Execução única:** as fontes externas variam no tempo; a data de cada grupo está registrada (14 a 17/10/2026).
- **Estratos:** 127 benignas BR ficaram sem estrato (fonte `manual`); reporta-se o total e os estratos existentes.
- **Circularidade:** mitigada pela seleção independente por país de hospedagem; permanece o risco de os feeds já refletirem o que as próprias fontes do Lupa detectam.

### 3.2.5 Testes de software
Suítes automatizadas do backend (jest, dentro do contêiner) e do pipeline (unittest, 16 testes). **[PENDENTE]** relatório de cobertura e tabela de cenários de aceitação por tier.

### 3.2.6 Anotação e avaliação com usuários
Amostra estratificada de 120 URLs (10%) anotada por dois anotadores independentes, às cegas; meta de kappa de Cohen ≥ 0,75 **[PENDENTE: resultados em `resultado_kappa.md`]**. Formulário de usabilidade (SUS)
**[PENDENTE]**.

---

## 3.4 Trabalhos futuros
1. **Analisar o conteúdo da página, e não apenas a URL.** O resultado nulo do léxico sugere que o sinal brasileiro mais forte está no texto e na estrutura da página (menção a Pix, CPF, pedido de senha,
   marca no logotipo), que sites comprometidos escondem na URL. Propõe-se extrair esses sinais com análise estática do HTML (sem executar JavaScript) e reavaliar o ganho sobre os mesmos quatro grupos.
2. **Mais fontes e maior cota.** Avaliar outras fontes de reputação (por exemplo, o varredor de URLs da Cloudflare) e planos pagos do VirusTotal para reduzir a latência.
3. **Veredito em duas fases.** Retornar um veredito parcial com as fontes rápidas e completar quando as lentas respondem, redefinindo a métrica de tempo.
4. **Benignas internacionais com sites navegáveis e estrato difícil**, em substituição ao topo do Tranco.
5. **Coleta contínua e captura imediata das maliciosas**, para reduzir o efeito do decaimento.
6. **Calibração dos pesos** com dados rotulados (os pesos atuais são fixos, definidos a priori).
7. **Publicação do Lupa-BR Dataset** (Zenodo, DOI, licença CC-BY 4.0) após validação pelo orientador.

## 3.5 Considerações finais
Este trabalho construiu um encurtador de URLs com análise por salto e fricção adaptativa, e avaliou-o sobre 1.200 URLs em quatro grupos. O sistema atendeu à meta de falsos positivos em benignas brasileiras e
cumpriu o requisito de mapear ao menos 30 marcas, mas não alcançou as metas de ganho do léxico brasileiro, de detecção de maliciosas brasileiras, de acurácia geral e de tempo de análise.
Respondendo às questões norteadoras: o léxico brasileiro aplicado apenas à URL não elevou a acurácia; a combinação de fontes reduziu falsos positivos, mas detectou pouco do phishing brasileiro recente; e a
fricção adaptativa foi implementada em três níveis **[PENDENTE: avaliação com usuários]**. O resultado negativo é informativo: indica que a diferença entre fraudes brasileiras e internacionais não está
no texto da URL, e aponta a análise de conteúdo como o caminho mais promissor.
