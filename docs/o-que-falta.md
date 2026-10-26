# O que ainda falta (lista única e atual)

Atualizado em **26/10/2026**, dia da entrega ao orientador. O TG ([TG_Lupa_rascunho_v3.docx](TG_Lupa_rascunho_v3.docx) e `.pdf`, 57 páginas, 14 tabelas, 17 figuras)
**não tem mais nenhum trecho em vermelho**, e tudo está commitado.

## 1. Falta (só você)
1. **Entregar o TG ao orientador** (Prof. Marlon Palata Fanger Rodrigues).
2. **Zenodo:** enviar os 6 arquivos de `Desktop\Zenodo_Lupa` (CSV, schema.json, README.md, validate.py, LICENSE, CITATION.cff) ao rascunho do DOI
   10.5281/zenodo.23650677 e clicar em **Publish** depois do aval dele. Até lá, o link do DOI não abre. Roteiro em [dataset-publicacao.md](dataset-publicacao.md).

Opcional, só se o orientador pedir: gráficos para o Capítulo III (detecção por grupo, distribuição de scores, P95 por grupo) e corrigir o defeito do VirusTotal
com nova avaliação (~4 dias de cota).

## 2. Já feito
- **Plataforma completa**, em Docker; piso por evidência definitiva; urlscan com submissão; URLhaus pelo feed público; meta-refresh e TLS inválido corrigidos; SSL por motivo; denúncias.
- **Experimento:** 4 grupos de 300 URLs (`lupa_pipeline/experimento/`), avaliação de 14 a 17/10 e análise A/B (`analyze_ab.py`); resultados em [avaliacao-resultados-parciais.md](avaliacao-resultados-parciais.md).
- **Métricas do PTG (3.6):** FP BR 0,0% (atingida), ganho do léxico 0,0 pp, FN BR 92,3%, acurácia 61,5%, P95 83 a 89 s, cobertura por hop (100% das cadeias; 73,9% dos hops com as 6 fontes), **kappa 0,88 (atingida)**.
- **Anotação (26/10):** 120 URLs, anotadores A (autor) e B (colega de ADS), Claude e ChatGPT só na redação das observações; kappa por campo na Tabela 13 (`lupa_pipeline/anotacao/resultado_kappa.md`).
- **Formulário de usabilidade (26/10):** 9 participantes, SUS 85,8, Tabela 14 ([formulario/resultado.md](formulario/resultado.md)).
- **Dataset Lupa-BR:** pacote com 1.200 URLs, campos humanos (112 com consenso), JSON Schema, validação, CC BY 4.0, CITATION.cff e DOI reservado ([dataset-publicacao.md](dataset-publicacao.md)).
- **TG:** texto completo; citações conferidas ([citacoes-conferidas.md](citacoes-conferidas.md)); 13 prints, 5 diagramas e print dos testes com cobertura; declaração de uso de IA (2.2); nome do orientador corrigido; página de pendências e vermelho removidos.

## 3. Decisões (todas tomadas em 26/10; detalhes em `DECISIONS.md`)
| Tema | Decisão |
|---|---|
| Natureza da pesquisa | Aplicada, com delineamento experimental |
| Resultado da hipótese | Reportado como está: ganho do léxico 0,0 pp (não confirmada); FP BR 0,0% (atingida) |
| Meta de P95 (8 s) | Não atingida; texto explica que o limite das APIs gratuitas não foi previsto no PTG e reformula o critério como "veredito parcial em poucos segundos, completo depois" (trabalho futuro) |
| Tamanho do dataset | 1.200 URLs (Objetivo 3 ajustado) |
| Defeito do VirusTotal | Mantido como limitação (pior caso não muda nenhuma classificação) |
| Ética e LGPD | Nenhum nome de participante armazenado (formulário sem nome/e-mail; anotadores como A e B) |
| Uso de IA | Declarado no fim da seção 2.2 |
| Re-análise automática | Desligada; não citada no TG |
| CERT.br e SaferNet | Sem pedido formal; no TG: "não foram solicitados" |

## 4. Problemas conhecidos (registrados como limitação no TG, seção 3.3)
- **VirusTotal indisponível em 24% dos hops** (defeito para URLs novas + cota); pior caso não muda nenhuma classificação.
- Idade do domínio vem vazia para `.br` (WHOIS não devolve a data); o "país" é o do registrante.
- O Node não completa certificados intermediários (cadeia incompleta **não** é penalizada desde 13/10).
- Decaimento: 40% das maliciosas BR e 27% das internacionais já estavam fora do ar na avaliação.
- P95 muito acima de 8 s (VirusTotal grátis, PhishTank 1 consulta/20 s, sandbox do urlscan).
- Avaliação com usuários pequena (9 participantes, conveniência, sem pessoas de TI, por imagens das telas).
