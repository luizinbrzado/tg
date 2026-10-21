# Catálogo de telas do Lupa (prints para o TG)

Capturas de 07/10/2026 do sistema em execução, uma por tier de risco, cada uma com a **tela de detalhe** (visão do criador do
link) e a **tela de preview** (visão de quem clica). Substituem os protótipos das Figuras 4 a 6 do PTG. Cada legenda abaixo
traz o que a captura demonstra e como a nota foi composta.

> Todas as URLs de phishing foram **lidas como texto pelo Lupa e nunca abertas no navegador**.

## 1. Risco crítico: `login.pjacesso.ink` (score 80)

![Detalhe do link, risco crítico](img/tela-detalhe-critico-pjacesso.png)

![Preview, acesso bloqueado](img/tela-preview-critico-pjacesso.png)

- **Composição:** Safe Browsing 20/20, VirusTotal 4/25, WHOIS/SSL 3/10, urlscan 0/20. **Soma aditiva = 27** (abaixo de "alto").
- **O que demonstra:** o **piso por evidência definitiva** (Safe Browsing com ameaça → mínimo 80). Sem ele este link seria "baixo",
  apesar de o Google o classificar como phishing (veja o aviso do Chrome em [urls-de-teste-hops.md](urls-de-teste-hops.md)).
- **Fricção:** acesso bloqueado, sem botão de prosseguir; só "Voltar" e "Reportar este link".
- **Prévia do site** (urlscan): "The website has been stopped", ou seja, o site já tinha sido suspenso (por isso o urlscan deu 0).

## 2. Risco alto: `sdncontabil.com.br/.../index.html?e=a@b.com` (score 50)

![Detalhe do link, risco alto](img/tela-detalhe-alto-sdncontabil.png)

![Preview, fricção visual](img/tela-preview-alto-sdncontabil.png)

- **Composição:** urlscan 20/20, VirusTotal 5/25, WHOIS/SSL 3/10, Safe Browsing 0/20. **Soma aditiva = 28**.
- **O que demonstra:** o piso de **50 pela urlscan** (veredito "malicious"), e a diferença entre as fontes: o Safe Browsing
  (0) ainda não conhecia este link, mas o sandbox do urlscan identificou o comportamento.
- **Fricção:** botão "Prosseguir mesmo assim" com atraso de 5 s; "Voltar (recomendado)" em destaque.
- **URL exibida com o domínio destacado e sem link clicável**, mesmo mostrando um caminho longo de kit de phishing (`wp-includes/.../tinymce`).
- **Observação:** a "Prévia do site" saiu em branco (screenshot sem conteúdo). Registrar como limitação.

## 3. Risco baixo: `www.fatecid.com.br/site/` (score 3)

![Detalhe do link, risco baixo](img/tela-detalhe-baixo-fatecid.png)

![Preview, divulgação informada](img/tela-preview-baixo-fatecid.png)

- **Composição:** só WHOIS/SSL 3/10; as outras cinco fontes em zero.
- **O que demonstra:** o caminho sem atrito (divulgação informada): "Prosseguir para o site" direto, com as fontes consultadas
  listadas. A URL é clicável **somente** neste tier.
- **Denúncia em qualquer tier:** o rodapé mostra "Achou este link suspeito mesmo assim? Conte para nós", o texto de abertura
  específico do risco baixo (possível falso negativo).

## 4. Pontos de qualidade observados nos prints
Os prints acima foram feitos **antes** das correções 1 e 2. Recapture-os para o TG.

1. ✅ **Cor do "pior hop" não acompanhava o tier (corrigido).** O quadro do hop era sempre vermelho, mesmo com 3/100 num link de
   risco baixo. Agora a cor segue o risco do próprio hop (verde < 50, amarelo 50–79, vermelho ≥ 80, os mesmos limiares do backend),
   nas telas de detalhe e de preview. Os números "pontos/teto" das fontes também passaram a ser coloridos pela proporção do teto
   (antes, qualquer valor > 0 ficava vermelho).
2. ✅ **Texto do alerta WHOIS/SSL era enganoso (corrigido).** Dizia sempre "Domínio recentemente registrado ou certificado SSL
   inválido". Agora descreve o que o hop realmente apresentou: "Domínio registrado há N dias", "Certificado SSL inválido ou não
   confiável", "O endereço não usa HTTPS" ou "Registrante em país de alto risco (XX)". Nos três links dos prints a mensagem
   passa a ser "Certificado SSL inválido ou não confiável", porque era só isso que gerava os 3 pontos.
3. ⬜ **Aviso de `tlsInvalido` não aparece na interface.** O hop registra o problema de certificado, mas a tela ainda não o mostra.
4. ⬜ **Prévia em branco ou de página já suspensa** (alto e crítico), sem aviso de "prévia indisponível".

### Achados novos ao conferir os dados dos três links
5. **A idade do domínio veio vazia (`null`) nos três**, inclusive em `.br` e `.ink`. O sinal de "domínio recente", o mais forte
   do WHOIS segundo a literatura, **não está funcionando** para esses TLDs (provável limitação da consulta/parse WHOIS por
   registro). Precisa ser investigado: afeta o peso real da fonte WHOIS/SSL no experimento.
6. **Possível falso positivo de certificado.** `www.fatecid.com.br` (site legítimo, usado como controle) recebeu `sslValid = false`.
   A verificação do Lupa usa o Node, que **não completa certificados intermediários ausentes** (os navegadores completam). Sites
   legítimos com cadeia incompleta tomam +3 pontos indevidos. Registrar como ameaça à validade e/ou tratar (separar "cadeia
   incompleta" de "expirado/autoassinado").

## 5. Como cada print entra no TG
| Print | Figura sugerida | Seção |
|---|---|---|
| Preview crítico | Substitui a Figura 5 (bloqueio automático) | 3.1 Desenvolvimento |
| Preview alto | Substitui a Figura 4 (fricção visual) | 3.1 |
| Preview baixo | Substitui a Figura 6 (divulgação informada) | 3.1 |
| Detalhe crítico + soma aditiva 27 → 80 | Justificativa do piso | 3.2 Avaliação (com [scoring-evidencia-definitiva.md](scoring-evidencia-definitiva.md)) |
| Detalhe alto | Exemplo de fontes divergentes (Safe Browsing 0 × urlscan 20) | 3.2 |
| Aviso do Chrome × preview crítico | Comparação com o modelo que inspira a fricção | 2.4 / 3.2 |

## Atualização de 21/10/2026: todos os prints recapturados
Capturados automaticamente (Edge headless controlado pelo protocolo de depuração, sem instalar nada) na versão avaliada, em `docs/img/tela-*-2026-10-21.png`:
login, dashboard, detalhe (crítico, alto, baixo), cadeia com 7 hops (`whatsapp.sebododisco.com.br`, falso negativo real) e com 5 hops (`in.gov.br`), as 3 telas de preview,
o preview de 7 hops, o painel de denúncia aberto e a tela de revisão. Já estão no TG (Figuras 4 a 12).
- **Usuário de demonstração:** `demo@lupa.test`, papel admin, criado no banco local para os prints (a senha não foi versionada; está em `/tmp/demo_pw` na máquina, ou crie outro).
- **Dados criados para os prints:** 4 links novos do usuário de demonstração; o link crítico `AGSN7BgP` (análise real de 14/10) foi associado a ele; 2 denúncias de teste com a descrição "Denúncia de teste criada para os prints do TG." (não confirmar nem exportar para o dataset).
- **Mantidos de 07/10:** os prints do caso do piso (48 → 80, Figuras 13 e 14), por registrarem o antes e depois; o TG explica que neles a barra do urlscan aparece como "20/15".
