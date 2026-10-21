# Citações e números conferidos nas fontes (21/10/2026)

Conferência feita para o TG (`TG_Lupa_rascunho.docx`), item "grupo 1" das pendências. Para cada citação herdada do PTG: o que a fonte diz e o que mudou no texto.
Regra adotada: **o que não foi confirmado em fonte primária saiu do texto**, em vez de ficar sem fonte.

## Corrigidas (estavam erradas no PTG)
| Citação no PTG | O que a fonte mostra | Mudança no TG |
|---|---|---|
| **Antoniades et al. (2013)**, "Two years of short URLs internet measurement", 622 encurtadores, 24,9 mi URLs | Esse estudo é de **Maggi et al. (2013)**, WWW '13, Rio de Janeiro, p. 861-872 (622 serviços, mar/2010 a abr/2012, ~25 mi URLs; contramedidas ineficazes). Antoniades et al. publicaram **"we.b: the web of short URLs"** (WWW '11, Hyderabad, p. 715-724) | Duas referências separadas e corretas; a afirmação "modelo de adoção residual" (sem fonte) saiu |
| **Augusto (2019)**, UFBA | O TCC é de **Pedro Augusto Vitor de Santana** (orientador: Rodrigo Rocha Gomes e Souza), dez. 2019; trata de blacklists, autenticação, linkrot e previsibilidade | Citado como **Santana (2019)** |
| **Gochhait et al. (2024)**, "IEEE Access", algoritmo com "cinco fatores" e bloqueio prévio | Publicado no **Indonesian Journal of Electrical Engineering and Computer Science**, v. 35, n. 1, p. 284-291 (DOI 10.11591/ijeecs.v35.i1.pp284-291): encurtador Django com foco em impedir sequestro e redirecionamento a anúncios. "Cinco fatores" não encontrado | Veículo corrigido; descrição reduzida ao que o resumo afirma; na Tabela 1, "Análise por hop: não descrita" |
| **Choo et al. (2022)**, "Understanding URL classification in VirusTotal", ACM SIGMETRICS | Título real: "A Large Scale Study and Classification of VirusTotal Reports on Phishing and Malware URLs"; publicado em **Proc. ACM Meas. Anal. Comput. Syst., v. 7, n. 3, art. 59, 2023** (DOI 10.1145/3626790) | Citado como Choo et al. (2023) com a referência correta |
| **Petelka et al. (2025)**, arXiv:2502.20234 | Autores reais: **Lain, Nakatsuka, Kostiainen, Tsudik, Capkun**, USENIX Security 2025, p. 1435-1454; 2.673 participantes | Lain et al. (2025) |
| "Fricção reduziu cliques perigosos de **74% para 35%**" (Saka e Petelka) | Não aparece no resumo de Saka et al. (489 participantes; conselho específico > genérico; conselho impreciso reduz acurácia) nem no de Lain et al. | Número retirado; descrição dos dois estudos pelo que os resumos dizem |
| **Costa Junior et al. (2025)** como prova de falta de datasets em português | O arXiv:2511.23183 trata de fóruns da dark web, não de phishing | Retirado; a frase virou constatação do autor ("na literatura consultada, não foi identificado...") |
| **Neumann et al. (2011)** "classificaram as ameaças em quatro categorias" | O artigo analisa uso malicioso, rastreamento, enumeração e vazamento de URLs para buscadores, e descreve ataque com SSLStrip; "quatro categorias" não confirmado | Descrição reescrita pelo que o artigo faz |
| **FBSP**: "fraudes envolvendo o Pix", 24 mi vítimas, R$ 29 bi | Pesquisa **Datafolha para o FBSP**: golpes com **Pix ou boletos falsos**, jul/2024 a jun/2025 (Rádio Senado; também citada no estudo da Silverguard) | Texto ajustado ("Pix ou boletos falsos"); fonte em nota de rodapé; a referência ao "Anuário 2025" saiu (não era a fonte) |
| **Pix: 42 bilhões de transações por ano** | 42 bi é **2023**; em **2024 foram mais de 63 bilhões** (Finsiders, com dados do BC) | Texto atualizado, com nota de rodapé |
| **Cofense**: "diversos trojans" | Post de 19/11/2025 (Madalynn Carr): t.ly, TinyURL, Rebrandly, is.gd, goo.su, qrco.de; Lumma, Pure Logs, RATs; **28%** das campanhas entregaram malware | Texto preciso; referência CARR (2025) + nota com a URL |

## Retiradas (sem fonte primária encontrada)
| Afirmação | Situação |
|---|---|
| "~65% dos links de phishing de 2024 usavam encurtador" | Nenhuma fonte encontrada; outros relatórios trazem números muito diferentes (ex.: 10,2% das campanhas com redirecionamento usam encurtador) |
| Starti: "65% dos domínios maliciosos brasileiros vivem menos de 24 h" e "TLDs mais abusados" | Nenhuma fonte da Starti encontrada; parágrafo e referência retirados (os TLDs continuam no modelo léxico como escolha de projeto) |
| Cuttly "Safe Redirecting" | Sem documentação primária; retirado do texto e da Tabela 2 |
| Trabalhos sobre SHAP (IJRASET 2025, MDPI 2026, MDPI Electronics 2025) | Referências vagas no PTG; parágrafo retirado do Capítulo I (SHAP segue como trabalho futuro) |
| Telegram 11,8% (Silverguard) | O gráfico do estudo não permite atribuir com certeza 13,1% e 11,8% entre Facebook e Telegram; mantidos WhatsApp, Instagram e Facebook, coerentes com "2 em cada 3 golpes começam na Meta" |
| Cloudflare: "isolamento de navegador" e "Email Security" | Mantidos só os produtos confirmados na documentação: Radar URL Scanner e categorias do Gateway |

## Confirmadas (sem mudança de conteúdo)
Barros et al. (2022, Piracema: 942.471 registros, 2016-2021); Souza et al. (2019, PhishKiller: 98,3%, 81,68 ms); Teixeira et al. (2023, DIAHPhish, p. 376-389, >99,5%);
Guarizi et al. (2025, SBSeg, p. 693-709, 50.261 URLs, 55,5% maliciosas, XGBoost 99,51%, extensão de navegador); Coutinho (2023, UNESP Bauru, 88.647 registros, XGBoost);
Cruz (2025, Lucas Puerta Cruz, UNESP/IBILCE, 96,9%); Minillo Moreira et al. (2024, FatecSeg, Kaggle 10.000 × 48, SVM 96,48%; a edição aparece como IV ou V conforme a página, por isso o TG não numera a edição);
Silverguard e SOS Golpe (2025, 3ª ed.: WhatsApp 29,6%, Instagram 21,4%, Facebook 13,1%); ADDP (28 mi fraudes com Pix, jan-set/2025, divulgado em nov/2025);
Bitly (Threat Detection Service, blog oficial); Rebrandly (verificação na criação e bloqueio, páginas de suporte); Baskota (2025).

## Referências novas (datasets citados no texto)
Mamun et al. (2016, ISCX-URL-2016, LNCS 9955, p. 467-482); Mohammad, Thabtah e McCluskey (2012, UCI Phishing Websites, ICITST 2012); Potpelwar, Kulkarni e Waghmare (2025, LegitPhish, Data in Brief v. 63, 111972).

## Notas de rodapé
Fontes sem autoria (só URL) foram para notas de rodapé, como pede o Modelo TG ADS: Cofense (URL), Rádio Senado (FBSP/Datafolha), E-Commerce Brasil (ADDP), Bitly, Rebrandly, Finsiders (Pix),
Cloudflare, VirusTotal, Google Safe Browsing, urlscan.io, PhishTank/URLhaus, fontes de coleta (PhishStats, OpenPhish, Phishing.Database, Tranco), CERT.br/SaferNet. Acesso: 21 out. 2026.

## Ainda vale você olhar
- A referência de Mohammad, Thabtah e McCluskey (2012) foi montada pelo título do artigo de apresentação do dataset na UCI; confira o título exato se quiser citar o artigo (a UCI sugere citar o próprio dataset, DOI 10.24432/C51W2X).
- A afirmação sobre os encurtadores brasileiros (Encurta.com.br etc.) vem do exame feito pelo autor no PTG; está escrita como "examinados pelo autor".
