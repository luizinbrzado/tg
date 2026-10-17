# Trabalhos futuros e trabalhos relacionados (decisões de 15/10/2026)

## 1. Trabalho futuro: analisar o conteúdo da página, não só a URL
- **Motivo (medido):** em `mal_br_300` (181 analisadas), o léxico BR deu algum ponto em 55 URLs (30%), máximo de 8 em 15 possíveis; nenhuma URL chegou a 10 pontos e nenhum score aditivo chegou a 35, com ou sem léxico. Ganho do léxico = 0,0 pp (meta do PTG: ≥ 8 pp).
- **Causa:** muitas maliciosas BR são sites comprometidos de empresas brasileiras; a URL não carrega vocabulário de golpe. O que denuncia o golpe está no conteúdo (Pix, CPF, "regularize", formulário de senha, marca no logo).
- **Decisão:** não implementar neste TG (o PTG define o léxico como análise 100% local da URL; mexer depois de ver os dados invalidaria a avaliação). Registrar como trabalho futuro e discutir o resultado de 0 pp como achado.
- **Análise permitida sem mudar o sistema:** reportar também o ganho do léxico no subgrupo cujas URLs têm sinal brasileiro (ex.: marca imitada no domínio), identificado no pré-processamento.

## 2. Trabalho relacionado: Cloudflare (comentário do orientador na apresentação do PTG)
Conferir nomes e planos na documentação atual antes de citar (não verificado em fonte primária).
- **Produtos próximos:** Radar URL Scanner (veredito, redirecionamentos e screenshot de uma URL), Gateway/DNS filtering com categorias (phishing, malware, domínio recém-registrado), Email Security, Browser Isolation.
- **Diferenças para o Lupa:** soluções fechadas e corporativas; sem encurtador, sem score por hop explicável, sem modelo de ameaças brasileiro, sem fricção adaptativa para o usuário final em três níveis, sem dataset público anotado.
- **Uso possível (trabalho futuro):** Radar URL Scanner como sétima fonte; ranking de domínios do Radar como alternativa ao Tranco na seleção de benignas (ajudaria o `ben_intl`); fonte com cota maior ajudaria o P95.
