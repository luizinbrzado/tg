# Denúncias de links: desenho, responsabilidade e limites

Registro para o TG (capítulos de implementação e de ameaças à validade). Implementado em 07/10/2026; fecha a lacuna F
(tabela `denuncias` sem uso).

## 1. Problema

O botão "Reportar" existia só na tela de risco crítico e fazia apenas `INSERT INTO analises (link_id, tipo)`:

- não era possível denunciar um link classificado como baixo, justamente o caso mais valioso (possível **falso negativo**);
- a denúncia não dizia por que o link era suspeito;
- não havia proteção contra abuso: o mesmo cliente podia denunciar o mesmo link indefinidamente;
- ninguém via as denúncias, e falhas de rede eram engolidas (`.catch(() => {})`) com a mensagem "registrada";
- o clique era único e sem confirmação.

## 2. O que foi implementado

| # | Decisão | Onde |
|---|---|---|
| 1 | Denúncia estruturada na tabela `denuncias` (motivo, vetor, descrição), em qualquer tier | `POST /links/:slug/report`, `services/denuncias.ts` |
| 2 | Identificador anônimo de sessão = HMAC-SHA256(segredo, IP \| user-agent \| dia) | `sessionHash` |
| 3 | Uma denúncia por link por sessão (índice único) + limite de 10/hora por IP (Redis) + validação e sanitização do texto | migration `denuncias-revisao`, `middleware/rateLimit.ts` |
| 4 | Destino das denúncias: tela de revisão para admin, limiar de 3 sessões distintas, exportação das confirmadas para o dataset | `/admin/denuncias`, `scripts/export-denuncias.ts` |
| 5 | A denúncia **não altera o score** (ver seção 4) | testes em `tests/denuncias.test.ts` |
| 6 | Registro do motivo de produto e dos limites (este documento) | `docs/`, `DECISIONS.md` |

Interface (painel no próprio preview): motivo em lista de opções (obrigatório), "onde recebeu" (opcional), detalhes
(opcional, até 500 caracteres), texto explicando o que acontece com a denúncia, erro visível quando falha, foco no painel,
`Esc` fecha, confirmação na própria tela. O texto de abertura muda por tier: no risco baixo, "Achou este link suspeito mesmo
assim? Conte para nós".

## 3. Por que cada decisão

**Denunciar em qualquer tier.** O score é uma estimativa. Um falso negativo (link malicioso classificado como baixo, como
o caso de 48/100 em `docs/scoring-evidencia-definitiva.md`) é o erro mais caro, e o usuário é quem melhor percebe o
contexto ("recebi isso por WhatsApp pedindo Pix"). Permitir denúncia só no tier crítico descartava justamente esse sinal.

**Motivo e vetor como listas fechadas.** Dão estrutura utilizável: `motivo` corresponde ao `tipo_golpe` e `vetor` ao
`vetor_distribuicao` do Quadro 5 do PTG, campos que o pipeline automático de coleta não consegue preencher (lacuna D).
Listas fechadas também reduzem texto livre, que é o ponto de entrada de abuso.

**Sessão por HMAC, não IP em texto.** A deduplicação precisa de algum identificador, mas guardar IP é dado pessoal (LGPD).
O HMAC com segredo do servidor não é reversível sem a chave, e inclui o **dia**, então não permite rastrear alguém por longos
períodos. Princípio aplicado: minimização de dados.

**Índice único (link, sessão) além do limite por IP.** O limite por IP protege o servidor contra rajadas; o índice único
protege a integridade dos dados e vale mesmo se o Redis estiver fora (o limitador falha aberto de propósito, para não
bloquear denúncias legítimas por falha de infraestrutura).

**Limiar de revisão = 3 sessões distintas.** Evita que uma única denúncia (possivelmente maliciosa ou equivocada) ocupe
a atenção do revisor, mas não impede revisão manual de links com menos denúncias: todos aparecem na lista, os acima do
limiar vêm marcados como "em revisão". O valor 3 é arbitrário e configurável (`DENUNCIA_LIMIAR_REVISAO`).

**Só denúncia confirmada vira ground truth.** O dataset (Lupa-BR) exige rótulo confiável. Denúncia bruta é sinal ruidoso;
só entra no CSV exportado (`source = denuncia_usuario`) o que um revisor marcou como "confirmada".

## 4. O que a denúncia NÃO faz (e por quê)

1. **Não altera o score nem o tier do link.** Se alterasse, qualquer pessoa poderia derrubar a reputação de um site
   legítimo com denúncias em massa (ataque de reputação / difamação automatizada). A denúncia só coloca o link numa fila de
   revisão humana. Verificado em teste automatizado (o `score_final` permanece igual após denunciar e após confirmar).
2. **Não bloqueia o link nem avisa o dono.** Não há efeito automático sobre quem encurtou o link.
3. **Não identifica o denunciante.** Não há conta, e-mail ou IP em texto guardados na denúncia.
4. **Não é prova.** É um sinal para o revisor; a decisão é humana e registrada (`revisado_por`, `revisado_em`).

## 5. Ameaças consideradas

| Ameaça | Mitigação | Risco residual |
|---|---|---|
| Spam do mesmo link | Índice único (link, sessão) + 10/hora por IP | Atacante com muitos IPs |
| Ataque de reputação (denunciar site legítimo) | Não altera score; revisão humana; limiar de 3 sessões | Revisor sobrecarregado por volume |
| Injeção de texto (XSS) via descrição | Remoção de caracteres de controle, limite de 500, renderização como texto pelo React (sem HTML) | Texto livre ainda pode conter conteúdo ofensivo ou dado pessoal |
| URL maliciosa aberta por acidente pelo revisor | URL exibida sem link clicável (`UrlDisplay`) | Revisor copiar e colar o endereço |
| Vazamento de identidade do denunciante | HMAC com segredo + dia; sem IP em texto | IP trafega até o servidor (inevitável), mas não é persistido na denúncia |
| Acesso indevido à fila de revisão | `requireAuth` + `requireAdmin` (papel lido do banco a cada chamada) | Promoção a admin é manual |

## 6. Limitações conhecidas (para a seção de ameaças à validade)

- **IP + user-agent não identifica uma pessoa.** Usuários atrás do mesmo NAT/CGNAT (comum em operadoras brasileiras) com o
  mesmo navegador contam como uma sessão e podem ter denúncias deduplicadas indevidamente. Inversamente, a mesma pessoa em
  dias diferentes conta como sessões diferentes, então 3 denúncias de uma só pessoa em 3 dias atingem o limiar.
- **O limiar 3 e o limite de 10/hora não foram calibrados com dados reais.**
- **Um único papel de revisor**, sem dupla revisão nem medida de concordância entre revisores.
- **Descrição livre não é filtrada** quanto a dados pessoais digitados pelo usuário.
- **Sem retorno ao denunciante:** ele não é avisado do desfecho (não há identificação para isso).
- **Sem teste automatizado de interface:** a lógica de backend é coberta por testes de integração; o painel foi verificado
  por compilação e uso manual.
- A promoção a administrador é feita por SQL (`UPDATE usuarios SET papel = 'admin' WHERE email = '...'`).

## 7. Como operar

```bash
# Tornar um usuário revisor
psql ... -c "UPDATE usuarios SET papel='admin' WHERE email='voce@exemplo.com';"   # depois, sair e entrar de novo

# Revisar:  /admin/denuncias  (link "Denúncias" aparece no painel para admins)

# Exportar as confirmadas para o dataset
cd backend && npx tsx scripts/export-denuncias.ts --output ../dataset/denuncias_confirmadas.csv
```

Variáveis de ambiente (todas opcionais): `DENUNCIA_SESSION_SECRET` (padrão: `JWT_SECRET`), `DENUNCIA_LIMIAR_REVISAO` (3),
`DENUNCIA_MAX_POR_HORA` (10). Em produção, defina um `DENUNCIA_SESSION_SECRET` próprio e forte.

## 8. Pontos a validar com o orientador

1. A denúncia como mecanismo de **coleta de rótulos** para o dataset é metodologicamente aceitável, dado que só entram
   as confirmadas por revisão humana? Como descrever o viés (quem denuncia tende a ver golpes de determinados tipos)?
2. Precisa de **dupla revisão** com medida de concordância (kappa), como na anotação do dataset?
3. Há necessidade de parecer ou menção a **LGPD** no texto do TG (dados tratados: HMAC de sessão e texto livre)?
