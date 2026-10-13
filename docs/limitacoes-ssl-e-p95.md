# Duas limitações do Lupa: teste de SSL e P95 de 8 s (opções e texto para o TG)

> **Decisão de 13/10/2026:** SSL = opções **1 e 2** (implementadas antes da avaliação); P95 = medir, redefinir a meta e análise progressiva como trabalho futuro.

Registro de 13/10/2026. Para cada limitação: o que acontece (com medidas), o que dá para fazer, o custo, e um **texto de limitação** que
não dependa de "falta de tempo". O prazo de entrega da documentação ao orientador é **26/10/2026**.

---

## 1. Teste de SSL: o Node não completa certificados intermediários

### O que acontece
- O Lupa abre uma conexão TLS (`tls.connect`) e olha `socket.authorized`. O Node usa só as autoridades raiz que ele traz; **não baixa o certificado
  intermediário que falta** (o campo AIA, "Authority Information Access"). Os **navegadores baixam**, então um site com cadeia incompleta
  funciona no Chrome e reprova no Lupa (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`).
- Nos testes, sites legítimos foram reprovados (`fatecid.com.br`; o `google.com` também, sem que eu tenha investigado a causa: pode ter sido o
  tempo limite de 5 s, que o código trata como "inválido").
- **O teste mistura causas diferentes:** cadeia incompleta, certificado expirado, autoassinado, nome que não confere, tempo esgotado e erro de conexão
  viram o mesmo resultado, "inválido".

### Quanto isso pesa (medido e limitado)
- **Teto de efeito: +3 pontos** no score (de 100). Sozinho, ele **não muda o tier** (precisaria de ≥ 47 pontos vindos de outras fontes); só afeta URLs
  a menos de 3 pontos de um limiar (50 ou 80).
- Taxa de "certificado não validou" na captura HTTP (que valida como o Node e também mistura causas, inclusive sites que nem conectaram):

| Grupo | HTTPS com medida | Não validou |
|---|---|---|
| Benignas BR (150 iniciais, páginas iniciais do Tranco) | 150 | 35 (23,3%) |
| Benignas BR (150 novas, verificadas ao vivo) | 150 | 4 (2,7%) |
| Maliciosas BR (independentes) | 593 | 267 (45,0%) |
| Maliciosas internacionais | 273 | 57 (20,9%) |

**Cuidado ao citar:** esses números **não isolam** o certificado inválido (incluem sites fora do ar). Servem para mostrar que o sinal existe e que
atinge também sites legítimos (23% nas 150 benignas iniciais), não como taxa de erro do teste.

### Opções
| # | O que fazer | Esforço | Efeito | Observação |
|---|---|---|---|---|
| 1 | **Manter e documentar**, com **análise de sensibilidade** no experimento: refazer a classificação **sem a fonte WHOIS/SSL** (teto de 10 pontos) e informar quantas URLs mudam de tier | Quase nenhum (entra no script de análise) | Mostra com dados que a limitação é pequena | Recomendado em qualquer caso |
| 2 | **Separar o motivo** (`socket.authorizationError`): **não penalizar cadeia incompleta** (defeito de configuração comum em sites legítimos), mas penalizar certificado expirado, autoassinado e nome divergente; tempo esgotado não pontua | ~1 h + testes | Reduz falsos positivos de SSL | **Contra:** vários phishing reais que vimos (`ofbrasil.com.br`, `login.pjacesso.ink`) também têm cadeia incompleta; perde-se um sinal fraco nesses casos |
| 3 | **Baixar o intermediário (AIA)** como os navegadores | ½ dia ou mais | Elimina a causa | Complexidade e risco (rede, tempo); não vale para o prazo |

**Recomendação:** 1 sempre; 2 só se sobrar tempo depois da coleta (muda a pontuação, então teria de ser decidida **antes** de rodar a avaliação; depois
da avaliação, não mexer).

### Implementado em 13/10/2026 (opção 2)
`whois.ts` agora separa o **motivo** da falha do certificado (`sslMotivo`):
| Motivo | Pontua? | Observação |
|---|---|---|
| `ok` | não | |
| `cadeia_incompleta` | **não** | o Node não baixa o intermediário que os navegadores baixam |
| `expirado`, `autoassinado`, `nome_divergente`, `nao_confiavel` | **+3** | |
| `tempo_esgotado`, `erro_conexao` | **não** (resultado "desconhecido") | antes contavam como inválido |
A **opção 1** (análise de sensibilidade) tem os dados garantidos: cada URL sai com `score_aditivo_sem_whois`, calculado a partir das mesmas respostas das fontes.
**Teste real:** o `fatecid.com.br` (site legítimo, antes reprovado) é `nome_divergente`: o certificado não cobre `www.fatecid.com.br`. É um problema verdadeiro, e continua pontuado. Minha suposição inicial (cadeia incompleta) estava errada; só a separação por motivo revelou isso.
Testes: 13 em `whois.test.ts` (inclui um por motivo).

### Texto sugerido (limitação, sem "falta de tempo")
> A verificação do certificado SSL segue a política padrão do ambiente Node.js, que valida a cadeia apenas com as autoridades raiz embarcadas e não
> recupera certificados intermediários ausentes, ao contrário dos navegadores. Sites legítimos com cadeia incompleta podem, por isso, ser
> classificados como "certificado inválido". O efeito é limitado pelo desenho do algoritmo: o fator WHOIS/SSL contribui com no máximo 10 pontos
> (3 pontos pelo certificado), insuficiente para alterar sozinho o nível de risco. Como análise de sensibilidade, a classificação foi recalculada sem
> esse fator, e o resultado é apresentado na seção X.

---

## 2. P95 ≤ 8 s (critério do PTG, seção 3.6)

### O que foi medido (08 a 13/10/2026, link novo pelo sistema)
| Link | Tempo total | Observação |
|---|---|---|
| `uol.com.br` (1 hop) | **8,6 s** | urlscan 7,4 s; VirusTotal 1,1 s; PhishTank 1,1 s; WHOIS 1,2 s; Safe Browsing 0,2 s |
| `ofbrasil.com.br` (1 hop) | ~10 s | |
| `gov.br` (2 hops) | ~25 s | cada hop passa pelas 6 fontes |
| `fatecid.com.br` (1 hop, URL nova) | **32 s** (outra execução: 65 s) | **VirusTotal 30,4 s**; urlscan 1,8 s (scan existente); PhishTank 0,5 s; Safe Browsing 0,2 s; WHOIS < 0,1 s |

Para URL **nova**, o tempo é essencialmente o do **VirusTotal gratuito** (~94% no exemplo): consulta, submissão, espera de ~5 s e intervalo de 15 s entre chamadas.

A partir de agora o worker grava **`tempo_analise_ms`** (tempo total, sem contar a fila) e **`latenciaMs` por fonte** em cada hop; a avaliação dos 1.200 URLs
vai produzir o P95 com dados, por grupo, por número de hops e por origem do urlscan (`busca` ou `submissao`).

### Por que tende a falhar
1. **VirusTotal gratuito**: 4 consultas por minuto e 500 por dia; o Lupa serializa as chamadas (≥ 15 s entre elas) e ainda espera ~5 s depois de submeter.
2. **PhishTank anônimo**: 1 consulta a cada 20 s (limite adotado para não ser bloqueado).
3. **urlscan** com submissão: 10 a 60 s por URL nova (o scan em sandbox leva esse tempo por natureza).
4. **Multiplicação por hop**: cada salto da cadeia repete as fontes.

### Dinheiro resolve? Só em parte
| Item | Pago ajuda? | Detalhe |
|---|---|---|
| VirusTotal | Sim, no limite de consultas | A API paga remove o teto de 4 por minuto; o preço é por cotação (não verifiquei) e não é realista para um TG |
| urlscan | Parcialmente | O plano pago amplia cotas, mas **o scan em si leva 10 a 30 s**: submeter e esperar o veredito é incompatível com 8 s |
| PhishTank | Não | Não há plano pago; o limite é do serviço |

**Conclusão técnica:** o conflito é de **desenho**. "Análise em sandbox completa" e "veredito em 8 s" não cabem juntos; pagar só remove um dos gargalos.

### Opções (ordem de custo)
| # | Opção | Esforço | Observação |
|---|---|---|---|
| 1 | **Medir e relatar com honestidade**, separando URLs "quentes" (com cache ou scan existente) de "frias", e discutir o resultado | Já instrumentado | **Recomendado para o prazo.** O P95 vira um **resultado do TG**, com a decomposição por fonte |
| 2 | **Redefinir a meta no texto**: P95 ≤ 8 s para o **primeiro veredito parcial** (fontes rápidas: Safe Browsing ~0,2 s, léxico local, índice do URLhaus em memória, WHOIS ~1 s) e veredito completo em até ~60 s | Texto; implementação opcional | Coerente com a ideia de fricção adaptativa |
| 3 | **Análise progressiva**: mostrar a tela já com o veredito parcial e atualizar quando as fontes lentas chegarem | Alto (worker, API e interface) | Trabalho futuro; não cabe até o dia 26 |
| 4 | **Paralelizar o VirusTotal** com as demais fontes (hoje ele roda primeiro, sozinho) | Pequeno | Ganha ~1 s nos casos rápidos; não resolve a fila nem o limite |

**Recomendação:** 1 (medir) + 2 (redefinir a meta com justificativa) + 3 como trabalho futuro. Pedir ao orientador que valide a redefinição.

### Texto sugerido
> O critério de tempo (P95 ≤ 8 s) foi medido sobre N URLs. Para URLs cujo resultado do urlscan já existia ou estava em cache, o P95 foi de X s; para URLs
> novas, em que o Lupa submete a página a uma sandbox, foi de Y s. A decomposição por fonte mostra que o tempo é dominado pelo urlscan (Z s, mediana) e pelos
> limites de taxa das APIs gratuitas (VirusTotal: 4 consultas por minuto; PhishTank: 1 a cada 20 s). Reduzir o tempo exigiria planos pagos e, ainda assim,
> a análise em sandbox tem duração intrínseca de dezenas de segundos; por isso propomos como trabalho futuro uma análise progressiva, em que o primeiro
> veredito parcial, baseado nas fontes rápidas, é exibido em segundos e refinado quando as fontes lentas respondem.
