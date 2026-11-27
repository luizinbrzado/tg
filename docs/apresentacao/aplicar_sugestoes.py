"""Aplica as sugestões de sugestoes-apresentacao.md numa cópia do deck do TG Lupa.

Uso: python aplicar_sugestoes.py <original.pptx> <saida.pptx>
O original não é alterado. Decisões do autor (25/11/2026): arquitetura redesenhada, sem linha de IA no slide,
sem slides de reserva, card de precisão (60 de 61) no slide de resultados.
"""
import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

SRC, OUT = sys.argv[1], sys.argv[2]

RED = RGBColor(0xC0, 0x00, 0x00)
NAVY = RGBColor(0x00, 0x20, 0x60)
GRAY = RGBColor(0x40, 0x40, 0x40)
MUTED = RGBColor(0x59, 0x59, 0x59)
CARD = RGBColor(0xEE, 0xF1, 0xF7)
CARD_R = RGBColor(0xFB, 0xEA, 0xEA)
CARD_G = RGBColor(0xE6, 0xF4, 0xEA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x1E, 0x7B, 0x34)
AMBER = RGBColor(0xB3, 0x6B, 0x00)

prs = Presentation(SRC)
S = list(prs.slides)                      # S[0] = slide 1 do original
blank = [l for l in prs.slide_layouts if l.name == 'Em branco'][0]
base = S[2]                               # slide de conteúdo com o rodapé de logos


# ------------------------------------------------------------------ helpers (mesmos do build_slides.py)
def copy_footer(dst):
    for sh in base.shapes:
        if sh.name in ('Retângulo 7', 'Picture 11', 'Picture 14'):
            el = copy.deepcopy(sh._element)
            if sh.shape_type == 13:
                rid = sh._element.blipFill.blip.rEmbed
                part = base.part.related_part(rid)
                new_rid = dst.part.relate_to(part, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
                el.blipFill.blip.set(qn('r:embed'), new_rid)
            dst.shapes._spTree.append(el)


def new_slide(title):
    s = prs.slides.add_slide(blank)
    copy_footer(s)
    tb = s.shapes.add_textbox(Inches(0.5), Inches(1.12), Inches(9.0), Inches(0.6)); tb.name = 'Título'
    tf = tb.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = 0
    r = tf.paragraphs[0].add_run(); r.text = title
    r.font.size = Pt(24); r.font.bold = True; r.font.color.rgb = RED; r.font.name = 'Arial'
    return s


def set_bullet(p, char='•', indent=0.22):
    pPr = p._p.get_or_add_pPr()
    pPr.set('marL', str(int(Inches(indent)))); pPr.set('indent', str(int(-Inches(indent))))
    for t in ('a:buNone', 'a:buChar', 'a:buAutoNum'):
        for e in pPr.findall(qn(t)): pPr.remove(e)
    pPr.append(pPr.makeelement(qn('a:buFont'), {'typeface': 'Arial'}))
    pPr.append(pPr.makeelement(qn('a:buChar'), {'char': char}))


def text(s, x, y, w, h, paras, name='Texto', anchor=MSO_ANCHOR.TOP, margin=0.0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, pd in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for rd in (pd['runs'] if 'runs' in pd else [pd]):
            r = p.add_run(); r.text = rd['t']; r.font.name = 'Arial'
            r.font.size = Pt(rd.get('size', pd.get('size', 16)))
            r.font.bold = rd.get('bold', pd.get('bold', False))
            r.font.color.rgb = rd.get('color', pd.get('color', GRAY))
        if pd.get('bullet'): set_bullet(p)
        if pd.get('align') is not None: p.alignment = pd['align']
        p.space_after = Pt(pd.get('space', 6))
    return tb


def card(s, x, y, w, h, fill=CARD, name='Card', line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)); sh.name = name
    sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(1.5)
    sh.shadow.inherit = False; sh.text_frame.text = ''
    return sh


def circle_num(s, x, y, d, n, fill=RED, size=16):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d)); sh.name = f'Número {n}'
    sh.fill.solid(); sh.fill.fore_color.rgb = fill; sh.line.fill.background(); sh.shadow.inherit = False
    tf = sh.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(n); r.font.name = 'Arial'; r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = WHITE
    return sh


def arrow(s, x, y, w, h, name='Seta', fill=MUTED):
    sh = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h)); sh.name = name
    sh.fill.solid(); sh.fill.fore_color.rgb = fill; sh.line.fill.background(); sh.shadow.inherit = False
    return sh


def stat(s, x, y, w, h, big, label, color=RED, fill=CARD, name='Destaque', bigsize=28, labelsize=12):
    card(s, x, y, w, h, fill, name=name + ' (fundo)')
    text(s, x + 0.1, y + 0.06, w - 0.2, h * 0.42, [{'t': big, 'size': bigsize, 'bold': True, 'color': color}],
         name=name + ' (número)', anchor=MSO_ANCHOR.BOTTOM)
    text(s, x + 0.1, y + h * 0.47, w - 0.2, h * 0.5, [{'t': label, 'size': labelsize, 'color': GRAY}], name=name + ' (rótulo)')


def shape(s, name):
    for sh in s.shapes:
        if sh.name == name:
            return sh
    raise KeyError(f'{name!r} não encontrado')


def remove(s, *names):
    for n in names:
        el = shape(s, n)._element; el.getparent().remove(el)


def set_para(s, shape_name, idx, new_text):
    """Troca o texto do parágrafo idx mantendo a formatação do primeiro run."""
    p = shape(s, shape_name).text_frame.paragraphs[idx]
    p.runs[0].text = new_text
    for r in p.runs[1:]:
        r.text = ''


def set_cell(tbl_shape, row, col, new_text):
    c = tbl_shape.table.cell(row, col)
    p = c.text_frame.paragraphs[0]
    p.runs[0].text = new_text
    for r in p.runs[1:]:
        r.text = ''


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t


# ------------------------------------------------------------------ 1. Capa
notes(S[0], '(15 s; acumulado 0:15) Boa noite. Sou o Luiz Gustavo e vou apresentar o Lupa: um encurtador de links que, antes de redirecionar '
            'quem clica, analisa cada salto do link com seis fontes de segurança, pensado para os golpes brasileiros. Orientação do Prof. Marlon.')

# ------------------------------------------------------------------ 2. Estrutura
notes(S[1], '(3 s; acumulado 0:18) Não falar sobre o slide. Só: "Sigo a estrutura do trabalho." e avançar.')

# ------------------------------------------------------------------ 3. Contexto
set_para(S[2], 'Lacuna', 1, 'Encurtadores comerciais (Bitly, Rebrandly) verificam o link na criação, segundo a documentação pública.')
set_para(S[2], 'Lacuna', 2, 'Ferramentas que analisam cada salto (urlscan.io, CaptainDNS) são avulsas, e a detecção por palavras da URL '
                            'foi estudada sobretudo com dados em inglês.')
notes(S[2], '(40 s; acumulado 0:58) Em doze meses, 24 milhões de brasileiros caíram em golpes com Pix ou boleto falso, com prejuízo de 28,8 '
            'bilhões de reais, segundo a pesquisa Datafolha para o Fórum Brasileiro de Segurança Pública. Quase 30% desses golpes começam no '
            'WhatsApp. E o link encurtado esconde justamente o domínio, que é o principal sinal de alerta. Os encurtadores comerciais verificam '
            'o link quando ele é criado, as ferramentas que seguem cada salto são avulsas, e a detecção por palavras da URL foi estudada '
            'sobretudo em inglês. O trabalho parte dessa lacuna.')

# ------------------------------------------------------------------ 4. Problema
notes(S[3], '(25 s; acumulado 1:23) Três perguntas guiaram o trabalho. Primeira: dá para colocar a análise de cada salto dentro do próprio '
            'encurtador? Segunda: um vocabulário de golpe brasileiro melhora, de forma mensurável, a detecção de URLs maliciosas brasileiras? '
            'Terceira: como proteger no risco crítico sem depender de a pessoa ler o aviso, e só informar quando o risco é baixo?')

# ------------------------------------------------------------------ 5. Hipótese e objetivos
set_para(S[4], 'Objetivo 2', 1, 'Vocabulário PT-BR, 30 marcas e typosquatting, testado em experimento')
notes(S[4], '(20 s; acumulado 1:43) A hipótese mensurável era: o léxico brasileiro aumentaria a detecção das maliciosas brasileiras em pelo '
            'menos 8 pontos percentuais, com menos de 5% de falsos positivos. Os objetivos foram três: o sistema, o modelo de ameaças testado '
            'em experimento e um dataset público.')

# ------------------------------------------------------------------ 6. Conceitos-chave
set_para(S[5], 'Conceito 3', 1, 'Fontes divergem e têm ruído (Choo et al., 2023): por isso o Lupa agrega várias.')
notes(S[5], '(20 s; acumulado 2:03) Quatro conceitos sustentam o trabalho: a cadeia de redirecionamento, em que cada salto é um hop; o golpe '
            'brasileiro, com vocabulário próprio; a agregação de várias fontes, porque elas divergem entre si; e a fricção adaptativa, em que '
            'o obstáculo cresce com o risco.')

# ------------------------------------------------------------------ 8. Quadro (absorve o slide 7)
s = S[7]
shape(s, 'Título').text_frame.paragraphs[0].runs[0].text = 'Capítulo I – Trabalhos relacionados'
q = shape(s, 'Quadro comparativo')
q.top = Inches(2.55)
for row in q.table.rows:
    row.height = Inches(0.4)
f = shape(s, 'Fonte'); f.top = Inches(6.18)
card(s, 0.5, 1.8, 9.0, 0.62, fill=CARD, name='Acadêmicos (fundo)')
text(s, 0.68, 1.83, 8.7, 0.56, [{'runs': [
    {'t': 'Acadêmicos brasileiros mais próximos ', 'bold': True, 'color': NAVY},
    {'t': '(PhishKiller, Piracema, Phishing Guardian): classificadores, proxies ou bases de dados, não encurtadores.'}], 'size': 14}],
     anchor=MSO_ANCHOR.MIDDLE, name='Acadêmicos')
notes(s, '(35 s; acumulado 2:38) Na literatura, os trabalhos brasileiros mais próximos, como PhishKiller, Piracema e Phishing Guardian, são '
         'classificadores, proxies ou bases de dados, e não encurtadores. No mercado, o quadro mostra a lacuna: quem encurta não analisa cada '
         'salto, e quem analisa cada salto não encurta. Colar a URL no VirusTotal, por exemplo, é voluntário e olha um salto só. O Lupa junta '
         'as cinco colunas.')

# ------------------------------------------------------------------ 9. Natureza e padrões
set_para(S[8], 'Estatística', 2, 'Tudo em contêineres Docker: ambiente reprodutível.')
notes(S[8], '(25 s; acumulado 3:03) É uma pesquisa aplicada, porque gera produto, com delineamento experimental. A única variável manipulada '
            'é o léxico: ligado, a condição A, ou desligado, a condição B, sobre as mesmas URLs e as mesmas respostas das fontes. Usei '
            'intervalo de Wilson para as proporções, McNemar para os pares A e B e kappa de Cohen para a anotação.')

# ------------------------------------------------------------------ 10. Arquitetura (redesenhada)
s = S[9]
remove(s, 'Diagrama de arquitetura', 'Legenda')
etapas = [('Criador', 'envia a URL longa pelo dashboard (React)'),
          ('API Express', 'grava o link como "pendente" e enfileira a análise'),
          ('Fila', 'Redis 7 + BullMQ, em segundo plano'),
          ('Worker', 'segue até 15 hops (HTTP e meta refresh, sem JavaScript) e consulta 6 fontes em cada hop'),
          ('PostgreSQL 16', 'grava o score de cada hop (JSONB); o link fica com o pior hop')]
W, G = 1.62, 0.225
for i, (h, d) in enumerate(etapas):
    x = 0.5 + i * (W + G)
    card(s, x, 1.95, W, 2.55, fill=CARD_R if i == 3 else CARD, name=f'Etapa {i+1} (fundo)')
    circle_num(s, x + 0.12, 2.07, 0.46, i + 1, fill=RED if i == 3 else NAVY)
    text(s, x + 0.12, 2.62, W - 0.22, 1.85, [{'t': h, 'size': 15, 'bold': True, 'color': RED if i == 3 else NAVY, 'space': 4},
                                            {'t': d, 'size': 12}], name=f'Etapa {i+1}')
    if i < 4:
        arrow(s, x + W + 0.02, 3.1, G - 0.04, 0.26, name=f'Seta {i+1}')
card(s, 0.5, 4.7, 9.0, 1.05, fill=CARD_G, name='Visitante (fundo)')
circle_num(s, 0.68, 4.99, 0.46, 6, fill=GREEN)
text(s, 1.3, 4.74, 8.05, 0.97, [{'runs': [{'t': 'Visitante clica no link curto → ', 'bold': True, 'color': GREEN},
                                          {'t': 'página de preview lê o resultado e mostra a tela de fricção: bloqueio (crítico), espera de 5 s (alto) '
                                                'ou divulgação (baixo).'}], 'size': 14}], anchor=MSO_ANCHOR.MIDDLE, name='Visitante')
text(s, 0.5, 5.86, 9.0, 0.55, [{'t': 'Tudo em contêineres Docker (Docker Compose): banco, fila, API, worker, interface e pipeline de dados.',
                                'size': 12, 'color': MUTED, 'align': PP_ALIGN.CENTER, 'space': 2},
                               {'t': 'Fonte: Autor do trabalho (2026), adaptado da Figura 1 do TG.', 'size': 10, 'color': MUTED, 'align': PP_ALIGN.CENTER}],
     name='Legenda')
notes(s, '(25 s; acumulado 3:28) O criador envia a URL; a API grava o link como pendente e coloca a análise numa fila. Um worker segue a '
         'cadeia sem executar JavaScript, até 15 saltos, e consulta as seis fontes em cada um. Quem clica no link curto cai na página de '
         'preview, com a tela de fricção do nível de risco. Tudo roda em contêineres Docker.')

# ------------------------------------------------------------------ 11. Pontuação e piso (com o caso 48 → 80)
s = S[10]
remove(s, 'Piso (fundo)', 'Piso', 'Níveis (fundo)', 'Níveis')
card(s, 5.0, 1.9, 4.5, 2.95, fill=CARD_R, name='Piso (fundo)')
text(s, 5.2, 1.98, 4.1, 0.4, [{'t': 'Piso por evidência definitiva', 'size': 17, 'bold': True, 'color': RED}], name='Piso (título)')
card(s, 5.2, 2.45, 1.75, 1.0, fill=CARD_G, name='Antes (fundo)', line=GREEN)
text(s, 5.25, 2.47, 1.65, 0.96, [{'t': 'Soma: 48', 'size': 17, 'bold': True, 'color': GREEN, 'align': PP_ALIGN.CENTER, 'space': 0},
                                 {'t': 'risco baixo (segue)', 'size': 12, 'align': PP_ALIGN.CENTER}], anchor=MSO_ANCHOR.MIDDLE, name='Antes')
arrow(s, 7.02, 2.8, 0.36, 0.3, name='Seta piso', fill=RED)
card(s, 7.45, 2.45, 1.85, 1.0, fill=WHITE, name='Depois (fundo)', line=RED)
text(s, 7.5, 2.47, 1.75, 0.96, [{'t': 'Piso: 80', 'size': 17, 'bold': True, 'color': RED, 'align': PP_ALIGN.CENTER, 'space': 0},
                                {'t': 'crítico (bloqueio)', 'size': 12, 'align': PP_ALIGN.CENTER}], anchor=MSO_ANCHOR.MIDDLE, name='Depois')
text(s, 5.2, 3.55, 4.1, 1.25, [
    {'t': 'Phishing real (07/10): Safe Browsing 20, urlscan 20, VirusTotal 5, WHOIS 3 = 48.', 'size': 12, 'space': 4},
    {'t': 'Safe Browsing, PhishTank verificado ou URLhaus ativo → 80; urlscan "malicious" → 50.', 'size': 12, 'bold': True, 'color': RED}],
     name='Piso')
card(s, 5.0, 5.0, 4.5, 1.38, name='Níveis (fundo)')
text(s, 5.2, 5.06, 4.1, 1.3, [
    {'t': 'Nível do link = pior hop', 'size': 16, 'bold': True, 'color': NAVY, 'space': 3},
    {'runs': [{'t': 'Baixo ', 'bold': True, 'color': GREEN}, {'t': '< 50   '}, {'t': 'Alto ', 'bold': True, 'color': AMBER},
              {'t': '50 a 79   '}, {'t': 'Crítico ', 'bold': True, 'color': RED}, {'t': '≥ 80'}], 'size': 14, 'space': 3},
    {'t': 'Piso definido em 07/10, antes da coleta (14 a 17/10). Nenhum parâmetro mudou depois.', 'size': 11, 'color': MUTED}],
     name='Níveis')
notes(s, '(40 s; acumulado 4:08) Cada hop recebe a soma das seis fontes, com tetos fixos, limitada a 100. Nos testes, um phishing real e '
         'ativo saiu com 48 pontos, risco baixo, mesmo com Safe Browsing e urlscan no máximo: a soma tratava como indício o que é veredito. '
         'Por isso criei o piso: se uma lista curada acusa, o hop vai a 80, crítico. A regra foi definida em 7 de outubro, uma semana antes '
         'da coleta, e nenhum parâmetro mudou depois. O link fica com o pior hop: a cadeia vale o elo mais fraco.')

# ------------------------------------------------------------------ 14. Experimento e testes
set_para(S[13], 'Grupo 1', 2, 'hospedagem no Brasil, sem filtro por palavras (evita circularidade)')
notes(S[13], '(30 s; acumulado 4:38) Foram quatro grupos de 300 URLs. As maliciosas brasileiras foram escolhidas pelo país de hospedagem, e não '
             'pelas palavras da URL, para não favorecer o léxico. As benignas brasileiras incluem 71 páginas difíceis, de bancos e do governo, '
             'com caminhos como /pix e /boleto. A coleta foi de 14 a 17 de outubro, e o backend tem 102 testes automatizados, com 80% de cobertura.')

# ------------------------------------------------------------------ 15. Telas
notes(S[14], '(25 s; acumulado 5:03) Estas são as telas que o visitante vê antes de ser redirecionado. No crítico, o acesso é bloqueado, sem '
             'botão de seguir. No alto, o botão "Prosseguir mesmo assim" só aparece depois de cinco segundos. No baixo, a pessoa vê as '
             'informações e segue direto. Em qualquer nível dá para denunciar.')

# ------------------------------------------------------------------ NOVO: análise por hop na prática
hop = new_slide('Capítulo III – Análise por hop na prática')
cadeia = [('301', 'http://whatsapp.sebododisco.com.br/', '2'), ('301', 'https://whatsapp.sebododisco.com.br/', '2'),
          ('301', 'https://whatsapp.sebododisco.com/', '3'), ('301', 'http://wa.me/+55 12 9…', '2'),
          ('302', 'https://wa.me/+55 12 9…', '2'), ('200', 'https://api.whatsapp.com/send?phone=…', '0'),
          ('200', 'https://api.whatsapp.com/send?… (noscript)', '0')]
text(hop, 0.5, 1.82, 5.7, 0.35, [{'t': 'Cadeia real de 7 hops, cada um analisado pelas 6 fontes', 'size': 14, 'bold': True, 'color': NAVY}],
     name='Cadeia (título)')
for i, (code, url, pts) in enumerate(cadeia):
    y = 2.25 + i * 0.58
    pior = (i == 2)
    card(hop, 0.5, y, 5.7, 0.5, fill=CARD_G if pior else CARD, name=f'Hop {i+1} (fundo)')
    text(hop, 0.6, y + 0.04, 0.5, 0.42, [{'t': str(i + 1), 'size': 14, 'bold': True, 'color': NAVY}], anchor=MSO_ANCHOR.MIDDLE, name=f'Hop {i+1} nº')
    text(hop, 0.95, y + 0.04, 0.6, 0.42, [{'t': code, 'size': 12, 'bold': True, 'color': AMBER if code != '200' else GREEN}],
         anchor=MSO_ANCHOR.MIDDLE, name=f'Hop {i+1} código')
    text(hop, 1.55, y + 0.04, 3.7, 0.42, [{'t': url, 'size': 12}], anchor=MSO_ANCHOR.MIDDLE, name=f'Hop {i+1} URL')
    text(hop, 5.15, y + 0.04, 0.95, 0.42, [{'t': f'{pts}/100' + ('  pior' if pior else ''), 'size': 11, 'bold': pior, 'color': GREEN}],
         anchor=MSO_ANCHOR.MIDDLE, name=f'Hop {i+1} score')
card(hop, 6.45, 1.82, 3.05, 2.15, fill=CARD_R, name='Resultado (fundo)')
text(hop, 6.6, 1.9, 2.8, 2.0, [
    {'t': '3/100: risco baixo', 'size': 20, 'bold': True, 'color': RED, 'space': 4},
    {'t': 'URL listada em feed de phishing: nenhuma fonte acusou nenhum hop.', 'size': 13, 'space': 4},
    {'t': 'Falso negativo.', 'size': 13, 'bold': True, 'color': RED}], name='Resultado')
card(hop, 6.45, 4.12, 3.05, 2.2, fill=CARD, name='Denúncia (fundo)')
text(hop, 6.6, 4.2, 2.8, 2.05, [
    {'t': 'Denúncia em qualquer nível', 'size': 15, 'bold': True, 'color': NAVY, 'space': 4},
    {'t': 'Motivo e onde recebeu o link', 'bullet': True, 'size': 12, 'space': 2},
    {'t': 'Fila de revisão humana', 'bullet': True, 'size': 12, 'space': 2},
    {'t': 'Não altera o score (evita ataque de reputação)', 'bullet': True, 'size': 12}], name='Denúncia')
text(hop, 0.5, 6.32, 5.7, 0.2, [{'t': 'Fonte: Autor do trabalho (2026), Figura 12 do TG (telefone omitido).', 'size': 9, 'color': MUTED}], name='Fonte')
notes(hop, '(25 s; acumulado 5:28) Aqui, a análise por hop numa cadeia real de sete saltos: um link de feed de phishing que passa por três '
           'domínios e termina numa conversa do WhatsApp. Cada salto foi analisado, mas nenhuma fonte acusou: 3 pontos, um falso negativo. '
           'É para esse caso que a denúncia existe em qualquer nível; ela vai para revisão humana e não altera o score.')

# ------------------------------------------------------------------ 16. Resultados
s = S[15]
for n in ('FP', 'Detecção BR', 'Detecção intl', 'Ganho'):
    remove(s, f'{n} (fundo)', f'{n} (número)', f'{n} (rótulo)')
remove(s, 'Causa (título)', 'Causa')
W, G = 1.68, 0.15
cards = [('0,0%', 'falso positivo em benignas BR (0 de 276)', GREEN, 'FP'),
         ('7,7%', 'detecção de maliciosas BR (14 de 181 analisáveis)', RED, 'Detecção BR'),
         ('21,1%', 'detecção de maliciosas internacionais (46 de 218)', NAVY, 'Detecção intl'),
         ('0,0 pp', 'ganho do léxico (meta: 8 pp; McNemar p = 1,0)', RED, 'Ganho'),
         ('60 de 61', 'URLs marcadas como risco vinham dos grupos maliciosos', GREEN, 'Precisão')]
for i, (big, lab, col, nm) in enumerate(cards):
    stat(s, 0.5 + i * (W + G), 1.85, W, 1.75, big, lab, color=col, name=nm, bigsize=26 if nm == 'Precisão' else 28, labelsize=12)
text(s, 0.5, 3.72, 9.0, 0.4, [{'t': 'Por que o léxico não ajudou?', 'size': 17, 'bold': True, 'color': NAVY}], name='Causa (título)')
text(s, 0.5, 4.12, 9.0, 1.95, [
    {'t': 'Na amostra, muitas maliciosas brasileiras são sites legítimos invadidos: a URL não traz vocabulário de golpe.', 'bullet': True, 'size': 14, 'space': 4},
    {'t': 'Só 51% das maliciosas hospedadas no Brasil estavam em português (59 de 116).', 'bullet': True, 'size': 14, 'space': 4},
    {'t': 'As 14 detecções brasileiras vieram dos pisos (Safe Browsing e urlscan.io), nos quais o léxico não influi.', 'bullet': True, 'size': 14, 'space': 4},
    {'t': 'Explicação provável (não testada): o sinal brasileiro está no conteúdo da página, e não no texto da URL.', 'bullet': True,
     'size': 14, 'bold': True, 'color': RED}], name='Causa')
text(s, 0.5, 6.12, 9.0, 0.3, [{'t': 'Analisáveis: URLs que responderam (884 de 1.200); as demais estavam fora do ar. Fonte: Autor do trabalho (2026), Tabela 4 do TG.',
                               'size': 10, 'color': MUTED}], name='Nota')
notes(s, '(50 s; acumulado 6:18) Agora os resultados. Nas benignas brasileiras, zero falso positivo em 276 analisadas; e das 61 URLs que o Lupa '
         'marcou como risco, 60 vinham dos grupos maliciosos. Quando acusa, acerta. Mas a detecção foi baixa: 7,7% das maliciosas brasileiras, '
         'contra 21% das internacionais, o que reforça a motivação: as fontes globais cobrem pouco o golpe brasileiro. E o léxico não mudou '
         'nenhuma classificação: ganho zero, McNemar p igual a 1. A hipótese não se confirmou. A explicação provável é que muitas dessas URLs '
         'são sites legítimos invadidos, sem palavra de golpe na URL; só metade estava em português. O sinal deve estar no conteúdo da página.')

# ------------------------------------------------------------------ 17. Metas
s = S[16]
m = shape(s, 'Metas')
set_cell(m, 8, 2, '83 a 89 s (mediana 13 a 33 s)')
set_para(s, 'Nota', 0, 'P95: 95% das URLs foram analisadas em até esse tempo. Cobertura parcial: o VirusTotal ficou indisponível em 24% dos '
                       'hops. Fonte: Autor do trabalho (2026), Tabela 5 do TG.')
notes(s, '(30 s; acumulado 6:48) Frente às metas do projeto: atingi falsos positivos, marcas mapeadas e kappa. Não atingi o ganho do léxico, '
         'os falsos negativos, a acurácia e o tempo. A acurácia de 61,5% esconde dois comportamentos: 99,8% nas benignas e 15% nas maliciosas. '
         'O tempo vem dos limites das APIs gratuitas: metade das URLs saiu em até 13 a 33 segundos, mas o P95 ficou perto de 85.')

# ------------------------------------------------------------------ 18. Usuários e anotação
notes(S[17], '(25 s; acumulado 7:13) Nove pessoas fora da área de TI viram as três telas sem saber o nível. Ninguém seguiria nas telas crítica '
             'e alta, todos seguiriam na baixa, e o SUS foi 85,8. É um piloto, por imagens. Na anotação, dois anotadores classificaram 120 URLs '
             'às cegas, com kappa de 0,88.')

# ------------------------------------------------------------------ NOVO: limitações
lim = new_slide('Capítulo III – Limitações e ameaças à validade')
itens = [('Decaimento', '40% das maliciosas BR e 27% das internacionais já estavam fora do ar na avaliação.'),
         ('Ruído nos rótulos', 'Os feeds trazem URLs legítimas marcadas como phishing; os casos conhecidos foram sinalizados no dataset, sem alterar o rótulo.'),
         ('VirusTotal em 24% dos hops', 'Indisponível por defeito com URLs novas e por cota. Pior caso (+25 pontos em todos esses hops): nenhuma classificação muda.'),
         ('Execução única', 'Coleta de 14 a 17/10; as fontes externas mudam com o tempo. Pesos definidos a priori, sem calibração depois dos dados.')]
for i, (h, d) in enumerate(itens):
    x = 0.5 + (i % 2) * 4.6; y = 1.9 + (i // 2) * 2.1
    card(lim, x, y, 4.4, 1.9, fill=CARD_R if i == 2 else CARD, name=f'Limitação {i+1} (fundo)')
    text(lim, x + 0.2, y + 0.12, 4.0, 1.7, [{'t': h, 'size': 17, 'bold': True, 'color': RED if i == 2 else NAVY, 'space': 6},
                                           {'t': d, 'size': 14}], name=f'Limitação {i+1}')
text(lim, 0.5, 6.1, 9.0, 0.3, [{'t': 'Demais limitações (WHOIS de .br, usuários por imagens, ética e LGPD): TG, seção 3.3. Fonte: Autor do trabalho (2026).',
                                'size': 11, 'color': MUTED}],
     name='Nota')
notes(lim, '(25 s; acumulado 7:38) As principais limitações: 40% das maliciosas brasileiras já estavam fora do ar; os feeds têm rótulos com '
           'ruído, que sinalizei no dataset; o VirusTotal ficou indisponível em 24% dos hops, mas, no pior caso, nenhuma classificação mudaria; '
           'e a execução foi única, porque as fontes mudam com o tempo.')

# ------------------------------------------------------------------ 19. Considerações finais
set_para(S[18], 'Resposta 2', 1, 'Sem ganho aplicado só à URL: hipótese não confirmada. O sinal está provavelmente no conteúdo.')
notes(S[18], '(45 s; acumulado 8:23) Respondendo às três perguntas. Primeira: sim, a análise por hop pode ser nativa do encurtador; o custo é '
             'o tempo das APIs gratuitas. Segunda: aplicado só à URL, o léxico não trouxe ganho, e a hipótese não se confirmou; o próximo passo '
             'é analisar o conteúdo da página. Terceira: a fricção em três níveis funcionou no piloto, e o piso garante o bloqueio quando uma '
             'lista confiável acusa. Em resumo: o Lupa quase não erra quando acusa, mas detecta pouco do golpe brasileiro recente. Faltam dados '
             'e sinais nacionais, e o Lupa-BR Dataset, público com DOI, é uma contribuição nessa direção.')

# ------------------------------------------------------------------ 20. Referências
s = S[19]
remove(s, 'Referências')
refs = ['BARROS, J. C. G. et al. Piracema: a phishing snapshot database for building dataset features. Scientific Reports, v. 12, 2022.',
        'CHOO, E. et al. A large scale study and classification of VirusTotal reports on phishing and malware URLs. Proc. ACM Meas. Anal. Comput. Syst., v. 7, n. 3, 2023.',
        'FÓRUM BRASILEIRO DE SEGURANÇA PÚBLICA. Pesquisa de vitimização e percepção sobre violência e segurança pública 2025. FBSP, 2025.',
        'GIL, A. C. Como elaborar projetos de pesquisa. 4. ed. São Paulo: Atlas, 2002.',
        'GUARIZI, B.; MASCARENHAS, D. M.; MORAES, I. M. Phishing Guardian: detecção de sites de phishing com machine learning. SBSeg 2025, SBC, 2025.',
        'LAIN, D. et al. URL inspection tasks: helping users detect phishing links in emails. USENIX Security Symposium, 2025.',
        'LANDIS, J. R.; KOCH, G. G. The measurement of observer agreement for categorical data. Biometrics, v. 33, n. 1, 1977.',
        'LE POCHAT, V. et al. Tranco: a research-oriented top sites ranking hardened against manipulation. NDSS 2019, Internet Society, 2019.',
        'LEWIS, J. R.; SAURO, J. Item benchmarks for the System Usability Scale. Journal of Usability Studies, v. 13, n. 3, 2018.',
        'MAGGI, F. et al. Two years of short URLs internet measurement: security threats and countermeasures. WWW ’13, ACM, 2013.',
        'NEVES, L. G. T. Lupa-BR Dataset. Versão 1.0.0. Zenodo, 2026. DOI: 10.5281/zenodo.23650677.',
        'SAKA, T. et al. Judging phishing under uncertainty: how do users handle inaccurate automated advice? CHI 2025, ACM, 2025.',
        'SILVERGUARD; SOS GOLPE. Estudo Golpes com Pix 2025. 3. ed. Silverguard, 2025.',
        'SOUZA, C. H. M. et al. PhishKiller. Anais Estendidos do XIX SBSeg, SBC, 2019.',
        'THALER, R. H.; SUNSTEIN, C. R. Nudge. New Haven: Yale University Press, 2008.']
text(s, 0.5, 1.78, 9.0, 4.65, [{'t': r, 'size': 10, 'color': GRAY, 'space': 3} for r in refs], name='Referências')
notes(s, '(3 s; acumulado 8:26) As referências completas estão no trabalho.')

# ------------------------------------------------------------------ 21. Obrigado
s = S[20]
text(s, 0.5, 5.62, 9.0, 0.7, [
    {'t': 'Código: github.com/luizinbrzado/tg', 'size': 14, 'color': NAVY, 'align': PP_ALIGN.CENTER, 'space': 2},
    {'t': 'Lupa-BR Dataset: doi.org/10.5281/zenodo.23650677', 'size': 14, 'color': NAVY, 'align': PP_ALIGN.CENTER}], name='Links')
notes(s, '(4 s; acumulado 8:30) Obrigado. Fico à disposição para as perguntas.')

# ------------------------------------------------------------------ fontes padronizadas (correções finais do orientador, 27/11)
FONTE = {'size': 10, 'color': MUTED}
set_para(S[7], 'Fonte', 0, 'Fonte: Autor do trabalho (2026), Quadro 2 do TG (ferramentas comerciais e de auditoria).')
text(S[10], 0.5, 6.0, 4.2, 0.3, [dict(t='Fonte: Autor do trabalho (2026), Tabelas 1 e 2 do TG.', **FONTE)], name='Fonte')
text(S[13], 0.5, 6.05, 5.85, 0.3, [dict(t='Fonte: Autor do trabalho (2026), Tabela 3 do TG.', **FONTE)], name='Fonte')
text(S[14], 0.5, 6.3, 9.0, 0.2, [dict(t='Fonte: Autor do trabalho (2026), Figuras 9 a 11 do TG.', size=9, color=MUTED)], name='Fonte')
text(S[17], 0.5, 6.22, 9.0, 0.25, [dict(t='Fonte: Autor do trabalho (2026), Tabelas 7 e 8 do TG.', **FONTE)], name='Fonte')

# ------------------------------------------------------------------ falas em linguagem de TI do dia a dia (27/11; substituem as anteriores)
FALAS = [
    (S[0], 'Boa noite. Eu sou o Luiz Gustavo e vou apresentar o Lupa: um encurtador de link que, antes de mandar a pessoa pro destino, '
           'analisa cada salto do link em seis fontes de segurança, pensando nos golpes daqui. Orientação do Prof. Marlon.'),
    (S[1], '"Vou seguir a estrutura do trabalho." E já passa.'),
    (S[2], 'Pra dar contexto: em doze meses, 24 milhões de brasileiros caíram em golpe de Pix ou boleto falso, com prejuízo de 28,8 bilhões, '
           'segundo o Datafolha pro Fórum Brasileiro de Segurança Pública. Quase 30% desses golpes começam no WhatsApp. E o link encurtado '
           'esconde o domínio, que é o que a pessoa olharia pra desconfiar. Os encurtadores comerciais checam o link quando ele é criado, as '
           'ferramentas que seguem os redirecionamentos são avulsas, e a detecção pelas palavras da URL foi estudada quase sempre em inglês. '
           'A ideia saiu daí.'),
    (S[3], 'Parti de três perguntas. Dá pra colocar a análise de cada salto dentro do próprio encurtador, e não numa ferramenta à parte? Um '
           'vocabulário de golpe brasileiro melhora a detecção de um jeito que dê pra medir? E como bloquear o que é crítico sem depender da '
           'pessoa ler o aviso, e só informar quando o risco é baixo?'),
    (S[4], 'A hipótese, em número: ligando o léxico brasileiro, a detecção das maliciosas brasileiras sobe pelo menos 8 pontos percentuais, com '
           'menos de 5% de falso positivo. E os objetivos foram três: o sistema, o modelo de ameaças testado num experimento e um dataset aberto.'),
    (S[5], 'Quatro conceitos seguram o trabalho: a cadeia de redirecionamento, em que cada salto é um hop; o golpe brasileiro, que tem '
           'vocabulário próprio; a agregação de várias fontes, porque cada uma erra de um jeito; e a fricção adaptativa, que é aumentar o '
           'obstáculo conforme o risco.'),
    (S[7], 'Na literatura, os trabalhos brasileiros mais próximos, como o PhishKiller, o Piracema e o Phishing Guardian, são classificador, '
           'proxy ou base de dados; nenhum é encurtador. No mercado, o quadro mostra o buraco: quem encurta não analisa cada salto, e quem '
           'analisa cada salto não encurta. Colar a URL no VirusTotal, por exemplo, é opcional e olha um salto só. O Lupa é o único com as '
           'cinco colunas.'),
    (S[8], 'Quanto ao método: é pesquisa aplicada, porque gera produto, com delineamento experimental. Só uma variável muda: o léxico ligado, '
           'que é a condição A, ou desligado, a condição B, em cima das mesmas URLs e das mesmas respostas das fontes. Na estatística usei '
           'intervalo de Wilson, McNemar pra comparar A com B e kappa de Cohen na anotação.'),
    (S[9], 'A arquitetura: o criador manda a URL, a API grava o link como pendente e joga a análise numa fila no Redis. Um worker pega o job, '
           'segue a cadeia sem executar JavaScript, até 15 saltos, e consulta as seis fontes em cada um. Quem clica no link curto cai na '
           'preview, com a tela do nível de risco. Tudo em Docker.'),
    (S[10], 'Cada hop ganha uma nota: a soma das seis fontes, cada uma com teto, limitada a 100. Testando com um phishing real, o link saiu '
            'com 48, risco baixo, mesmo com Safe Browsing e urlscan no máximo: a soma tratava veredito como indício. Aí criei o piso: se uma '
            'lista confiável acusa, o hop vai pra 80, crítico. Isso foi em 7 de outubro, uma semana antes do experimento, e não mexi em '
            'parâmetro nenhum depois. E o link fica com a nota do pior hop: a corrente arrebenta no elo mais fraco.'),
    (S[13], 'No experimento foram quatro grupos de 300 URLs. As maliciosas brasileiras eu escolhi pelo país onde estão hospedadas, e não '
            'pelas palavras da URL, senão eu ia favorecer o próprio léxico. Nas benignas brasileiras coloquei 71 páginas difíceis, de banco e '
            'de governo, com caminho tipo /pix e /boleto. Rodei de 14 a 17 de outubro. E o backend tem 102 testes automatizados, com 80% de '
            'cobertura.'),
    (S[14], 'Essas são as telas que quem clica vê antes de ir pro destino. No crítico, bloqueia, sem botão pra seguir. No alto, o botão '
            '"Prosseguir mesmo assim" só aparece depois de cinco segundos. No baixo, mostra as informações e a pessoa segue normal. E em '
            'qualquer nível dá pra denunciar o link.'),
    (hop, 'Aqui é a análise por hop num caso real: um link de feed de phishing que passa por sete saltos e termina numa conversa de '
          'WhatsApp. Todos os saltos foram analisados e nenhuma fonte acusou: 3 pontos, falso negativo. É pra isso que existe a denúncia em '
          'qualquer nível; ela vai pra revisão humana e não mexe na nota.'),
    (S[15], 'Agora o resultado. Nas benignas brasileiras, zero falso positivo em 276. E das 61 URLs que o Lupa marcou como risco, 60 eram '
            'dos grupos maliciosos: quando acusa, acerta. O problema é que acusa pouco: pegou 7,7% das maliciosas brasileiras e 21% das '
            'internacionais, o que confirma a motivação: as fontes globais conhecem pouco o golpe brasileiro. E o léxico não mudou nenhuma '
            'classificação: ganho zero, McNemar com p igual a 1. A hipótese não se confirmou. A explicação provável: muitas dessas URLs são '
            'sites legítimos invadidos, sem palavra de golpe na URL, e só metade tava em português. O sinal deve estar no conteúdo da página.'),
    (S[16], 'Batendo com as metas do projeto: atingi falso positivo, marcas mapeadas e kappa. Não atingi o ganho do léxico, os falsos '
            'negativos, a acurácia e o tempo. A acurácia de 61,5% mistura duas coisas: 99,8% de acerto nas benignas e 15% nas maliciosas. '
            'E o tempo vem dos limites das APIs gratuitas: metade das URLs saiu em até 13 a 33 segundos, mas o P95 ficou perto de 85.'),
    (S[17], 'Nove pessoas de fora da TI viram as três telas sem saber o nível de risco. Ninguém seguiria nas telas crítica e alta, todo mundo '
            'seguiria na baixa, e o SUS deu 85,8. É um piloto, com imagens das telas. Na anotação, dois anotadores classificaram 120 URLs sem '
            'ver o rótulo, com kappa de 0,88.'),
    (lim, 'As principais limitações: 40% das maliciosas brasileiras já tinham caído quando eu rodei; os feeds têm rótulo errado, que eu '
          'marquei no dataset; o VirusTotal ficou fora em 24% dos hops, por um bug e por cota, mas, no pior caso, nenhuma classificação '
          'mudaria; e foi uma execução só, porque as fontes mudam com o tempo.'),
    (S[18], 'Voltando às três perguntas. Primeira: sim, dá pra ter a análise por hop dentro do encurtador; o preço é o tempo das APIs '
            'gratuitas. Segunda: só na URL, o léxico não trouxe ganho e a hipótese não se confirmou; o próximo passo é olhar o conteúdo da '
            'página. Terceira: a fricção em três níveis funcionou no piloto, e o piso garante o bloqueio quando uma lista confiável acusa. '
            'Resumindo: quando o Lupa acusa, acerta, mas ele pega pouco do golpe brasileiro recente. Falta dado nacional, e o Lupa-BR Dataset, '
            'aberto e com DOI, é uma contribuição nisso.'),
    (S[19], 'As referências completas estão no trabalho.'),
    (S[20], 'Obrigado. Fico à disposição pras perguntas.'),
]
PPM = 135                                           # ritmo de fala calmo (palavras por minuto)
acum = 0
for sl, t in FALAS:
    seg = max(3, round(len(t.split()) / PPM * 60))
    acum += seg
    notes(sl, f'({seg} s; acumulado {acum // 60}:{acum % 60:02d}) {t}')

# ------------------------------------------------------------------ ordem final e remoções (slides 7, 12 e 13)
lst = prs.slides._sldIdLst
ids = list(lst)                       # 0..20 originais, 21 = hops, 22 = limitações
order = [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 13, 14, 21, 15, 16, 17, 22, 18, 19, 20]
for k in (6, 11, 12):
    prs.part.drop_rel(ids[k].get(qn('r:id')))
for el in ids:
    lst.remove(el)
for k in order:
    lst.append(ids[k])

# ------------------------------------------------------------------ números dos slides (menos a capa)
for n, sl in enumerate(prs.slides, start=1):
    if n == 1:
        continue
    text(sl, 9.2, 7.05, 0.6, 0.3, [{'t': str(n), 'size': 11, 'color': MUTED, 'align': PP_ALIGN.RIGHT}], name='Número do slide')

prs.save(OUT)
print('slides:', len(prs.slides))
