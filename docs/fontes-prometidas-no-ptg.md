# Fontes de coleta prometidas no PTG: CERT.br, SaferNet, PhishTank e URLhaus

Verificação de 08/10/2026. O PTG (seção 3.4) promete coletar URLs maliciosas de: **boletins do CERT.br** dos últimos 18 meses,
**feeds ativos do PhishTank e do URLhaus filtrados por TLD `.br`**, **relatórios da SaferNet Brasil** e **casos relatados pela mídia
especializada**. Esta nota registra, com números medidos, o que cada fonte realmente oferece, o que foi feito e a justificativa
para o TG. Os testes de acesso foram feitos em 08/10/2026; reconfira antes de citar datas ou números.

## 1. Resumo
| Fonte | Promessa | Resultado da verificação | Situação |
|---|---|---|---|
| **URLhaus** | feed filtrado por `.br` | 72.475 entradas no export completo; **42 com host `.br` (0,06%)**, todas *malware*, **nenhuma phishing** | ❌ não serve para o dataset; ✅ **consertado no runtime** (ver 2.1) |
| **PhishTank** | feed filtrado por `.br` | Download em massa **bloqueado** (HTTP 429, exige chave; cadastro novo fechado). Consulta **por URL** (`checkurl`) funciona sem chave | 🟡 só dá para **conferir** URLs, não listar |
| **CERT.br** | boletins dos últimos 18 meses | Só **estatísticas agregadas** e relatórios em PDF; **não identifiquei lista pública de URLs**. Indicadores operacionais são compartilhados por MISP (acesso restrito) | ❌ sem fonte de URLs acessível |
| **SaferNet** | relatórios | Só **indicadores agregados** (PDF anual). Em 2025: 87.689 denúncias e 701.224 URLs distintas, mas majoritariamente abuso sexual infantil e crimes de ódio, **não phishing**; sem download de URLs | ❌ sem fonte de URLs acessível |
| **Mídia especializada** | casos relatados | Não coletado (manual, sem volume) | ❌ |

## 2. Detalhes e evidências

### 2.1 URLhaus
- **Foco da fonte:** o URLhaus é um banco de **distribuição de malware**, não de phishing.
- **Volume `.br` (medido):** no export completo `downloads/csv/` (72.475 entradas): **42** URLs com host `.br`, ou **0,06%**; as 42
  são `malware_download`, **0 com tag de phishing**; 21 online e 21 offline; só 24 delas de 2026. No feed `csv_recent`
  (últimos 30 dias, 32.560 entradas): **2** `.br`. Isso não sustenta um conjunto de URLs de phishing brasileiro.
- **Decisão anterior:** `URLHAUS_ENABLED = False` na coleta do dataset (qualidade para o TG ≈ 0%). Agora há o número que a embasa.
- **Defeito encontrado no uso em tempo de execução (corrigido).** O Lupa consultava `POST urlhaus-api.abuse.ch/v1/url/`. Essa API
  passou a exigir chave e responde `{"error": "Unauthorized"}`. O código lia apenas o campo `query_status`, tratava a resposta
  como "sem registro" e gravava `status: ok` com `urlhausStatus: null`. **O URLhaus deixou de contribuir com pontos sem qualquer
  aviso**, e a fonte "PhishTank/URLhaus" (peso 10 no Quadro 3, teto real 15) funcionava só pela metade.
- **Correção:** novo `urlhausFeed.ts` lê o feed público `csv_recent` (sem chave), mantém um índice em memória renovado a cada hora e
  devolve `urlhausDisponivel`. Se o feed não puder ser lido, o resultado marca **indisponível** em vez de "limpo" e o cache dura só
  1 h. Validado com uma URL real online no feed (→ `is_online`) e uma não listada (→ `null`); 6 testes automatizados.
- **Limite da correção:** o feed cobre os **últimos 30 dias**; URLs mais antigas não aparecem. Para o escopo do Lupa (ameaças ativas) é aceitável.

### 2.2 PhishTank
- **Feed em massa:** `data.phishtank.com/data/online-valid.csv` responde `301` e depois `429` (limite de taxa/exigência de chave).
  O cadastro de novos usuários está fechado há tempo (registrado em `DECISIONS.md` desde 2026-06-29), então não há como obter a chave.
- **Consulta por URL (`checkurl`):** funciona anonimamente e é o que o Lupa usa em tempo de execução, com limite de 1 requisição por
  20 s. Só devolve se **uma URL conhecida** está na base (`in_database`, `verified`); não lista nada.
- **Uso possível, ainda não feito:** conferir cada URL maliciosa do dataset no `checkurl` e registrar `confirmada_phishtank`
  (validação cruzada). Custo: 1 URL a cada 20 s → ~100 minutos para 300 URLs. Serviria como **evidência independente de rótulo**, não como fonte de coleta.

### 2.3 CERT.br
- O portal de estatísticas (`cert.br/stats`) traz **dados agregados** de incidentes notificados; as demais publicações são relatórios e
  palestras. (A consulta automática a `www.cert.br/stats/` retornou 404; **confirme a página manualmente**.) Em apresentações do
  próprio CERT.br, os indicadores de ameaça (honeypots e feeds de terceiros) aparecem como **compartilhados por plataforma MISP**,
  o que sugere circulação entre equipes de resposta, e não publicação aberta. Essa leitura vem de resultados de busca; **confirme na fonte**.
- **Não confirmei** que existam "boletins" com listas de URLs. A promessa do PTG parece ter pressuposto um insumo que não é público.
- **Caminho possível:** solicitar formalmente os dados ao CERT.br (com carta do orientador). Sem resposta até o prazo, relatar como limitação.

### 2.4 SaferNet Brasil
- Publica **indicadores agregados** (PDF anual e notícias). A Central Nacional de Denúncias recebe URLs de **crimes cibernéticos em geral**,
  predominantemente abuso e exploração sexual infantil e crimes de ódio; **não encontrei nenhuma lista pública de URLs de phishing**.
- Dados de denúncias tampouco poderiam ser publicados num dataset aberto sem tratamento jurídico e ético específico.
- **Caminho possível:** igual ao CERT.br (pedido formal). Não afirmar que existe exigência de convênio: **não verifiquei**.

## 3. O que foi usado no lugar (e por quê)
| Fonte usada | Papel | Por que substitui |
|---|---|---|
| **URLScan.io** (busca por `page.country:BR` e tags) | URLs recentes e vivas | consulta pública com resultados já verificados por varredura |
| **Phishing.Database** (feed estático, ~789 mil URLs) | volume | agrega várias origens; sem chave; filtrável por sinais BR |
| **PhishStats** (`countrycode = BR`) | seleção **independente do léxico** | critério de seleção por país de hospedagem, não por palavras |
| **OpenPhish** (feed comunitário) | complemento | sem chave |
| **Tranco** e lista curada | benignas | ranking público de popularidade |

Nota de rigor: **não está documentado de quais fontes o Phishing.Database obtém suas URLs** (o README não as lista nem atribui origem por URL),
logo não se pode afirmar que ele contenha URLs do PhishTank ou do URLhaus.

## 4. Texto sugerido para o TG (seção 3.4 e ameaças à validade)
> A proposta original previa a coleta de URLs maliciosas a partir de boletins do CERT.br, de feeds do PhishTank e do URLhaus
> filtrados por TLD `.br`, e de relatórios da SaferNet. Na etapa de coleta, verificou-se que (i) o CERT.br e a SaferNet divulgam
> publicamente apenas indicadores agregados, sem listas de URLs; (ii) o download em massa do PhishTank exige chave de aplicação
> e o cadastro de novos usuários encontra-se fechado, restando a consulta URL a URL; e (iii) o URLhaus concentra distribuição de
> malware e, no export completo de 72.475 entradas consultado em 08/10/2026, apenas 42 (0,06%) tinham host `.br`, todas de malware e
> nenhuma de phishing. Por esse motivo, a coleta recorreu a fontes abertas com cobertura de phishing e filtros geográficos
> (URLScan.io, PhishStats, Phishing.Database e OpenPhish). O PhishTank e o URLhaus permaneceram como fontes de **consulta em tempo de
> execução** do Lupa (fator "bases comunitárias" do Quadro 3), e não como fontes de formação do dataset.

## 5. O que NÃO afirmar
- Que o dataset foi coletado do CERT.br, da SaferNet, do PhishTank ou do URLhaus.
- Que o URLhaus "contribuiu" nas análises anteriores a 08/10/2026 (estava inoperante).
- Que o CERT.br ou a SaferNet "negaram" dados: **não houve pedido formal**.
- Que o Phishing.Database inclui o PhishTank.

## 6. Decisões em aberto
1. ~~Pedido formal ao CERT.br e à SaferNet~~: **decidido em 13/10/2026 que não será feito.** No TG, dizer que os dados **não foram solicitados** (não que foram negados).
2. ~~Validação cruzada no `checkurl`~~: **sem script extra**: o Lupa já consulta o `checkurl` na avaliação (`score_phishtank_urlhaus`). Reportar a cobertura medida (ver `o-que-falta.md`, seção 3).
3. Ajustar o texto do PTG (3.4 e Objetivo 3) para refletir as fontes reais.
