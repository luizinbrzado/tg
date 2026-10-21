# Formulário de avaliação com usuários (SUS + telas de fricção)

Criado em 21/10/2026 para o critério recomendado pelo Modelo TG ADS (2.5: formulário com usuários finais potenciais). Entra nas seções 2.5 e 3.2.7 do TG.

## Como criar (5 minutos, uma vez)
1. No Google Drive, abra a pasta **"Lupa - Formulário de avaliação (TG)"** (já criada:
   https://drive.google.com/drive/folders/1lSH5Z9RYw8DJ8CaxSUuXCE5vUmCi_MaH) e arraste para ela os 3 prints de `Desktop\Formulario_Lupa`
   (`preview-critico.png`, `preview-alto.png`, `preview-baixo.png`; cópias em `docs/img/tela-preview-*-2026-10-21.png`).
2. Abra https://script.google.com → **Novo projeto** → apague o conteúdo → cole [criar_formulario.gs](criar_formulario.gs) → salve (Ctrl+S).
3. No topo, escolha a função `criarFormulario` e clique em **Executar**. Autorize o acesso (Formulários, Planilhas e Drive da sua conta; o aviso "app não verificado" é normal para script próprio: Avançado → Acessar).
4. Em **Registro de execução** aparecem 3 links: **para responder** (é esse que você envia), para editar e a planilha de respostas. Formulário e planilha ficam na mesma pasta.
5. Abra o link de edição e confira. Se aparecer "não publicado", clique em **Publicar**.

## Estrutura
| Página | Conteúdo | Para quê |
|---|---|---|
| 1 | Consentimento (18+; "não concordo" encerra) | Ética: participação voluntária e anônima (sem nome nem e-mail) |
| 2 | Perfil: idade, escolaridade, área de TI, frequência de links recebidos, já recebeu/clicou em golpe, conhecimento sobre golpes (1 a 5) | Descrever a amostra e cruzar com as respostas |
| 3 a 5 | Tela A (crítico), Tela B (alto), Tela C (baixo), sem dizer o nível: "este link é…" (seguro / arriscado / muito perigoso / não sei), "o que você faria?", "a tela deixa claro POR QUE…" (1 a 5), comentário | **Compreensão**: o nível percebido bate com o nível do Lupa? **Comportamento declarado** por nível de fricção |
| 6 | SUS, 10 itens (1 a 5) | Usabilidade percebida (Brooke, 1996) |
| 7 | "Usaria?" e comentários | Aceitação |

Prints usados (capturados em 21/10/2026 da versão atual, com Edge headless em 480 px de largura): crítico `login.pjacesso.ink` (80), alto `sdncontabil.com.br` (50), baixo `www.fatecid.com.br` (3).
Os nomes "Tela A/B/C" não revelam o nível, para medir se a própria tela comunica o risco.

## Como calcular o SUS (para o Capítulo III)
Por participante: itens ímpares contribuem (resposta − 1); itens pares contribuem (5 − resposta); soma × 2,5 = nota de 0 a 100. Reportar média, desvio-padrão e n.
Referência usual de leitura: 68 é a média relatada na literatura (conferir a fonte antes de citar). Posso fazer o cálculo e as tabelas a partir da planilha de respostas exportada em CSV.

## Limitações (declarar no TG)
- **Os participantes viram imagens das telas, não usaram o sistema.** O SUS foi aplicado como **percepção** de usabilidade a partir das telas, uma adaptação; não equivale a um teste de uso.
- Amostra por conveniência (pessoas próximas), pequena (meta: 10 a 20); não representa a população.
- Comportamento é **declarado** ("o que você faria"), não observado.
- Ordem das telas fixa (crítico → alto → baixo).
- A tradução dos itens do SUS é adaptação própria (trocou "este sistema" por "o Lupa").

## Ética e LGPD
Sem coleta de e-mail, nome ou dado identificável; consentimento na primeira pergunta; respostas usadas de forma agregada. As imagens mostram um site de phishing apenas como figura (não há link clicável).
