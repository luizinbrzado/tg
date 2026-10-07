# Piso de score por evidência definitiva

Registro da alteração no algoritmo de scoring, com o motivo, para uso no TG (capítulo de implementação/resultados).

## O problema observado (07/10/2026)

Ao testar o Lupa com uma URL de phishing real e ativa
(`https://www.anahirschle.com.br/css/domains/eovlogin.php`, caminho típico de kit de phishing de webmail), o sistema
classificou o link como **Risco Baixo, score 48/100**, embora duas fontes tivessem acusado a ameaça no máximo de sua escala:

| Fonte | Pontos |
|---|---|
| Google Safe Browsing | 20 (ameaça confirmada) |
| urlscan.io | 20 (veredito malicioso) |
| WHOIS/SSL | 3 |
| VirusTotal | 5 |
| Léxico BR | 0 |
| PhishTank/URLhaus | 0 |
| **Soma** | **48 → tier "baixo" (< 50)** |

![Tela de detalhe do link: score 48, Risco Baixo, com Safe Browsing e urlscan no máximo](img/score-aditivo-phishing-classificado-baixo.png)

Recorte das fontes de análise:

![Fontes de análise: urlscan 20/15, Safe Browsing 20/20](img/score-aditivo-fontes-recorte.png)

## Causa

O score do hop era a **soma ponderada** das seis fontes, cada uma com teto próprio. Isso trata como "indício" o que, em
algumas fontes, é **veredito**:

- **Google Safe Browsing** e **PhishTank/URLhaus** são listas curadas: estar na lista significa que o alvo já foi
  verificado como ameaça. Mas o Safe Browsing vale no máximo 20 pontos, então, sozinho, jamais chegaria ao tier "alto" (50).
- Um phishing recém-publicado costuma ter poucas detecções no VirusTotal (aqui, 5/30) e domínio comprometido antigo
  (WHOIS não penaliza), de modo que a soma fica abaixo do limiar mesmo com alertas definitivos.

Resultado: **falso negativo com consequência direta para o usuário**, pois a tela de fricção de baixo risco deixa
prosseguir sem atrito. Em um sistema cujo objetivo é proteger contra golpes, esse é o pior tipo de erro.

(Observação relacionada: a barra "20/15" do urlscan nos prints é a inconsistência entre `SOURCE_MAX` e o teto real da fonte. Foi corrigida em seguida — ver DECISIONS.md, "Tetos exibidos por fonte alinhados aos tetos reais" —, mas os prints acima foram feitos antes dessa correção.)

## Mudança

`backend/src/services/scoring.ts` — `applyEvidenceFloor`, chamada em `worker/processor.ts` para cada hop:

| Evidência | Piso do score do hop | Tier mínimo |
|---|---|---|
| Safe Browsing com ameaça | 80 | crítico |
| PhishTank verificado ou URLhaus online (score ≥ 12) | 80 | crítico |
| urlscan com veredito `malicious` | 50 | alto |

- O piso só **eleva**; nunca reduz um score aditivo maior.
- URLhaus offline (5 pts) não dispara piso, pois é registro histórico.
- O **score aditivo puro** continua registrado em `hop.analise.scoreAditivo`, e os motivos do escalonamento em
  `hop.analise.escalonamento`. Isso mantém a rastreabilidade e permite o experimento A/B (com/sem léxico BR)
  sobre o score aditivo, sem contaminação pelos pisos.
- A agregação entre hops continua sendo o **máximo** (princípio do elo mais fraco).

## Resultado após a correção (07/10/2026)

O mesmo link, reanalisado com o piso ativo, passou a **Risco Crítico, 80/100**. Os pontos de cada fonte são exatamente os
mesmos de antes (urlscan 20, Safe Browsing 20, VirusTotal 5, WHOIS 3): o que mudou foi só a regra de agregação, que agora
reconhece o alerta do Safe Browsing como evidência definitiva e eleva o hop ao piso de 80.

![Tela de detalhe do link após a correção: Risco Crítico, score 80](img/score-piso-phishing-classificado-critico.png)

Recorte das fontes (idêntico ao anterior, confirmando que as fontes não mudaram):

![Fontes de análise após a correção: mesmos valores, score final 80](img/score-piso-fontes-recorte.png)

| | Antes | Depois |
|---|---|---|
| Soma aditiva | 48 | 48 (preservada em `score_aditivo`) |
| Score final | 48 | **80** |
| Tier | Baixo | **Crítico** |
| Tela de fricção | prosseguir sem atrito | bloqueio, sem botão de prosseguir |

## Pontos a validar com o orientador

1. A regra de piso é uma extensão do Quadro 3 do PTG (soma ponderada pura). Ela deve ser descrita no texto como
   "regra de evidência definitiva" e justificada pelo caso acima.
2. **Impacto no experimento (Marco 11):** URLs presentes no Safe Browsing/PhishTank serão críticas com ou sem o léxico
   BR, logo o experimento deve usar `scoreAditivo` (e não `score_final`) para medir o ganho do léxico, e reportar
   separadamente o efeito do piso.
3. Os valores 80 e 50 são escolhas de projeto (o piso coincide com o início dos tiers crítico e alto); vale justificar
   ou calibrar com o dataset.
