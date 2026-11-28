# Links do TG conferidos em 27/11/2026

Abri cada página no Chrome. Em ACM e Elsevier, que pedem verificação do Cloudflare, confirmei os dados pelo Crossref. Todas as mudanças estão em `tg-final/TG_Lupa_v6.docx` e `.pdf`, que continuam com 58 páginas. O script é `tg-final/links_referencias.py`.

## Links clicáveis no PDF

Antes, o PDF não tinha links de verdade, e o leitor de PDF tentava reconhecer as URLs pelo texto. Quando a linha quebrava num hífen da URL ("…helping-" / "hackers"), ele juntava as linhas e apagava o hífen. Isso gerava "helpinghackers", "depessoas" e "puxamaumento", todos com erro 404. Os três estavam na página 11.

Agora todas as URLs das notas e das referências, e todos os DOIs (que apontam para `https://doi.org/…`), são hiperlinks do Word. O PDF tem **42 links clicáveis com o endereço completo**. A aparência do texto não mudou.

Testei os 42. Todos respondem com 200, menos os 4 DOIs da ACM, que devolvem 403 para programas porque o Cloudflare bloqueia acesso automático. No navegador, eles abrem depois da verificação do Cloudflare, e conferi esses 4 pelo Crossref.

Ao **copiar** uma URL que quebra de linha, o leitor de PDF ainda pode apagar o hífen. Para abrir, clique no link.

## Notas de rodapé (19 links)

| Nota | Link | Situação | O que foi feito |
|---|---|---|---|
| 13 | `https://www.cert.br/stats/` | **404, página não encontrada** | Trocado por <https://stats.cert.br/>, a página oficial de estatísticas do CERT.br, que tem a seção "Páginas Falsas" sobre phishing. |
| 13 | `https://new.safernet.org.br/indicadores` | **404, página não encontrada** | Trocado por <https://indicadores.safernet.org.br/>, o painel de indicadores da Central de Denúncias. |
| 7 | Cloudflare `…/traffic-policies/domain-categories/` | Redireciona | Atualizado para `…/traffic-controls/domain-categories/`. |
| 10 | `https://urlscan.io/docs/api/` | Redireciona | Atualizado para <https://docs.urlscan.io/pages/api-intro>. |
| 12 | `github.com/mitchellkrogza/Phishing.Database` | Redireciona, porque o repositório mudou de dono | Atualizado para <https://github.com/Phishing-Database/Phishing.Database>. |
| 1–12 | As outras 14 páginas | Abrem e mostram o conteúdo citado | Nada a mudar. |

O "Acesso em" de todas as notas passou de 21 out. 2026 para **27 nov. 2026**.

## Referências

- **Os 9 DOIs** resolvem e levam ao artigo certo: Antoniades, Barros, Choo, Gochhait, Guarizi, Mamun, Neves (Zenodo), Potpelwar e Teixeira.
- **A URL do FBSP** funciona. Ela redireciona para o novo endereço do repositório, mas o handle continua valendo. O "Acesso em" passou para 27 nov. 2026.
- **Referências que não tinham link**, onde acrescentei "Disponível em" ou DOI:

| Referência | Acrescentado |
|---|---|
| Baskota (2025) | arxiv.org/abs/2504.21049 |
| Carr (2025), Cofense | Link do post |
| Coutinho (2023), UNESP | hdl.handle.net/11449/239096 |
| Cruz (2025), UNESP | hdl.handle.net/11449/314406. Difícil de achar no Google, mas está no repositório da UNESP. |
| Lain (2025), USENIX | Página do artigo |
| Le Pochat (2019), NDSS | DOI 10.14722/ndss.2019.23386 |
| Maggi (2013), WWW | DOI 10.1145/2488388.2488463 |
| Minillo Moreira (2024), FatecSeg | artigos.fatecseg.com.br/…/view/254. O endereço antigo da Fatec Ourinhos agora redireciona para lá. |
| Neumann (2011), W2SP | PDF em ieee-security.org |
| Saka (2025), CHI | DOI 10.1145/3706598.3714267 |
| Santana (2019), UFBA | PDF no site do orientador |
| Silverguard (2025) | PDF do estudo, hospedado no Finsiders |
| Souza (2019), PhishKiller | p. 81-90 e DOI 10.5753/sbseg_estendido.2019.14009 |

- **Lewis e Sauro (2018):** o artigo existe, mas o PDF antigo do periódico dá 404, porque o site virou o *Journal of User Experience* e só tem números de 2025 em diante. Mantive a referência como artigo de periódico, sem link.
- **Clássicos sem link:** Brooke, Cohen, Gil, Landis e Koch, McNemar, Mohammad, Thaler e Sunstein, e Wilson. Ficaram como estavam.
