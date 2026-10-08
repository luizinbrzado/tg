# URLs com muitos hops para teste e demonstração

Levantamento de 07/10/2026. Cada contagem de hops foi obtida com o `followRedirects` do próprio Lupa
([redirects.ts](../backend/src/services/redirects.ts)), não com ferramentas externas. Servem para os prints do TG
("cadeia com 2 ou mais hops", item do [roteiro](roteiro-tg.md)) e para testar a agregação pelo **máximo** entre hops.

> Aviso: as URLs de phishing abaixo estavam no ar na data do levantamento e vêm de feeds públicos. Cole-as **só no Lupa**
> (que não executa JavaScript); não as abra no navegador. Páginas de phishing são derrubadas rapidamente: reconfira antes
> de usar em prints.

## 1. Cadeias que terminam em phishing

| Hops | URL | Origem |
|---|---|---|
| 4 | `https://httpbin.org/redirect-to?url=https%3A%2F%2Fhttpbin.org%2Fredirect-to%3Furl%3Dhttps%253A%252F%252Fhttpbin.org%252Fredirect-to%253Furl%253Dhttps%25253A%25252F%25252Fwebmail-seguro.com.br%25252F%2526status_code%253D302%26status_code%3D302&status_code=302` | sintética: 3 redirecionamentos de teste + phishing de webmail |
| 6 | `https://httpbin.org/redirect-to?url=https%3A%2F%2Fhttpbin.org%2Fredirect-to%3Furl%3Dhttps%253A%252F%252Fhttpbin.org%252Fredirect-to%253Furl%253Dhttps%25253A%25252F%25252Fhttpbin.org%25252Fredirect-to%25253Furl%25253Dhttps%2525253A%2525252F%2525252Fhttpbin.org%2525252Fredirect-to%2525253Furl%2525253Dhttps%252525253A%252525252F%252525252Fwebmail-seguro.com.br%252525252F%25252526status_code%2525253D302%252526status_code%25253D302%2526status_code%253D302%26status_code%3D302&status_code=302` | sintética: 5 redirecionamentos + o mesmo destino |
| 7 | `http://whatsapp.sebododisco.com.br/` | **real**, de feed de phishing: 3 domínios e termina em `wa.me` / `api.whatsapp.com` |

Nas duas primeiras, `httpbin.org` é só infraestrutura de teste e o **último hop** é um phishing real
(`webmail-seguro.com.br`). Resultado esperado: score alto no último hop e esse hop destacado como "pior hop".
A sintética se gera com `redirect-to` aninhado, codificando a URL a cada nível.

## 2. Cadeias longas benignas (controle)

| Hops | URL | Observação |
|---|---|---|
| 4 | `https://httpbin.org/redirect/3` | serviço de teste de redirecionamento |
| 7 | `https://httpbin.org/redirect/6` | idem |
| 11 | `https://httpbin.org/redirect/10` | idem, próximo do limite de 15 |
| 6 | `https://sei.mg.gov.br` | portal do governo de MG |
| 5 | `https://in.gov.br` | muda de domínio (`in.gov.br` → `gov.br`) |

Úteis para mostrar que muitos hops **não significam** risco por si só, e para a taxa de falsos positivos.

## 3. O que as capturas do dataset mostram
Das 43 URLs vivas do dataset com cadeia ≥ 2 na captura, as mais longas são **de sites legítimos** (`.gov.br`, até 5 hops).
As maliciosas reais têm cadeias curtas, de 2 a 3 hops (por exemplo `whatsapp.sebododisco.com.br`, os clones de Magalu
`influenciadormagalu.com.br` e `pittur.pitimbu.pb.gov.br` com `?redir=`). Isso vale registrar no TG: a análise por hop
é um diferencial de arquitetura, mas nos dados coletados a maior parte dos ataques tem poucos saltos.

## 4. Bug encontrado durante o levantamento (corrigido)
A cadeia `whatsapp.sebododisco.com.br` era contada como **15 hops** (o limite). Do 7º ao 15º hop era artefato: a página
`api.whatsapp.com/send` faz um `<meta refresh>` para si mesma e o valor do atributo chega com `&amp;`. O Lupa não
decodificava a entidade, então a cada volta a query ganhava `amp;` (`...&amp;amp%3Bamp%3B...`), a URL parecia nova e a
detecção de loop não disparava até o limite de 15.

- **Correção:** `decodeHtmlEntities` aplicado ao URL do meta-refresh; a página que aponta para si mesma agora é detectada como loop.
- **Efeito:** a mesma cadeia passou de **15 para 7 hops** reais.
- **Testes:** 2 novos em `tests/redirects.test.ts` (decodifica `&amp;`; meta-refresh para a própria página encerra).
- **Por que importa para o TG:** o bug inflava o número de hops, o tempo de análise (cada hop consulta 6 fontes) e a "cobertura
  por hop"; qualquer medida feita antes dessa correção em páginas com meta-refresh estaria distorcida.

## 5. Limitações observadas (em aberto)
- **Certificado inválido (corrigido em 07/10).** Antes, `followRedirects` validava o certificado TLS e destinos de phishing com
  cadeia incompleta (`anahirschle.com.br`, `login.pjacesso.ink`, `ofbrasil.com.br`) lançavam
  `unable to verify the first certificate`, deixando o link com erro. Agora a requisição é repetida **sem validar o
  certificado** (só para seguir a cadeia: lê texto, não executa nada), o hop é marcado `tlsInvalido` com o código do erro
  (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`, `CERT_HAS_EXPIRED`, `DEPTH_ZERO_SELF_SIGNED_CERT`...) e a informação fica em
  `hop.analise.tls`. O impacto no score continua vindo só do WHOIS/SSL, para não contar duas vezes. Validado com os três
  destinos reais e de ponta a ponta (link `ofbrasil.com.br` analisado em 10 s: score 50, risco alto, `tls.invalido = true`).
- **Os três destinos respondem `403 Forbidden` ao Lupa (causa indeterminada).** Testei o mesmo GET com o User-Agent do Lupa,
  com o de um navegador e com o do `curl` padrão: o resultado é **403 nos três casos**, então **não é bloqueio por
  User-Agent**. As respostas (cabeçalhos e página de erro) são idênticas nos três domínios, o que aponta para o **provedor de
  hospedagem** (conteúdo derrubado após denúncia, firewall bloqueando o nosso IP ou restrição de região). Não foi possível
  distinguir entre essas causas. Para o TG isso vira **resultado**, não defeito: mostra a vida curta dos golpes e o limite de
  qualquer scanner. Decisão: **não tentar contornar** (sem proxies/rotação de IP; sem navegador headless que execute o
  JavaScript do phishing). O Lupa se identifica de forma honesta (`Lupa-Auditor/1.0`) e lê só texto.
- **O aviso do Chrome não explica o 403.** O bloqueio "Site perigoso" do Chrome acontece no navegador, que consulta o Safe
  Browsing localmente antes de pedir a página; o Lupa e o `curl` não passam por ele. O print confirma, porém, que o Google
  classifica `login.pjacesso.ink` como phishing, coerente com o Safe Browsing 20/20 que o Lupa atribui a esse tipo de link.
  Útil como comparação com a tela de risco crítico do Lupa (inspirada justamente nesse modelo de fricção, Saka et al., 2025).

![Aviso "Site perigoso" do Chrome para login.pjacesso.ink (Safe Browsing)](img/chrome-safe-browsing-login-pjacesso.png)

- **`http://github.com` deu timeout** na rede de teste; não faz parte da lista.
- **Dependência de terceiro:** as cadeias sintéticas dependem do `httpbin.org`.
- **Latência:** cada hop passa pelas 6 fontes e o VirusTotal grátis impõe ≥ 15 s por requisição. Uma cadeia de 11 hops pode
  levar vários minutos; para demonstrações comece pela de 4 hops.

## 6. Como reproduzir a contagem
Script descartável usando o serviço do projeto, a partir de `backend/`:

```ts
import { followRedirects } from './src/services/redirects';
const hops = await followRedirects('http://whatsapp.sebododisco.com.br/');
console.log(hops.length, hops.map(h => h.url));
```
