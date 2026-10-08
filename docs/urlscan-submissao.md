# urlscan.io: submissão de URLs sem scan recente

Registro para o TG (capítulo de implementação e ameaças à validade). Implementado em 07/10/2026.

## Problema
O PTG (seção 3.1) descreve o urlscan como "captura de screenshot em sandbox isolado" e como fonte de veredito
comportamental. O código, porém, só **pesquisava** scans que terceiros já tinham feito (`/api/v1/search`) e **nunca
submetia** a URL. Consequência: para um link novo (justamente o caso do phishing recém-criado, com vida curta) o resultado
era `not_found`, com score 0, **sem veredito e sem screenshot**. Isso reduzia a sensibilidade do sistema onde ela mais importa
e deixava a "preview obrigatória com screenshot" sem imagem na maioria dos casos.

## O que mudou ([urlscan.ts](../backend/src/services/urlscan.ts))
Ordem de decisão:
1. **Cache** (48 h), como antes.
2. **Busca** do scan mais recente do domínio. Se existe e tem **≤ 7 dias**, reaproveita (rápido e não gasta cota).
3. Se não existe, ou é mais antigo, **submete a URL** (`POST /api/v1/scan/`, visibilidade `unlisted`), espera ~10 s e consulta
   o resultado a cada 4 s, até **60 s**. O veredito vem do scan **da URL exata**, e o screenshot é
   `https://urlscan.io/screenshots/<uuid>.png`.
4. Se a submissão falhar (limite de cota, URL recusada, prazo): usa o scan antigo, se houver; senão `unavailable`
   (a análise segue com as outras fontes e **nunca trava**).

O resultado traz `origem: 'busca' | 'submissao'`, para sabermos de onde veio cada veredito (útil na análise dos dados).

Configuração (variáveis de ambiente, todas opcionais): `URLSCAN_SUBMIT` (`true`; `false` volta ao comportamento antigo),
`URLSCAN_VISIBILITY` (`unlisted`), `URLSCAN_MAX_AGE_DAYS` (7), `URLSCAN_SCAN_TIMEOUT_MS` (60000),
`URLSCAN_FIRST_WAIT_MS` (10000), `URLSCAN_POLL_MS` (4000).

## Validação
- 10 testes automatizados (submissão, scan antigo, scan recente, cota esgotada, recusa, prazo estourado), sem rede.
- Teste real contra o urlscan com a chave do projeto (URL inofensiva, `gov.br`, forçando submissão): veredito e
  screenshot recebidos em **28,5 s**.

## A chave do urlscan e as cotas (verificado em 08/10/2026)
**A chave estava correta e sempre funcionou; o que limitava o Lupa era o desenho, não a chave.**
- A **busca** (`/api/v1/search`) responde HTTP 200 **com e sem chave** (é pública), e a leitura de resultados também. O código
  antigo só fazia isso, então a chave na prática **não acrescentava nada** além de limites maiores. Ela passa a ser indispensável
  agora, porque **submeter scans** (`POST /api/v1/scan/`) exige chave.
- O **403** visto ao consultar `verdicts.overall.malicious` **não era problema de chave**: o plano gratuito não permite buscar esse
  campo ("Your current plan does not allow you to search field 'verdicts.overall.malicious'"). Por isso a coleta usa a tag `phishing`.
- Outra chave, outro serviço: a que **não** existia era a do **URLhaus** (abuse.ch), não a do urlscan.

**Cotas da chave (consultadas em `/user/quotas`):**
| Recurso | Por hora | Por dia |
|---|---|---|
| Submissões **unlisted** (as que o Lupa usa) | 100 | 1.000 |
| Submissões públicas | 500 | 5.000 |
| Submissões privadas | 50 | 50 |
| Buscas | 1.000 | 1.000 |
| Leituras de resultado | 5.000 | 10.000 |

Consequência prática: no máximo **~100 URLs novas por hora** podem ser submetidas como `unlisted`. Uma coleta em lote do experimento
(~1.000 URLs) precisa de pelo menos 10 horas de espaçamento ou deve usar `URLSCAN_SUBMIT=false`.

## Efeitos e riscos (para o TG)
- **Latência:** uma URL sem scan recente leva ~15 a 60 s a mais. Isso piora o **P95 de 8 s** do PTG (já inviável com o
  limite do VirusTotal grátis). A mudança troca tempo por sensibilidade e deve ser discutida com o orientador.
- **Cota:** o plano gratuito limita as submissões por dia. Em coletas em lote (experimento A/B) a cota acaba e as URLs
  seguintes ficam `unavailable`. Para o experimento, considere `URLSCAN_SUBMIT=false` (comparação só com scans existentes)
  ou distribuir a coleta em dias, e **registrar a `origem`** de cada veredito.
- **Privacidade:** submeter a URL a um serviço de terceiros a expõe a ele. Links com dados pessoais na query (tokens, CPF)
  seriam enviados. Mitigações atuais: visibilidade `unlisted` e possibilidade de desligar. Tratar na seção de ética/LGPD.
- **Viés no experimento:** URLs de feeds públicos de phishing costumam já ter scans de terceiros. O ganho da submissão
  aparece mais em links novos. Registrar isso ao interpretar os resultados.
