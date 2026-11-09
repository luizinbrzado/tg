# Decisões do projeto Lupa

> Histórico de decisões técnicas e de processo. Útil para retomar contexto entre sessões e para a banca entender o racional.

## 2026-06-25 — Marco 0

- **Monorepo** (`backend/`, `frontend/`, `dataset/`, `docs/`) em vez de repos separados.
  Razão: dev solo, banca avalia um único repositório, mudanças que tocam backend+frontend ficam atômicas. Sem ganho real de isolar times que não existem.
- **Gerenciador de pacotes: npm** (já vem com Node, sem setup extra).
- **npm workspaces** para compartilhar `node_modules` e ter um único `npm install` na raiz cobrindo `backend` e `frontend`.
- **Worker do BullMQ vive dentro de `backend/src/worker/`**, não como workspace próprio — compartilha clientes de DB/Redis e modelos com a API, evita duplicar dependências (decisão a confirmar no Marco 2).
- **Git local iniciado** (`git init`) em 2026-06-25. Repositório remoto no GitHub ainda não criado — pendente de criação manual pelo usuário (sem `gh` CLI autenticado nesta máquina).
- **Docker Desktop não estava instalado** na máquina de desenvolvimento. WSL2 também ausente. Instalação foi feita via `wsl --install` + `winget install Docker.DockerDesktop` (ambos exigiram elevação/UAC) + reboot.
- **Docker validado em 2026-06-29**: `docker compose up -d` sobe `lupa-postgres` (postgres:16-alpine) e `lupa-redis` (redis:7-alpine), ambos `healthy`; `pg_isready` e `redis-cli ping` confirmaram conexão. Critério de "pronto" do Marco 0 atingido.
- **Chaves de API obtidas**: VirusTotal, Google Safe Browsing e urlscan.io já estão configuradas. PhishTank com cadastro de novos usuários temporariamente fechado (problema recorrente do lado deles, não bloqueia o projeto) — plano B documentado: usar o feed público sem autenticação (`data.phishtank.com/data/online-valid.csv`) quando chegar a hora de implementar essa fonte (Marco 4/5) ou a coleta do dataset (Marco 10).

## 2026-06-29 — Marco 1

- **Split de `.env`**: o `.env` da raiz ficou só com as credenciais que o `docker-compose.yml` consome (Postgres). `backend/.env` (gitignored) passou a guardar `DATABASE_URL`, `REDIS_URL`, `PORT` e as chaves de API externas — é o que a aplicação Node carrega via `dotenv`. Separa claramente infra de app.
- **Conflito de porta 5432**: a máquina já tinha um serviço nativo do Windows (`postgresql-x64-16`) ocupando a porta 5432, anterior a este projeto. Em vez de tocar nesse serviço, o Postgres do Lupa no Docker foi remapeado para a porta **5433** no host (`docker-compose.yml`: `"5433:5432"`); internamente o container continua na 5432. `DATABASE_URL` em `backend/.env`/`.env.example` ajustada para `localhost:5433`.
- **Schema das 6 tabelas do MER** criado via `node-pg-migrate` (migration única `create-core-tables`). `links.usuario_id` é nullable (`ON DELETE SET NULL`) porque autenticação só chega no Marco 8 — por ora `POST /links` cria links sem dono. IDs em UUID (`gen_random_uuid()`, extensão `pgcrypto`). `status`/`papel`/`tipo` são `VARCHAR` validados na aplicação, não `ENUM` do Postgres (mais simples de evoluir).
- **Slug**: 8 caracteres via `nanoid` com alfabeto sem caracteres ambíguos (sem `0/O`, `1/I/l`), gerado em `backend/src/services/slug.ts`. Colisão de unique constraint tratada com retry (até 5 tentativas) em `createLink`.

## 2026-10-07 — Piso de score por evidência definitiva (alteração no algoritmo do Quadro 3)

- **O que mudou:** `scoring.ts` ganhou `applyEvidenceFloor`, aplicada por hop em `processor.ts`. Safe Browsing com ameaça ou PhishTank/URLhaus (verificado/online) → score mínimo 80 (crítico); urlscan `malicious` → mínimo 50 (alto). O score aditivo puro fica em `hop.analise.scoreAditivo` / `composicao_score.score_aditivo`, e os motivos em `escalonamento`.
- **Motivo:** teste com phishing real e ativo (`anahirschle.com.br/css/domains/eovlogin.php`) deu **48/100, "Risco Baixo"**, mesmo com Safe Browsing 20/20 e urlscan 20/20. A soma ponderada diluía vereditos de listas curadas (Safe Browsing vale ≤ 20 pts e nunca chegaria a "alto" sozinho), e phishing novo costuma ter poucas detecções no VirusTotal (5/30). Era um falso negativo que liberava o acesso sem atrito. Evidências e prints em [`docs/scoring-evidencia-definitiva.md`](docs/scoring-evidencia-definitiva.md).
- **Consequência para o Marco 11:** o experimento A/B deve medir o ganho do léxico BR sobre `score_aditivo`, não `score_final`, senão URLs listadas no Safe Browsing ficam críticas com ou sem léxico e mascaram o efeito.
- **A validar com o orientador:** a regra estende o Quadro 3 (soma ponderada pura); os pisos 80/50 são escolha de projeto.
- **Correções junto:** testes de `getTier` estavam desatualizados (esperavam limiares 40/85; o código usa 50/80) e foram corrigidos.

## 2026-10-07 — Tetos exibidos por fonte alinhados aos tetos reais (lacuna A)

- **O que mudou:** `SOURCE_MAX` em `scoring.ts` passou de VT=30 / urlscan=15 / PhishTank-URLhaus=10 para **VT=25 / urlscan=20 / PhishTank-URLhaus=15** (GSB=20, WHOIS=10 e léxico=15 já batiam). Cada serviço agora exporta o seu teto (`VT_SCORE_MAX`, `URLSCAN_SCORE_MAX`, `PHISH_URLHAUS_SCORE_MAX`, `LEXICAL_SCORE_MAX`...) e um teste (`SOURCE_MAX` em `scoring.test.ts`) falha se os dois voltarem a divergir.
- **Motivo:** a interface mostrava "20/15" no urlscan e "5/30" no VirusTotal, ou seja, uma barra estourada e outra subestimada, porque o `max` exibido (vindo do `SOURCE_MAX`) não era o limite que a fonte realmente aplica. A tela mentia sobre o peso de cada fonte — evidente no print de `docs/scoring-evidencia-definitiva.md`.
- **Consequência:** a soma dos tetos reais é **105**, não 100 (o `score_parcial` continua saturado em 100). O Quadro 3 do PTG (VT=30, urlscan=15, listas=10, soma 100) passa a divergir do código por decisão consciente: o código reflete o que é efetivamente aplicado.
- **A validar com o orientador:** atualizar o Quadro 3 para os tetos reais (e explicar a saturação em 100), ou recalibrar as fontes para somar 100 — o que mudaria scores e exigiria reavaliar o dataset.
- **Links antigos:** o `max` fica gravado em `composicao_score`; links já analisados mostram os tetos antigos até serem reanalisados.

## 2026-10-07 — Denúncias estruturadas e responsáveis (fecha a lacuna F)

- **O que mudou:** denúncia deixa de ser um evento em `analises` (só no tier crítico) e passa a ser um registro na tabela `denuncias`, disponível em **qualquer tier**: `POST /links/:slug/report` com motivo (lista fechada, = `tipo_golpe` do Quadro 5), vetor (= `vetor_distribuicao`) e descrição opcional de até 500 caracteres. `clique_denunciar` foi removido de `/event`.
- **Motivo:** o caso mais valioso é o falso negativo (link malicioso com score baixo), justamente onde o botão não existia. A denúncia antiga não tinha motivo, não tinha proteção contra abuso, ninguém a revisava e erros de rede eram engolidos mostrando "registrada".
- **Responsabilidade:** sessão anônima = HMAC-SHA256(segredo, IP|user-agent|dia), sem IP em texto (LGPD); índice único (link, sessão) + limite de 10/h por IP no Redis (falha aberta); descrição sanitizada. A denúncia **não altera o score** (evita ataque de reputação): só aciona revisão humana; ≥ 3 sessões distintas marcam o link "em revisão". Só denúncias **confirmadas** por admin entram no dataset (`scripts/export-denuncias.ts`, `source = denuncia_usuario`).
- **UI:** painel de denúncia no preview (motivo obrigatório, vetor e detalhes opcionais, texto explicando o destino, erro visível, foco/Esc), e tela `/admin/denuncias` (somente admin; URL sempre não clicável).
- **Limites e riscos:** ver `docs/denuncias-responsabilidade.md` (NAT/CGNAT, limiar 3 não calibrado, revisor único, texto livre não filtrado). Migration `1783000000000_denuncias-revisao`.

## 2026-10-07 — urlscan passa a submeter URLs sem scan recente

- **O que mudou:** `analyzeWithUrlscan` busca o scan do domínio; se não houver um com ≤ 7 dias, **submete a URL** (`/scan`, visibilidade `unlisted`) e espera o veredito (até 60 s). O resultado informa `origem` (`busca` | `submissao`). Configurável por `URLSCAN_*`; `URLSCAN_SUBMIT=false` restaura o comportamento anterior.
- **Motivo:** o PTG promete screenshot e veredito em sandbox, mas o código só consultava scans de terceiros; links novos (phishing recente) saíam `not_found` com score 0, sem screenshot. Detalhes, validação real (28,5 s) e riscos em [`docs/urlscan-submissao.md`](docs/urlscan-submissao.md).
- **Custos assumidos:** +15 a 60 s por URL nova (P95 de 8 s já era inviável), consumo da cota diária e envio da URL a um terceiro (LGPD). A validar com o orientador.

## 2026-10-07 — `idioma_conteudo` e snapshot do HTML no pipeline do dataset

- **O que mudou:** novo `lupa_pipeline/content.py` lê o HTML da URL (GET limitado a 300 KB, sem executar JavaScript), detecta o idioma (`pt-BR`, `pt`, `en`, `es`, `misto`, `outro`, `desconhecido`, `indisponivel`) e grava um snapshot `.html.gz` em `lupa_pipeline/snapshots/` (fora do git). Integrado a `fetch_independent.py`, `fetch_phishdb.py` e à planilha mestra (colunas 16 e 17); `enrich_content.py` enriquece CSVs antigos; `collect-dataset.ts` repassa a coluna.
- **Motivo:** o Quadro 5 do PTG exige `idioma_conteudo` e o pipeline só fazia `HEAD`, então nada guardava o conteúdo. O snapshot também atende à promessa de "preservação do HTML" (65% dos domínios maliciosos vivem < 24 h).
- **Método:** o **texto visível** decide (palavras funcionais pt/en/es); o atributo `lang` só cobre páginas com pouco texto, porque kits de phishing copiados costumam trazer `lang` errado. `pt-BR` × `pt` por marcadores brasileiros (R$, CPF, Pix, +55, "você"...).
- **Limites:** só URLs **vivas** têm idioma (nos testes, 21 de 60 "vivas pela captura HEAD" renderizaram HTML; o resto virou `indisponivel`). Em sites legítimos comprometidos, o idioma detectado é o do **site hospedeiro** (404, "conta suspensa"), não necessariamente o da isca. Heurística sem biblioteca de detecção de idioma, validada por 13 testes e conferência manual de 21 páginas; sem medida formal de acurácia.

## 2026-10-07 — Meta-refresh: decodificar entidades HTML (bug de contagem de hops)

- **O que mudou:** `extractMetaRefresh` passa a decodificar entidades HTML (`&amp;`, `&quot;`, `&#NN;`...) na URL do `<meta refresh>`. Testes novos em `tests/redirects.test.ts`.
- **Motivo:** `api.whatsapp.com/send` repete um meta-refresh para si mesma com `&amp;` na query; sem decodificar, cada volta gerava uma URL "nova" (`amp;` acumulando) e a cadeia ia até o limite de 15 hops. A cadeia real de `whatsapp.sebododisco.com.br` passou de 15 para 7 hops. O bug inflava hops, tempo de análise e cobertura por hop.
- **Detalhes e URLs de teste:** [`docs/urls-de-teste-hops.md`](docs/urls-de-teste-hops.md).

## 2026-10-07 — Certificado TLS inválido não derruba mais a análise

- **O que mudou:** `followRedirects` tenta com validação de certificado; se falhar por erro de certificado, repete **sem validar** só para seguir a cadeia, marca o hop (`tlsInvalido`, `tlsErro`) e o processor grava `hop.analise.tls`. Não altera o score (o WHOIS/SSL já pontua o certificado inválido; evita dupla contagem).
- **Motivo:** phishing com certificado ruim é comum; antes a análise falhava com `unable to verify the first certificate` e o link ficava com erro, ou seja, o sistema ficava cego justamente nesses casos.
- **Risco assumido:** a requisição sem validação só lê texto (sem JavaScript, corpo limitado a 4 KB) e não envia dados do usuário. Registrar na ética/ameaças.
- **Descoberta:** os três destinos testados devolvem `403`, e o resultado é o mesmo com o UA do Lupa, o de navegador e o do `curl`: **não é bloqueio por User-Agent**; respostas idênticas entre domínios apontam para o provedor de hospedagem (causa indeterminada). Decisão: **não contornar** (sem proxies/rotação de IP nem navegador headless); medir e reportar a taxa de 4xx/5xx como resultado.

## 2026-10-07 — Interface: cor por risco do hop e texto do WHOIS/SSL descritivo

- **O que mudou:** o quadro do hop e os números por fonte passam a ser coloridos pelo risco (verde/amarelo/vermelho, limiares 50 e 80), não mais por uma cor fixa; o alerta do WHOIS/SSL descreve o que ocorreu (idade do domínio, certificado, HTTPS, país) em vez de uma frase genérica.
- **Motivo:** nos prints de teste, um link de risco baixo (3/100) exibia o hop em vermelho, contradizendo a tela verde, e o texto "domínio recentemente registrado" aparecia quando os pontos vinham só do certificado.
- **Achados:** a idade do domínio vem `null` em `.br` e `.ink`; e a verificação de SSL do Node reprova sites legítimos com cadeia de certificados incompleta (falso positivo). Ver `docs/prints-do-sistema.md`, itens 5 e 6.

## 2026-10-08 — URLhaus: de API por URL (exige chave) para o feed público

- **O que mudou:** novo `urlhausFeed.ts` carrega o feed `csv_recent` do URLhaus (sem chave), mantém um índice em memória renovado a cada hora e informa `urlhausDisponivel`. `phishTankUrlhaus.ts` usa esse índice no lugar de `POST /v1/url/`. Feed inacessível → resultado marcado como indisponível (não "limpo") e cache de 1 h.
- **Motivo (defeito silencioso):** a API por URL passou a responder `{"error":"Unauthorized"}`; o código lia só `query_status`, tratava como "sem registro" e gravava `ok`. O URLhaus não contribuiu com pontos por um período desconhecido, sem aviso.
- **Limite:** o feed cobre os últimos 30 dias. Testes: 6 em `phishTankUrlhaus.test.ts` (inclui feed indisponível e CSV).
- **Fontes prometidas no PTG:** CERT.br e SaferNet só publicam agregados; PhishTank bloqueia o download em massa (429) e só permite consulta por URL; URLhaus tem 42 URLs `.br` em 72.475 (todas malware). Justificativa e texto pronto em [`docs/fontes-prometidas-no-ptg.md`](docs/fontes-prometidas-no-ptg.md).

## 2026-10-08 — Benignas BR adicionais: dois estratos e filtro de conteúdo impróprio

- **O que foi feito:** `lupa_pipeline/fetch_benign_br.py` coleta benignas BR em dois estratos, gravados em `benign_br_extra_export.csv`: `institucional_dificil` (páginas reais de bancos, governo, e-commerce, telecom e seguros com caminho tipo `/pix`, `/boleto`, `/seguranca`) e `popular` (próximos domínios `.br` do Tranco ainda não usados, por ordem de ranking).
- **Motivo:** as 150 benignas iniciais eram páginas iniciais de sites populares: um conjunto fácil, que subestimaria falsos positivos do léxico BR. O estrato difícil é **adversarial de propósito**; os falsos positivos devem ser reportados **por estrato**.
- **Verificações:** o site deve responder (HTTP < 400, HTML), o domínio registrável não pode mudar após redirecionamentos, domínios que respondem 200 a qualquer caminho (soft-404) perdem os caminhos, e o **texto da página precisa falar do assunto do caminho** (≥ 3 ocorrências da palavra).
- **Erro meu, corrigido:** o primeiro filtro de conteúdo impróprio bloqueava por trechos do nome e **excluiu por engano `riovagas.com.br`, que é um site de empregos**; também deixou passar sites adultos (`redtube`, `xvideos`...). O filtro por trecho ainda bloquearia `transparencia.gov.br` ("trans") e Betim ("bet"). Foi trocado por: trechos longos e inequívocos, palavras curtas só como palavra inteira do host, prefixos de marcas de apostas e checagem do **conteúdo** da página. Testado com 20 casos (inclui falsos positivos conhecidos).
- **Decisão sobre apostas (08/10/2026):** apostas reguladas **não** são excluídas (legais; o vocabulário delas é exatamente o que o léxico penaliza); excluí-las baixaria artificialmente o FP. O filtro barra só adulto explícito e pirataria (7 de 300 candidatos, 2,3%) e registra as exclusões.
- **Resultado:** 150 benignas (71 difíceis + 79 populares); com as 150 iniciais, o grupo benignas BR chega a **300**. Detalhes em [`docs/benignas-br-adicionais.md`](docs/benignas-br-adicionais.md).
- **Limite assumido:** a seleção é automática; não houve curadoria manual de todas as URLs. Recomenda-se revisar uma amostra (10% a 20%) antes de publicar.

## 2026-10-08 — Esclarecimento sobre a chave do urlscan

- A chave do `backend/.env` é válida e sempre funcionou. A busca e a leitura de resultados são públicas (HTTP 200 com e sem chave); o código antigo só fazia isso, então a chave não mudava o resultado. Ela só é indispensável para **submeter** scans, o que o Lupa passou a fazer em 07/10.
- O 403 de `verdicts.overall.malicious` era limitação do plano gratuito para aquele campo de busca, não de autenticação.
- Cotas da chave: 100 submissões `unlisted` por hora e 1.000 por dia. Registrado em [`docs/urlscan-submissao.md`](docs/urlscan-submissao.md).

## 2026-10-08 — Tudo em Docker (sai do stand-by)

- **O que mudou:** `docker-compose.yml` agora sobe `postgres`, `redis`, `migrate` (job), `api`, `worker` e `frontend` (nginx); `pipeline` e `collect` (perfil `tools`) rodam a coleta do dataset e a avaliação sem nada instalado no Windows. Dockerfiles: `backend/Dockerfile` (uma imagem para API, worker e migrations), `frontend/Dockerfile` (build do Vite + nginx com proxy de `/api`), `lupa_pipeline/Dockerfile` (Python). `.dockerignore` mantém segredos e dados fora das imagens.
- **Motivo:** o PTG promete Docker e Compose "para reprodutibilidade" (3.1), mas só o banco e o Redis estavam em container; API, worker e frontend rodavam por `npm run dev:*`, não sobreviviam a reinícios e brigavam por portas (a 3000 estava ocupada por outro projeto). Decisão tomada pelo usuário em 08/10/2026, revertendo o stand-by de 07/10.
- **Defeito encontrado e corrigido:** atrás do nginx a API enxergava o IP do gateway (`172.19.0.1`) como o de todos os usuários, quebrando o limite por IP e o hash de sessão das denúncias. Adicionado `TRUST_PROXY`; a primeira versão da conversão falhou por uma regex errada (`/^d+$/`) e foi pega ao testar com IPs diferentes; corrigido, com `tests/env.test.ts`.
- **Validação:** fluxo completo pelo nginx; 93 testes do backend e 13 do pipeline passam dentro dos containers. Limites (X-Forwarded-For forjável na porta direta, sem TLS, `tsx` em produção) em [`docs/docker.md`](docs/docker.md).

## 2026-10-09 — nginx resolve o nome da API de novo (corrige 502 após recriar a API)

- **O que mudou:** `frontend/nginx.conf` usa o resolvedor interno do Docker (`127.0.0.11`, `valid=10s`) e guarda o destino numa variável, com `rewrite` do prefixo `/api`.
- **Motivo:** o nginx resolvia `api` só ao iniciar; ao recriar a API (novo IP), o login passou a dar 502 (visto pelo usuário). Falha minha: os testes pelo nginx foram anteriores à recriação.
- **Verificação:** troca real de IP da API (172.19.0.5 → 172.19.0.7): 200 sem reiniciar o nginx. Detalhes em [`docs/docker.md`](docs/docker.md), seção 5b.

## 2026-10-13 — Maliciosas internacionais com seleção independente (e situação do dataset)

- **O que mudou:** `fetch_independent.py` ganhou `--region intl` (PhishStats e urlscan fora do Brasil), limite de 3 URLs por domínio, descarte de sinais brasileiros e de páginas em português; `dataset_status.py` mostra N, vivas, idioma e domínios de cada grupo frente à meta de 300. Rodado no container `pipeline`.
- **Motivo:** o conjunto internacional antigo vinha do começo do Phishing.Database e nunca foi capturado (a origem equivalente no lado BR teve 3% de URLs vivas); grupos com estado de vida diferente confundem o A/B.
- **Resultado:** 300 URLs, 60% vivas (BR independente: 36%), 11 páginas em português descartadas (golpes contra o Brasil hospedados fora). Detalhes e limites em [`docs/maliciosas-internacionais.md`](docs/maliciosas-internacionais.md). A lista única do que falta está em [`docs/o-que-falta.md`](docs/o-que-falta.md).
- **Falha minha no caminho:** a primeira versão não descartava português; foi o campo `idioma_conteudo` que expôs as 11 páginas, e o script passou a filtrá-las.

## 2026-10-13 — Decisões do usuário e instrumentação do P95

- **Re-análise automática desligada por padrão** (`REANALYSIS_ENABLED=true` para ligar): o PTG a exclui do escopo e o usuário decidiu não tratá-la no TG. O worker registra no log que está desligada. O botão manual "Reanalisar" continua.
- **Sem pedido formal ao CERT.br e à SaferNet.** O TG dirá que os dados não foram solicitados.
- **PhishTank `checkurl`:** sem script extra; a consulta já ocorre em cada análise e fica em `score_phishtank_urlhaus`. Serve para reforçar o rótulo das maliciosas.
- **Prazo:** documentação ao orientador até 26/10/2026. Cronograma em [`docs/o-que-falta.md`](docs/o-que-falta.md).
- **Natureza da pesquisa:** pendente; sugestão "aplicada com delineamento experimental".
- **Instrumentação do P95:** o worker grava `tempo_analise_ms` (total, sem a fila) em `composicao_score` e `latenciaMs` por fonte em cada hop; a API devolve `tempoAnaliseMs` e o `collect-dataset` o inclui no CSV. Primeira medida: `uol.com.br` 8,6 s (urlscan 7,4 s). Opções para o P95 e para o teste de SSL em [`docs/limitacoes-ssl-e-p95.md`](docs/limitacoes-ssl-e-p95.md).

## 2026-10-13 — Antes da avaliação: SSL por motivo, variantes exatas de score e parada por cota

- **Natureza da pesquisa:** aplicada, com delineamento experimental (decidido pelo usuário).
- **SSL (`whois.ts`):** o motivo da falha passa a ser classificado (`sslMotivo`): cadeia incompleta não pontua (o Node não baixa intermediários, os navegadores baixam); expirado, autoassinado, nome divergente e não confiável pontuam +3; tempo esgotado e erro de conexão não pontuam (antes contavam como inválido). Teste real: `fatecid.com.br` é `nome_divergente` (a suposição de cadeia incompleta estava errada).
- **Variantes exatas para o A/B:** o worker calcula, por hop e a partir das mesmas respostas das fontes, `semBr`, `semWhois` e `finalSemBr`; `composicao_score` guarda o máximo entre os hops; a API e o CSV do `collect-dataset` as expõem. Substitui a subtração aproximada (`score_final − léxico`), que era inexata com vários hops e com o teto de 100.
- **`collect-dataset`:** um arquivo por grupo (nome do CSV de entrada) e `--resume` só do grupo informado; registra `status_virustotal` e `status_urlscan`; descarta e refaz o que ficou sem VirusTotal; **para sozinho** após 3 URLs seguidas sem VirusTotal (cota). Antes, uma execução sem cota produzia dados inválidos silenciosamente.
- **Conjuntos do experimento:** `build_experiment_sets.py` (seed 42) gera 300 URLs por grupo em `lupa_pipeline/experimento/`, sem filtrar por URL viva. Roteiro em [`docs/avaliacao-runbook.md`](docs/avaliacao-runbook.md).
- **Medida de latência:** URL nova ≈ 32 s, dos quais 30,4 s no VirusTotal. Ver [`docs/limitacoes-ssl-e-p95.md`](docs/limitacoes-ssl-e-p95.md).

## 2026-10-13 — Material de anotação (kappa) e campos automáticos do Quadro 5

- **O que foi feito:** `build_annotation_sheets.py` gera duas planilhas de anotação (A e B, mesmos 120 itens em ordem diferente, anotação às cegas, entradas protegidas, listas suspensas, URLs só como texto), o gabarito (não distribuir) e `dataset_auto_anotado.csv` com os campos objetivos das 1.200 URLs. `export-lexical.ts` gera o `features_lexicas` com o modelo léxico do Lupa; `kappa.py` calcula kappa por campo, a concordância com o rótulo de origem e a qualidade das sugestões automáticas. `annotation.py` concentra vocabulário, sugestões e kappa (10 testes).
- **Amostra:** 120 itens (10%), estratificados: 60 maliciosas (30 BR + 30 internacionais; 20 vivas + 10 fora do ar) e 60 benignas (controle contra o viés de "tudo é golpe").
- **Limite medido:** a sugestão automática de tipo de golpe e marca é fraca (90% `outro`; marca em 15%) porque a seleção independente do léxico deixa poucas URLs com sinal brasileiro. `tipo_golpe` e `marca` só têm anotação confiável na amostra de 120: desvio do PTG ("cada URL receberá anotação rica") a declarar. `vetor_distribuicao` = `desconhecido` (os feeds não informam).
- **Segurança:** células gravadas como texto (sem injeção de fórmula); URLs sem link; instrução de não abrir.
- **Achados de idioma:** só 51% das maliciosas BR que responderam estão em português; `ben_intl` tem 27 páginas em português e 42% sem resposta.

## 14/10/2026: início da avaliação (grupo `mal_br_300`)
- **O que foi feito:** cache externo zerado e `mal_br_300` rodado pelo `collect` no Docker, sem alterar o algoritmo. Detalhes e números em [docs/avaliacao-resultados-parciais.md](docs/avaliacao-resultados-parciais.md).
- **Resultado:** 181 de 300 analisadas; 119 fora do ar (88 DNS, 16 SSL, 10 timeout, 2 recusadas, 3 sem mensagem). Recall 7,7% (14/181).
- **Decisão de análise:** erro = "não avaliado", nunca "baixo"; reportar resultados sobre as analisáveis e sobre os 300, separando vivas e mortas.

## 15/10/2026: script de análise A/B e primeira leitura
- **Feito:** `lupa_pipeline/analyze_ab.py` (+ testes). Primeira leitura em `mal_br_300`: ganho do léxico BR = 0,0 pp (meta ≥ 8 pp); P95 de 83 s (meta 8 s). Detalhes em `docs/avaliacao-resultados-parciais.md` §6.
- **Decisão:** não alterar pesos nem algoritmo depois de ver os dados; reportar o resultado como está, com a discussão.

## 15/10/2026: trabalho futuro e Cloudflare
- Conteúdo da página (além da URL) fica como trabalho futuro; ganho do léxico BR em `mal_br` = 0 pp reportado como achado. Cloudflare registrado como trabalho relacionado. Ver `docs/trabalhos-futuros-e-relacionados.md`.

## 15/10/2026: ben_br_300 concluído
- 276 de 300 analisadas, FP = 0,0% (IC 0,0–1,4), A−B = 0 pp; P95 88,7 s. Ver docs/avaliacao-resultados-parciais.md §7.

## 16/10/2026: mal_intl_300 concluído
- 218 de 300 analisadas, detecção 21,1% (IC 16,2–27,0), A−B = 0 pp; P95 84,2 s. Ver docs/avaliacao-resultados-parciais.md §8.

## 17/10/2026: avaliação dos 4 grupos concluída
- ben_intl: 209/300 analisadas, FP 0,5% (1: github.io), 30% do grupo é infraestrutura sem site. Síntese em docs/avaliacao-resultados-parciais.md §10: FP BR 0,0% (ok), ganho do léxico 0,0 pp (não atingido), P95 ~85 s (não atingido).

## 17/10/2026: rascunho do Capítulo III
- Escrito `docs/capitulo-iii-rascunho.md` (Resumo, 3.2, 3.4, 3.5) com os números da avaliação. Métricas do PTG: FP BR atingida; ganho do léxico, FN em mal_br (92,3%), acurácia (61,5%) e P95 não atingidas. PhishTank/URLhaus: 0 acertos em 1.399 consultas (fonte disponível). Pendentes: kappa, SUS, cobertura por hop, prints.

## 17/10/2026: falha do VirusTotal encontrada e TG redigido
- VT indisponível em 347 de 1.446 hops (24%): 268 por defeito ao ler a análise de URLs novas (`attributes.stats`), 73 por cota. O CSV mostrava `ok` (status agregado). Pior caso não muda nenhuma classificação. Detalhes em docs/avaliacao-resultados-parciais.md §11. Decisão (corrigir e repetir ou manter como limitação) fica com o autor e o orientador.
- Cobertura por hop: 100% das cadeias seguidas até o fim; 73,9% dos hops com as seis fontes.
- Documento completo do TG gerado em `docs/TG_Lupa_rascunho.docx` (+ PDF), com as pendências em vermelho.

## 20/10/2026: lista do que falta revisada
- `docs/o-que-falta.md` reescrito: separa o que só o autor faz (anotação, decisões com o orientador, SUS, citações, prints, diagramas, revisão final) do que o Claude faz a pedido (kappa, pacote do dataset, correção do VT + nova avaliação só se o orientador pedir) e do que não será feito (registrado como limitação/trabalho futuro).
- `docs/conteudo-do-tg.md` (seções 4 e 5) atualizado: métricas agora medidas, falha do VT, citações a conferir. Notas de atualização em `roteiro-tg.md` e na auditoria.

## 20/10/2026: pacote de publicação do dataset
- `lupa_pipeline/build_dataset_package.py` gera `lupa_pipeline/publicacao/lupa-br-dataset/` (+ zip): 1.200 registros, 36 campos, JSON Schema, validação só com biblioteca padrão, README, CC BY 4.0, CITATION.cff, `.zenodo.json`. Validação OK; 36 testes do pipeline passando.
- Achados: `example.com` está em `mal_intl` (tag de terceiro no urlscan) e em `ben_intl`; `ozon.ru` ficou `nao_concluido`. Declarados no README; rótulos não corrigidos à mão. Detalhes em `docs/dataset-publicacao.md`.

## 21/10/2026: rótulos suspeitos sinalizados (não corrigidos)
- Dataset: novas colunas `rotulo_suspeito` e `motivo_suspeita` (LBR-0197 `nfe.fazenda.gov.br`, LBR-0683 `example.com`); `label` mantido para reproduzir o TG. README orienta usar `label_humano` e excluir suspeitos. Validação OK; 38 testes.
- TG (`TG_Lupa_rascunho.docx`, seção 3.3): frase sobre o ruído atualizada com example.com e a sinalização.

## 21/10/2026: formulário de avaliação com usuários
- `docs/formulario/criar_formulario.gs` (Google Apps Script) cria o Google Form: consentimento, perfil, 3 telas (A/B/C sem revelar o nível), SUS de 10 itens e aceitação; planilha de respostas e pasta no Drive. Prints novos das 3 telas (21/10) em `docs/img/tela-preview-*-2026-10-21.png`. Método, cálculo do SUS e limitações em `docs/formulario/README.md`.
- Limitação principal: participantes veem imagens, não usam o sistema (SUS como percepção).

## 21/10/2026: formulário publicado
- Google Form criado pelo script e publicado; aguardando respostas (meta 10 a 20 até 23/10).

## 21/10/2026: prints do sistema recapturados
- 13 telas capturadas por automação (Edge headless + CDP) com usuário de demonstração `demo@lupa.test` (admin, só no banco local) e 2 denúncias de teste; TG regenerado com Figuras 4 a 12 novas (14 figuras, 57 páginas). Ver `docs/prints-do-sistema.md`.

## 21/10/2026: citações conferidas, diagramas e testes no TG
- Citações do PTG conferidas na fonte (`docs/citacoes-conferidas.md`): Maggi (não Antoniades) para os 622 encurtadores; Santana (não Augusto); Gochhait no IJEECS (não IEEE Access); Choo 2023 (POMACS); Lain (não Petelka); FBSP = Pix **ou boletos**; Pix 63 bi transações em 2024. Retirados: 65% de links com encurtador, números da Starti, Cuttly, SHAP, "74% → 35%". 13 notas de rodapé para fontes sem autor.
- Diagramas novos (arquitetura, casos de uso, fluxo por hop, ER, sequência) e print dos testes com cobertura (80,3% instruções, 82,8% linhas). Abstract revisado.
- Versão nova salva como `docs/TG_Lupa_rascunho_v3.docx` porque o arquivo anterior estava aberto no Word.

## 25/10/2026: DOI reservado no Zenodo
- DOI 10.5281/zenodo.23650677 (rascunho, não publicado). Inserido no pacote (README, CITATION.cff) e no TG (Introdução, 2.3.4, 3.4, referência NEVES 2026). Publicação (Publish) depois do aval do orientador. Arquivos para upload copiados em Desktop\Zenodo_Lupa.

## 25/10/2026: nome do orientador corrigido
- O orientador é o **Prof. Marlon Palata Fanger Rodrigues** (o nome anterior, herdado de uma versão antiga, estava errado). Corrigido na folha de rosto e na lista de pendências do TG, no README, no CLAUDE.md, em `docs/dataset-publicacao.md`, no colaborador (Supervisor) do `.zenodo.json` e também nos documentos antigos `docs/PTG_Lupa_v5.docx` (folha de rosto) e `docs/TG_Lupa_rascunho.docx`; pacote e TG regenerados. A titulação (Me./Dr.) segue em vermelho.

## 26/10/2026: formulário de usabilidade no TG
- 9 participantes. SUS 85,8. TG: 2.5, 3.2.7 (nova Tabela 14), 3.3, 3.5, Resumo e Abstract; referência Lewis e Sauro (2018). Resumo corrigido para "golpes com Pix ou boletos falsos" (correção do FBSP que faltava ali).
- Kappa calculado (0,88 no campo principal; `lupa_pipeline/anotacao/resultado_kappa.md`), mas **não inserido**: as planilhas foram gravadas por script (openpyxl), e a B foi criada do zero em 25/10; falta o autor confirmar como a anotação foi feita.
- **Kappa inserido (26/10, depois):** o autor confirmou que a anotação foi feita por duas pessoas com assistência de IA generativa (decisão final de cada anotador). TG: 2.x (método), 3.2.6 com a nova Tabela 13 (kappa por campo), linha do kappa na Tabela 11 (0,88, atingida) e limitação em 3.3 (IA comum pode elevar o kappa). Faltam, em vermelho: perfil do anotador B e nome da ferramenta de IA. Dataset regenerado com campos humanos (112 de 120 com rótulo de consenso; 27 divergências sem consenso ficam vazias) e README do dataset atualizado; arquivos de `Desktop\Zenodo_Lupa` substituídos. TG com 59 páginas e 14 tabelas.

## 26/10/2026: decisões finais do TG (autor) e remoção do vermelho
- Folha de rosto: "Prof. Marlon Palata Fanger Rodrigues", sem titulação.
- Natureza: mantida "aplicada, com delineamento experimental". Hipótese: resultado negativo apresentado como está.
- P95: texto reformulado (meta definida no PTG sem prever os limites das APIs gratuitas; critério passa a "veredito parcial em poucos segundos, completo depois", como trabalho futuro).
- Dataset publicado com as 1.200 URLs (Objetivo 3 ajustado). Defeito do VirusTotal mantido como limitação.
- Ética/LGPD: nenhum nome de participante armazenado (formulário sem nome/e-mail, anotadores como A e B).
- Anotação: anotador B é colega do curso de ADS; Claude e ChatGPT usados só na redação das observações (classificação pelos anotadores). Limitação "IA pode elevar o kappa" retirada por isso.
- Declaração de uso de IA (Claude e ChatGPT: código, redação/revisão do texto, observações da anotação) adicionada ao fim da seção 2.2.
- Página de pendências e todo o texto em vermelho removidos; TG com 57 páginas, 14 tabelas, 17 figuras.

## 2026-11-09 — Correções do orientador (TG v4)

- Aplicadas as 12 correções do arquivo do Prof. Marlon; detalhes em `docs/correcoes-orientador-2026-11-09.md`.
- **Gerador perdido:** o `build.js` (pasta temporária) foi apagado; o v4 foi feito editando o XML do v3 com `docs/tg-fonte/patch_v4.py`. O `.docx` v4 passa a ser a fonte do texto.
- **Quadro x Tabela e Considerações finais:** seguem o orientador, embora o `Modelo TG ADS 2022 v1.doc` use "Tabela" para os comparativos e numere "3.5 Considerações finais".
- **Fonte primária:** FBSP/Datafolha (ago. 2025) citado para os 24 milhões de vítimas e R$ 28,8 bi (antes "quase R$ 29 bi", via notícia). ADDP (28 milhões) segue como dado de imprensa.
- **Siglas:** lista reduzida às usadas mais de uma vez no texto; as de uso único vêm por extenso.
