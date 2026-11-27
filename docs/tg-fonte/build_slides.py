"""Monta os slides da defesa do TG Lupa sobre o modelo da FATEC (modelo.pptx, convertido do .ppt)."""
import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
IMG = r'C:\Users\Louix\Documents\tg\docs\img'

RED = RGBColor(0xC0, 0x00, 0x00)
NAVY = RGBColor(0x00, 0x20, 0x60)
GRAY = RGBColor(0x40, 0x40, 0x40)
MUTED = RGBColor(0x59, 0x59, 0x59)
CARD = RGBColor(0xEE, 0xF1, 0xF7)   # azul bem claro (cards)
CARD_R = RGBColor(0xFB, 0xEA, 0xEA)  # vermelho bem claro (destaques)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x1E, 0x7B, 0x34)

prs = Presentation(SRC)
blank = [l for l in prs.slide_layouts if l.name == 'Em branco'][0]
base = prs.slides[2]          # slide de conteúdo do modelo (faixa de logos embaixo)
capa, fim = prs.slides[0], prs.slides[16]

# ---------------------------------------------------------------- helpers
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

def new_slide(title, notes):
    s = prs.slides.add_slide(blank)
    copy_footer(s)
    tb = s.shapes.add_textbox(Inches(0.5), Inches(1.12), Inches(9.0), Inches(0.6))
    tb.name = 'Título'
    tf = tb.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = 0
    r = tf.paragraphs[0].add_run(); r.text = title
    r.font.size = Pt(24); r.font.bold = True; r.font.color.rgb = RED; r.font.name = 'Arial'
    s.notes_slide.notes_text_frame.text = notes
    return s

def set_bullet(p, char='•', indent=0.22):
    pPr = p._p.get_or_add_pPr()
    pPr.set('marL', str(int(Inches(indent + 0.0))))
    pPr.set('indent', str(int(-Inches(indent))))
    for t in ('a:buNone', 'a:buChar', 'a:buAutoNum'):
        for e in pPr.findall(qn(t)): pPr.remove(e)
    bf = pPr.makeelement(qn('a:buFont'), {'typeface': 'Arial'}); pPr.append(bf)
    bc = pPr.makeelement(qn('a:buChar'), {'char': char}); pPr.append(bc)

def text(s, x, y, w, h, paras, name='Texto', anchor=MSO_ANCHOR.TOP, margin=0.0):
    """paras: lista de dicts {t, size, bold, color, bullet, align, space} ou de listas de runs."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, pd in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = pd['runs'] if 'runs' in pd else [pd]
        for rd in runs:
            r = p.add_run(); r.text = rd['t']; r.font.name = 'Arial'
            r.font.size = Pt(rd.get('size', pd.get('size', 16)))
            r.font.bold = rd.get('bold', pd.get('bold', False))
            r.font.italic = rd.get('italic', False)
            r.font.color.rgb = rd.get('color', pd.get('color', GRAY))
        if pd.get('bullet'): set_bullet(p)
        if pd.get('align'): p.alignment = pd['align']
        p.space_after = Pt(pd.get('space', 6))
    return tb

def card(s, x, y, w, h, fill=CARD, name='Card'):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    sh.adjustments[0] = 0.08
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.line.fill.background(); sh.shadow.inherit = False
    sh.text_frame.text = ''
    return sh

def circle_num(s, x, y, d, n, fill=RED):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.name = f'Número {n}'
    sh.fill.solid(); sh.fill.fore_color.rgb = fill; sh.line.fill.background(); sh.shadow.inherit = False
    tf = sh.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(n); r.font.name = 'Arial'; r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = WHITE
    return sh

def picture(s, path, x, y, w, h, name):
    im = Image.open(path); ar = im.size[0] / im.size[1]
    if w / h > ar:
        pw, ph = h * ar, h
    else:
        pw, ph = w, w / ar
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    pic = s.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph)); pic.name = name
    return pic

def table(s, x, y, w, rows, colw, size=13, name='Tabela', header_fill=NAVY, rowh=0.36, styles=None):
    nr, nc = len(rows), len(rows[0])
    gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr)); gt.name = name
    t = gt.table
    tblPr = t._tbl.tblPr
    for k in ('firstRow', 'bandRow'): tblPr.set(k, '0')
    sid = tblPr.find(qn('a:tableStyleId'))
    if sid is not None: sid.text = '{5940675A-B579-460E-94D1-54222C63F5DA}'  # "No Style, Table Grid"
    for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            c = t.cell(i, j); c.text = ''
            c.margin_left = c.margin_right = Inches(0.06); c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            r = p.add_run(); r.text = val; r.font.size = Pt(size); r.font.name = 'Arial'
            st = (styles or {}).get((i, j), {})
            if i == 0:
                c.fill.solid(); c.fill.fore_color.rgb = header_fill
                r.font.bold = True; r.font.color.rgb = WHITE
            else:
                c.fill.solid(); c.fill.fore_color.rgb = st.get('fill', WHITE if i % 2 else CARD)
                r.font.color.rgb = st.get('color', GRAY); r.font.bold = st.get('bold', False)
            if j > 0: p.alignment = PP_ALIGN.CENTER
    return gt

def stat(s, x, y, w, h, big, label, color=RED, fill=CARD, name='Destaque', bigsize=36):
    card(s, x, y, w, h, fill, name=name + ' (fundo)')
    text(s, x + 0.12, y + 0.08, w - 0.24, h * 0.5, [{'t': big, 'size': bigsize, 'bold': True, 'color': color, 'align': PP_ALIGN.LEFT}],
         name=name + ' (número)', anchor=MSO_ANCHOR.BOTTOM)
    text(s, x + 0.12, y + h * 0.55, w - 0.24, h * 0.43, [{'t': label, 'size': 13, 'color': GRAY}], name=name + ' (rótulo)')

# ---------------------------------------------------------------- capa e encerramento
def fill_paragraphs(shape, mapping):
    for p in shape.text_frame.paragraphs:
        full = ''.join(r.text for r in p.runs).strip()
        if full in mapping and p.runs:
            p.runs[0].text = mapping[full]
            for r in p.runs[1:]: r.text = ''

for sh in capa.shapes:
    if sh.has_text_frame:
        fill_paragraphs(sh, {
            'Título': 'Lupa: encurtador de URLs com análise multifatorial de segurança por hop e modelo de ameaças adaptado ao ecossistema brasileiro de fraude digital',
            'Aluno:': 'Aluno: Luiz Gustavo Trindade Neves',
            'Orientador:': 'Orientador: Prof. Marlon Palata Fanger Rodrigues',
            'Mês/ano': 'Novembro/2026'})
        for p in sh.text_frame.paragraphs:
            if p.runs and p.runs[0].text.startswith('Lupa:'):
                p.runs[0].font.size = Pt(22)
capa.notes_slide.notes_text_frame.text = ('(15 s) Boa noite. Meu nome é Luiz Gustavo, e vou apresentar o Lupa, um encurtador de URLs que analisa a segurança '
                                          'de cada salto do link antes de redirecionar quem clica, com um modelo de ameaças voltado aos golpes brasileiros. Orientação do Prof. Marlon.')
for sh in fim.shapes:
    if sh.has_text_frame:
        fill_paragraphs(sh, {'Seu nome': 'Luiz Gustavo Trindade Neves', 'Seu e-mail': 'luiztrineves@gmail.com', 'Ano': '2026'})
        if sh.name == 'Retângulo 5':
            sh.left, sh.width = Inches(1.5), Inches(7.0)
fim.notes_slide.notes_text_frame.text = '(5 s) Obrigado. Fico à disposição para as perguntas da banca.'

# ---------------------------------------------------------------- 2. Estrutura
s = new_slide('Estrutura', '(15 s) A apresentação segue a estrutura do trabalho: introdução, fundamentação, metodologia, resultados e considerações finais.')
itens = ['Introdução', 'Capítulo I – Fundamentação teórica', 'Capítulo II – Metodologia',
         'Capítulo III – Apresentação e análise dos resultados', 'Considerações finais', 'Referências']
for i, it in enumerate(itens):
    y = 1.95 + i * 0.7
    circle_num(s, 1.0, y, 0.48, i + 1, fill=RED if i % 2 == 0 else NAVY)
    text(s, 1.7, y - 0.02, 7.5, 0.52, [{'t': it, 'size': 20, 'bold': True, 'color': NAVY}], anchor=MSO_ANCHOR.MIDDLE, name=f'Item {i+1}')

# ---------------------------------------------------------------- 3. Contexto
s = new_slide('Introdução: contexto e relevância',
              '(50 s) Golpes com Pix e boleto falso atingiram 24 milhões de brasileiros em um ano, com prejuízo de 28,8 bilhões de reais, segundo a pesquisa '
              'Datafolha para o Fórum Brasileiro de Segurança Pública. Quase 30% desses golpes começam no WhatsApp, e o link encurtado é um vetor eficaz '
              'porque esconde o domínio real. Os encurtadores comerciais só verificam o link quando ele é criado, as ferramentas que analisam cada salto são '
              'avulsas, e a detecção por palavras da URL foi estudada com dados em inglês. A ideia do trabalho surgiu dessa lacuna.')
stat(s, 0.5, 1.9, 2.85, 1.45, '24 milhões', 'de vítimas de golpes com Pix ou boleto falso em 12 meses', name='Vítimas')
stat(s, 3.575, 1.9, 2.85, 1.45, 'R$ 28,8 bi', 'de prejuízo estimado no mesmo período', name='Prejuízo')
stat(s, 6.65, 1.9, 2.85, 1.45, '29,6%', 'dos golpes começam no WhatsApp', color=NAVY, name='WhatsApp')
text(s, 0.5, 3.5, 9.0, 0.3, [{'t': 'Fontes: Fórum Brasileiro de Segurança Pública (2025); Silverguard e SOS Golpe (2025)', 'size': 11, 'color': MUTED}], name='Fonte')
text(s, 0.5, 3.95, 9.0, 2.45, [
    {'t': 'O link encurtado esconde o domínio real, que é o principal sinal de alerta para quem recebe a mensagem.', 'bullet': True, 'size': 17},
    {'t': 'Encurtadores comerciais (Bitly, Rebrandly) só verificam o link no momento em que ele é criado.', 'bullet': True, 'size': 17},
    {'t': 'Ferramentas que analisam cada salto (urlscan.io, CaptainDNS) são avulsas, e a detecção por palavras da URL foi estudada com dados em inglês.', 'bullet': True, 'size': 17},
], name='Lacuna')

# ---------------------------------------------------------------- 4. Problema
s = new_slide('Introdução: problema de pesquisa',
              '(40 s) Três perguntas guiaram o trabalho. Primeiro, se dá para colocar a análise de cada salto dentro do próprio encurtador. Segundo, se um '
              'vocabulário de golpe brasileiro melhora a detecção de URLs maliciosas brasileiras de forma mensurável. Terceiro, como responder ao risco '
              'protegendo o usuário no caso crítico sem depender de ele ler o aviso, e só informando quando o risco é baixo.')
qs = ['Como integrar a análise multifatorial de segurança por hop nativamente em um encurtador de URLs, e não como ferramenta externa?',
      'Um vocabulário de risco calibrado para golpes brasileiros gera ganho mensurável na detecção de URLs maliciosas brasileiras?',
      'Como responder ao risco de forma adaptativa: proteção automática no risco crítico e transparência no risco baixo?']
for i, q in enumerate(qs):
    y = 1.95 + i * 1.47
    card(s, 0.5, y, 9.0, 1.27, name=f'Questão {i+1} (fundo)')
    circle_num(s, 0.72, y + 0.37, 0.52, i + 1)
    text(s, 1.45, y + 0.08, 7.85, 1.1, [{'t': q, 'size': 17, 'color': NAVY}], anchor=MSO_ANCHOR.MIDDLE, name=f'Questão {i+1}')

# ---------------------------------------------------------------- 5. Hipótese e objetivos
s = new_slide('Introdução: hipótese e objetivos',
              '(45 s) A hipótese era que o léxico brasileiro aumentaria a detecção das maliciosas brasileiras em pelo menos 8 pontos percentuais, mantendo '
              'os falsos positivos abaixo de 5%. Os objetivos foram três: o sistema com seis fontes e fricção adaptativa, o modelo de ameaças brasileiro '
              'testado em experimento e o dataset público com DOI.')
card(s, 0.5, 1.9, 9.0, 1.35, fill=CARD_R, name='Hipótese (fundo)')
text(s, 0.72, 1.98, 8.6, 1.2, [
    {'t': 'Hipótese', 'size': 18, 'bold': True, 'color': RED, 'space': 4},
    {'runs': [{'t': 'O léxico brasileiro aumenta a detecção de URLs maliciosas brasileiras em '}, {'t': 'pelo menos 8 pontos percentuais', 'bold': True},
              {'t': ', com falsos positivos em benignas brasileiras '}, {'t': 'abaixo de 5%', 'bold': True}, {'t': '.'}], 'size': 16, 'color': GRAY},
], name='Hipótese')
objs = [('Sistema', 'Encurtador com análise por hop em seis fontes e fricção adaptativa ao risco'),
        ('Modelo de ameaças', 'Vocabulário PT-BR, 30 marcas e typosquatting, validado em experimento'),
        ('Lupa-BR Dataset', '1.200 URLs anotadas, públicas com DOI e licença CC BY 4.0')]
for i, (h, d) in enumerate(objs):
    x = 0.5 + i * 3.075
    card(s, x, 3.5, 2.85, 2.8, name=f'Objetivo {i+1} (fundo)')
    circle_num(s, x + 0.2, 3.7, 0.5, i + 1, fill=NAVY)
    text(s, x + 0.2, 4.35, 2.45, 1.9, [{'t': h, 'size': 17, 'bold': True, 'color': NAVY, 'space': 6}, {'t': d, 'size': 15}], name=f'Objetivo {i+1}')

# ---------------------------------------------------------------- 6. Conceitos-chave
s = new_slide('Capítulo I – Conceitos-chave',
              '(40 s) Quatro conceitos sustentam o trabalho: a cadeia de redirecionamento, em que cada salto é um hop; o phishing no contexto brasileiro, '
              'com golpes de Pix, falsa central e gov.br falso; a threat intelligence agregada, porque as fontes divergem entre si, como mostraram Choo e '
              'colegas em 1,5 bilhão de URLs; e a fricção adaptativa, em que o obstáculo cresce com o risco.')
cs = [('Cadeia de redirecionamento', 'Um clique pode passar por vários saltos (hops) até o destino; golpes encadeiam encurtadores para esconder o final.'),
      ('Phishing no Brasil', 'Pix, falsa central, gov.br e Correios falsos, com vocabulário próprio ("regularizar", "taxa", "resgate").'),
      ('Threat intelligence agregada', 'Fontes divergem e têm ruído (Choo et al., 2023): combinar várias é mais confiável.'),
      ('Fricção adaptativa', 'O obstáculo cresce com o risco (Thaler e Sunstein, 2008; Saka et al., 2025; Lain et al., 2025).')]
for i, (h, d) in enumerate(cs):
    x = 0.5 + (i % 2) * 4.6; y = 1.9 + (i // 2) * 2.25
    card(s, x, y, 4.4, 2.05, name=f'Conceito {i+1} (fundo)')
    text(s, x + 0.2, y + 0.15, 4.0, 1.8, [{'t': h, 'size': 17, 'bold': True, 'color': NAVY, 'space': 6}, {'t': d, 'size': 15}], name=f'Conceito {i+1}')

# ---------------------------------------------------------------- 7. Trabalhos relacionados
s = new_slide('Capítulo I – Trabalhos relacionados',
              '(40 s) Na literatura há três frentes: classificadores de phishing por aprendizado de máquina, bases de dados de phishing e estudos sobre '
              'encurtadores. Os trabalhos brasileiros mais próximos, como PhishKiller, Piracema e Phishing Guardian, são classificadores, proxies ou bases, '
              'e não encurtadores. No mercado, quem encurta não analisa cada salto, e quem analisa cada salto não encurta.')
text(s, 0.5, 1.85, 4.4, 0.4, [{'t': 'Acadêmicos', 'size': 18, 'bold': True, 'color': NAVY}], name='Acadêmicos (título)')
text(s, 0.5, 2.3, 4.4, 4.0, [
    {'runs': [{'t': 'Maggi et al. (2013): ', 'bold': True}, {'t': '622 encurtadores; contramedidas ineficazes'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Souza et al. (2019), PhishKiller: ', 'bold': True}, {'t': 'proxy com deep learning'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Barros et al. (2022), Piracema: ', 'bold': True}, {'t': 'base com 942 mil snapshots de phishing'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Gochhait et al. (2024): ', 'bold': True}, {'t': 'encurtador seguro, sem análise por hop'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Guarizi et al. (2025), Phishing Guardian: ', 'bold': True}, {'t': 'ML e extensão de navegador'}], 'bullet': True, 'size': 14},
], name='Acadêmicos')
text(s, 5.1, 1.85, 4.4, 0.4, [{'t': 'Comerciais e de auditoria', 'size': 18, 'bold': True, 'color': NAVY}], name='Comerciais (título)')
text(s, 5.1, 2.3, 4.4, 4.0, [
    {'runs': [{'t': 'Bitly e Rebrandly: ', 'bold': True}, {'t': 'verificam o link só na criação'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'CaptainDNS e urlscan.io: ', 'bold': True}, {'t': 'analisam a cadeia, mas não encurtam'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Encurtadores brasileiros: ', 'bold': True}, {'t': 'segurança restrita a HTTPS'}], 'bullet': True, 'size': 14},
    {'runs': [{'t': 'Cloudflare: ', 'bold': True}, {'t': 'proteção corporativa, fechada e sem score por hop'}], 'bullet': True, 'size': 14},
], name='Comerciais')

# ---------------------------------------------------------------- 8. Quadro comparativo
s = new_slide('Capítulo I – Quadro comparativo',
              '(30 s) O quadro resume a comparação: nenhum produto examinado junta encurtamento, análise por hop, score transparente, modelo brasileiro e '
              'fricção adaptativa. Esse é o espaço que o Lupa ocupa.')
rows = [['Plataforma', 'Encurta URL', 'Análise por hop', 'Score transparente', 'Modelo PT-BR', 'Fricção adaptativa'],
        ['Bitly / Rebrandly', 'Sim', 'Não', 'Não', 'Não', 'Não'],
        ['TinyURL Plus', 'Sim', 'Não', 'Não', 'Não', 'Não'],
        ['Encurta.com.br / Encurtador.dev', 'Sim', 'Não', 'Não', 'Não', 'Não'],
        ['CaptainDNS (auditoria)', 'Não', 'Sim', 'Parcial', 'Não', 'Não'],
        ['urlscan.io (auditoria)', 'Não', 'Sim', 'Parcial', 'Não', 'Não'],
        ['VirusTotal', 'Não', 'Não', 'Parcial', 'Não', 'Não'],
        ['Lupa (este trabalho)', 'Sim', 'Sim', 'Sim', 'Sim', 'Sim']]
sty = {(7, j): {'fill': CARD_R, 'color': RED, 'bold': True} for j in range(6)}
table(s, 0.5, 1.95, 9.0, rows, [2.55, 1.15, 1.3, 1.4, 1.2, 1.4], size=13, rowh=0.5, styles=sty, name='Quadro comparativo')
text(s, 0.5, 6.05, 9.0, 0.3, [{'t': 'Fonte: Quadro 2 do TG (autor do trabalho)', 'size': 11, 'color': MUTED}], name='Fonte')

# ---------------------------------------------------------------- 9. Natureza e padrões
s = new_slide('Capítulo II – Natureza e padrões da pesquisa',
              '(45 s) É uma pesquisa aplicada, porque gera um produto, com delineamento experimental, segundo Gil. A variável manipulada é o léxico '
              'brasileiro ligado ou desligado, sobre as mesmas URLs e as mesmas respostas das fontes, de modo que a única diferença seja o léxico. '
              'O Lupa consulta seis fontes; PhishTank e URLhaus contam como uma fonte composta. Na estatística, usei intervalo de Wilson, teste de '
              'McNemar para dados pareados e kappa de Cohen. Tudo roda em Docker, o que permite reproduzir.')
card(s, 0.5, 1.9, 4.4, 2.1, name='Natureza (fundo)')
text(s, 0.7, 2.0, 4.0, 1.95, [
    {'t': 'Natureza da pesquisa', 'size': 17, 'bold': True, 'color': NAVY, 'space': 6},
    {'runs': [{'t': 'Aplicada', 'bold': True}, {'t': ': resulta em produto (sistema, modelo e dataset).'}], 'size': 14},
    {'runs': [{'t': 'Experimental', 'bold': True}, {'t': ': léxico ligado (A) × desligado (B), mesmas URLs e respostas (Gil, 2002).'}], 'size': 14},
], name='Natureza')
card(s, 5.1, 1.9, 4.4, 2.1, name='Estatística (fundo)')
text(s, 5.3, 2.0, 4.0, 1.95, [
    {'t': 'Estatística e ambiente', 'size': 17, 'bold': True, 'color': NAVY, 'space': 6},
    {'t': 'IC 95% de Wilson; McNemar exato (pares A × B); kappa de Cohen (Landis e Koch).', 'size': 14},
    {'t': 'Tudo em contêineres Docker: experimento reprodutível.', 'size': 14},
], name='Estatística')
text(s, 0.5, 4.2, 9.0, 0.4, [{'t': 'Seis fontes consultadas em cada hop', 'size': 17, 'bold': True, 'color': NAVY}], name='Fontes (título)')
fontes = ['VirusTotal', 'Google Safe Browsing', 'urlscan.io', 'PhishTank / URLhaus', 'WHOIS / SSL', 'Léxico brasileiro']
for i, f in enumerate(fontes):
    x = 0.5 + (i % 3) * 3.05; y = 4.7 + (i // 3) * 0.82
    sh = card(s, x, y, 2.85, 0.68, fill=CARD_R if i == 5 else CARD, name=f'Fonte {i+1}')
    tf = sh.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = f; r.font.name = 'Arial'; r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = RED if i == 5 else NAVY

# ---------------------------------------------------------------- 10. Arquitetura
s = new_slide('Capítulo II – Arquitetura do sistema',
              '(35 s) O criador envia a URL longa à API, que grava o link como pendente e coloca a análise numa fila. O worker segue a cadeia de '
              'redirecionamento, consulta as seis fontes em cada hop e grava o resultado. Quem clica no link curto vê a página de preview, com a tela '
              'de fricção correspondente ao risco.')
picture(s, f'{IMG}\\diagrama-arquitetura.png', 0.5, 1.8, 9.0, 4.3, 'Diagrama de arquitetura')
text(s, 0.5, 6.1, 9.0, 0.3, [{'t': 'React + nginx · API Express (Node.js/TypeScript) · worker BullMQ · PostgreSQL 16 · Redis 7 · Docker Compose', 'size': 12, 'color': MUTED, 'align': PP_ALIGN.CENTER}], name='Legenda')

# ---------------------------------------------------------------- 11. Algoritmo
s = new_slide('Capítulo II – Pontuação por hop',
              '(50 s) Cada hop recebe a soma das seis fontes, com tetos fixos e limite de 100. Como um phishing real ativo saiu com 48 pontos, risco baixo, '
              'mesmo com Safe Browsing e urlscan acusando, criei um piso: evidência definitiva leva o hop ao crítico. Isso foi definido em 7 de outubro, '
              'antes da coleta, e nada mudou depois. O link fica com o pior hop: a cadeia é tão segura quanto o elo mais fraco.')
rows = [['Fonte', 'Teto'], ['VirusTotal', '25'], ['Google Safe Browsing', '20'], ['urlscan.io', '20'], ['PhishTank / URLhaus', '15'],
        ['Léxico brasileiro', '15'], ['WHOIS / SSL', '10'], ['Soma (limitada a 100)', '105']]
table(s, 0.5, 1.9, 4.2, rows, [3.0, 1.2], size=14, rowh=0.5, name='Tetos', styles={(7, 0): {'bold': True}, (7, 1): {'bold': True}})
card(s, 5.0, 1.9, 4.5, 2.05, fill=CARD_R, name='Piso (fundo)')
text(s, 5.2, 2.0, 4.1, 1.9, [
    {'t': 'Piso por evidência definitiva', 'size': 17, 'bold': True, 'color': RED, 'space': 6},
    {'t': 'Safe Browsing com ameaça → 80 (crítico)', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'PhishTank verificado ou URLhaus ativo → 80', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'urlscan.io "malicious" → 50 (alto)', 'bullet': True, 'size': 14, 'space': 3},
], name='Piso')
card(s, 5.0, 4.15, 4.5, 1.85, name='Níveis (fundo)')
text(s, 5.2, 4.25, 4.1, 1.7, [
    {'t': 'Nível do link = pior hop', 'size': 17, 'bold': True, 'color': NAVY, 'space': 6},
    {'runs': [{'t': 'Baixo ', 'bold': True, 'color': GREEN}, {'t': '< 50   '}, {'t': 'Alto ', 'bold': True, 'color': RGBColor(0xB3, 0x6B, 0x00)}, {'t': '50 a 79   '},
              {'t': 'Crítico ', 'bold': True, 'color': RED}, {'t': '≥ 80'}], 'size': 15},
    {'t': 'Tetos e pisos definidos antes da coleta (07/10/2026).', 'size': 13, 'color': MUTED},
], name='Níveis')

# ---------------------------------------------------------------- 12. Caso de uso
s = new_slide('Capítulo II – Diagrama de casos de uso',
              '(20 s) São três atores: o criador, que encurta e acompanha seus links; o visitante, que acessa o link, vê a tela de fricção e pode denunciar; '
              'e o revisor, que trata as denúncias.')
picture(s, f'{IMG}\\diagrama-casos-de-uso.png', 0.5, 1.8, 9.0, 4.55, 'Diagrama de casos de uso')

# ---------------------------------------------------------------- 13. MER
s = new_slide('Capítulo II – Modelo entidade-relacionamento',
              '(20 s) O banco tem sete tabelas: usuários, links, hops, análises, alertas, cache das fontes externas e denúncias. A composição '
              'do score e a análise de cada hop ficam em campos JSONB.')
picture(s, f'{IMG}\\diagrama-entidade-relacionamento.png', 0.5, 1.8, 9.0, 4.55, 'Modelo entidade-relacionamento')

# ---------------------------------------------------------------- 14. Experimento e testes
s = new_slide('Capítulo II – Experimento e testes realizados',
              '(45 s) O experimento usou quatro grupos de 300 URLs. As maliciosas brasileiras foram escolhidas pelo país de hospedagem, e não pelas '
              'palavras da URL, para não favorecer o léxico. As benignas brasileiras incluem 71 páginas institucionais difíceis, com caminhos como /pix e '
              '/boleto. Cada URL foi avaliada de 14 a 17 de outubro, com e sem o léxico, sobre as mesmas respostas. O backend tem 102 testes automatizados, '
              'com 80% de cobertura.')
grupos = [('Maliciosas BR', '300', 'hospedagem no Brasil, sem filtro por palavras'), ('Benignas BR', '300', 'Tranco .br + 71 institucionais difíceis'),
          ('Maliciosas internacionais', '300', 'fora do Brasil, sem sinal brasileiro'), ('Benignas internacionais', '300', 'topo do ranking Tranco')]
for i, (g, n, d) in enumerate(grupos):
    x = 0.5 + (i % 2) * 3.0; y = 1.9 + (i // 2) * 1.6
    card(s, x, y, 2.85, 1.45, fill=CARD_R if i % 2 == 0 else CARD, name=f'Grupo {i+1} (fundo)')
    text(s, x + 0.15, y + 0.08, 2.6, 1.32, [{'t': g, 'size': 15, 'bold': True, 'color': RED if i % 2 == 0 else NAVY, 'space': 2},
                                             {'t': f'{n} URLs', 'size': 14, 'bold': True, 'space': 2}, {'t': d, 'size': 12}], name=f'Grupo {i+1}')
text(s, 0.5, 5.15, 5.85, 1.2, [
    {'runs': [{'t': 'A (com léxico) × B (sem léxico)', 'bold': True}, {'t': ', mesmas respostas das fontes'}], 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'Coleta de 14 a 17/10/2026; positivo = score ≥ 50', 'bullet': True, 'size': 14, 'space': 3},
], name='Desenho')
card(s, 6.6, 1.9, 2.9, 4.45, name='Testes (fundo)')
text(s, 6.75, 2.0, 2.6, 4.3, [
    {'t': 'Testes realizados', 'size': 17, 'bold': True, 'color': NAVY, 'space': 8},
    {'t': '102', 'size': 36, 'bold': True, 'color': RED, 'space': 0},
    {'t': 'testes do backend (Jest, 14 suítes)', 'size': 13, 'space': 10},
    {'t': '80,3%', 'size': 36, 'bold': True, 'color': RED, 'space': 0},
    {'t': 'das instruções cobertas', 'size': 13, 'space': 10},
    {'t': '38', 'size': 36, 'bold': True, 'color': NAVY, 'space': 0},
    {'t': 'testes do pipeline Python (kappa, A/B, dataset)', 'size': 13},
], name='Testes')

# ---------------------------------------------------------------- 15. O sistema (telas)
s = new_slide('Capítulo III – O sistema desenvolvido',
              '(40 s) Estas são as três telas que o visitante vê antes de ser redirecionado. No risco crítico, o acesso é bloqueado, sem botão de seguir. '
              'No risco alto, o botão "Prosseguir mesmo assim" só aparece depois de cinco segundos. No risco baixo, a pessoa vê as informações e segue '
              'direto. Em qualquer nível é possível denunciar o link.')
telas = [('tela-preview-critico-2026-10-21.png', 'Crítico: bloqueio', RED), ('tela-preview-alto-2026-10-21.png', 'Alto: espera de 5 s', RGBColor(0xB3, 0x6B, 0x00)),
         ('tela-preview-baixo-2026-10-21.png', 'Baixo: segue direto', GREEN)]
for i, (f, cap, col) in enumerate(telas):
    x = 0.5 + i * 3.05
    picture(s, f'{IMG}\\{f}', x, 1.8, 2.85, 4.05, f'Tela {cap}')
    text(s, x, 5.92, 2.85, 0.4, [{'t': cap, 'size': 15, 'bold': True, 'color': col, 'align': PP_ALIGN.CENTER}], name=f'Legenda {i+1}')

# ---------------------------------------------------------------- 16. Resultados do experimento
s = new_slide('Capítulo III – Resultados do experimento',
              '(60 s) Nenhuma benigna brasileira foi marcada como suspeita: zero falso positivo. Mas a detecção das maliciosas brasileiras foi de 7,7%, '
              'contra 21% das internacionais, o que confirma a motivação: as fontes globais cobrem pouco o golpe brasileiro. O léxico não mudou nenhuma '
              'classificação: ganho zero, McNemar p igual a 1. A hipótese não se confirmou. A causa provável é que muitas maliciosas brasileiras são sites '
              'legítimos invadidos, sem palavra de golpe na URL; só metade delas estava em português. O sinal está no conteúdo da página, e não na URL.')
stat(s, 0.5, 1.9, 2.1, 1.55, '0,0%', 'falsos positivos em benignas BR', color=GREEN, name='FP', bigsize=32)
stat(s, 2.8, 1.9, 2.1, 1.55, '7,7%', 'detecção de maliciosas BR', name='Detecção BR', bigsize=32)
stat(s, 5.1, 1.9, 2.1, 1.55, '21,1%', 'detecção de maliciosas internacionais', color=NAVY, name='Detecção intl', bigsize=32)
stat(s, 7.4, 1.9, 2.1, 1.55, '0,0 pp', 'ganho do léxico (meta: 8 pp)', name='Ganho', bigsize=32)
text(s, 0.5, 3.65, 9.0, 0.4, [{'t': 'Por que o léxico não ajudou?', 'size': 17, 'bold': True, 'color': NAVY}], name='Causa (título)')
text(s, 0.5, 4.1, 9.0, 2.25, [
    {'t': 'Muitas maliciosas brasileiras são sites legítimos invadidos: a URL não traz vocabulário de golpe.', 'bullet': True, 'size': 15},
    {'t': 'Só 51% das maliciosas hospedadas no Brasil estavam em português (59 de 116).', 'bullet': True, 'size': 15},
    {'t': 'As 14 detecções brasileiras vieram dos pisos (Safe Browsing e urlscan.io), nos quais o léxico não influi.', 'bullet': True, 'size': 15},
    {'t': 'Conclusão: o sinal brasileiro está no conteúdo da página, e não no texto da URL.', 'bullet': True, 'size': 15, 'bold': True, 'color': RED},
], name='Causa')

# ---------------------------------------------------------------- 17. Metas x resultados
s = new_slide('Capítulo III – Metas do projeto e resultados',
              '(45 s) Comparando com as metas do projeto: atingi falsos positivos, marcas mapeadas e o kappa. Não atingi o ganho do léxico, os falsos '
              'negativos, a acurácia e o tempo. A acurácia de 61,5% esconde dois comportamentos opostos: 99,8% de acerto nas benignas e 15% nas '
              'maliciosas. O tempo de 83 a 89 segundos vem dos limites das APIs gratuitas, que não foram previstos no projeto.')
rows = [['Critério', 'Meta', 'Resultado', 'Situação'],
        ['Falsos positivos em benignas BR', 'até 5%', '0,0%', 'atingida'],
        ['Aumento de FP causado pelo léxico', 'até 2 pp', '0,0 pp', 'atingida'],
        ['Marcas brasileiras mapeadas', '≥ 30', '30', 'atingida'],
        ['Kappa de Cohen (anotação)', '≥ 0,75', '0,88', 'atingida'],
        ['Ganho de detecção com o léxico', '≥ 8 pp', '0,0 pp', 'não atingida'],
        ['Falsos negativos em maliciosas BR', 'até 7%', '92,3%', 'não atingida'],
        ['Acurácia geral', '≥ 90%', '61,5% (benignas 99,8%; maliciosas 15,0%)', 'não atingida'],
        ['Tempo de análise (P95)', 'até 8 s', '83 a 89 s', 'não atingida'],
        ['Cobertura por hop', '≥ 95%', 'cadeias 100%; hops com 6 fontes 73,9%', 'parcial']]
sty = {}
for i in range(1, len(rows)):
    ok = rows[i][3]
    sty[(i, 3)] = {'color': GREEN if ok == 'atingida' else (RED if ok == 'não atingida' else RGBColor(0xB3, 0x6B, 0x00)), 'bold': True}
table(s, 0.5, 1.85, 9.0, rows, [3.0, 1.05, 3.45, 1.5], size=12, rowh=0.4, styles=sty, name='Metas')
text(s, 0.5, 6.12, 9.0, 0.3, [{'t': 'P95: 95% das URLs foram analisadas em até esse tempo. Fonte: Tabela 5 do TG.', 'size': 11, 'color': MUTED}], name='Nota')

# ---------------------------------------------------------------- 18. Usuários e anotação
s = new_slide('Capítulo III – Usuários e anotação',
              '(45 s) No formulário, nove pessoas fora da área de TI viram as três telas sem saber o nível de risco. Ninguém seguiria para o site nas telas '
              'crítica e alta, e todos seguiriam na baixa. O SUS foi 85,8, acima da média de referência de 68. É um piloto pequeno, por imagens. '
              'Na anotação do dataset, dois anotadores classificaram 120 URLs às cegas, com kappa de 0,88, concordância quase perfeita.')
stat(s, 0.5, 1.9, 2.85, 1.55, '85,8', 'nota SUS (média de referência: 68)', color=NAVY, name='SUS')
stat(s, 3.575, 1.9, 2.85, 1.55, '0 de 9', 'seguiriam para o site nas telas crítica e alta', name='Seguiriam')
stat(s, 6.65, 1.9, 2.85, 1.55, '0,88', 'kappa de Cohen entre os dois anotadores', color=GREEN, name='Kappa')
text(s, 0.5, 3.7, 4.4, 2.6, [
    {'t': 'Formulário (21 a 26/10/2026)', 'size': 16, 'bold': True, 'color': NAVY, 'space': 6},
    {'t': '9 participantes, nenhum da área de TI', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'Tela crítica: 8 de 9 leram "muito perigoso"', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'Tela baixa: 9 de 9 seguiriam', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'Piloto exploratório: amostra pequena, por imagens', 'bullet': True, 'size': 14, 'color': MUTED},
], name='Formulário')
text(s, 5.1, 3.7, 4.4, 2.6, [
    {'t': 'Anotação do Lupa-BR Dataset', 'size': 16, 'bold': True, 'color': NAVY, 'space': 6},
    {'t': '120 URLs (10%), dois anotadores às cegas', 'bullet': True, 'size': 14, 'space': 3},
    {'t': 'Kappa 0,88 em "é phishing?": quase perfeita', 'bullet': True, 'size': 14, 'space': 3},
    {'t': '1.200 URLs publicadas no Zenodo (DOI 10.5281/zenodo.23650677)', 'bullet': True, 'size': 14},
], name='Anotação')

# ---------------------------------------------------------------- 19. Considerações finais
s = new_slide('Considerações finais',
              '(60 s) Respondendo às três perguntas: primeiro, sim, a análise por hop pode ser nativa do encurtador; o custo é o tempo. Segundo, o léxico '
              'aplicado só à URL não gerou ganho, e a hipótese não se confirmou; o próximo passo é analisar o conteúdo da página. Terceiro, a fricção em três '
              'níveis funciona, e o piso garante o bloqueio quando uma lista confiável acusa. O sistema quase não erra quando acusa, mas detecta pouco do '
              'golpe brasileiro recente; o Lupa-BR Dataset é uma contribuição para mudar isso. Como trabalhos futuros: análise do conteúdo, veredito em duas '
              'fases, mais fontes e calibração dos pesos.')
resp = [('Análise por hop nativa', 'Viável: cada link é analisado ao ser criado. O custo é o tempo (APIs gratuitas).'),
        ('Léxico brasileiro', 'Sem ganho aplicado só à URL: hipótese não confirmada. O sinal está no conteúdo.'),
        ('Resposta adaptativa', 'Três níveis implementados; o piso garante bloqueio quando uma lista confiável acusa.')]
for i, (h, d) in enumerate(resp):
    y = 1.85 + i * 1.12
    circle_num(s, 0.5, y + 0.18, 0.5, i + 1)
    text(s, 1.2, y, 4.6, 1.05, [{'t': h, 'size': 16, 'bold': True, 'color': NAVY, 'space': 2}, {'t': d, 'size': 13}], name=f'Resposta {i+1}')
card(s, 6.05, 1.85, 3.45, 3.3, fill=CARD, name='Futuros (fundo)')
text(s, 6.2, 1.95, 3.2, 3.15, [
    {'t': 'Trabalhos futuros', 'size': 16, 'bold': True, 'color': NAVY, 'space': 6},
    {'t': 'Analisar o conteúdo da página', 'bullet': True, 'size': 13, 'space': 3},
    {'t': 'Veredito em duas fases (rápido, depois completo)', 'bullet': True, 'size': 13, 'space': 3},
    {'t': 'Mais fontes e maior cota', 'bullet': True, 'size': 13, 'space': 3},
    {'t': 'Calibrar pesos com dados rotulados', 'bullet': True, 'size': 13},
], name='Futuros')
card(s, 0.5, 5.35, 9.0, 1.0, fill=CARD_R, name='Mensagem (fundo)')
text(s, 0.7, 5.4, 8.6, 0.9, [{'t': 'Zero falso positivo, pouca detecção do golpe brasileiro: faltam dados e sinais nacionais, e o Lupa-BR Dataset é um passo nessa direção.',
                               'size': 15, 'bold': True, 'color': RED}], anchor=MSO_ANCHOR.MIDDLE, name='Mensagem')

# ---------------------------------------------------------------- 20. Referências
s = new_slide('Referências', '(5 s) As referências completas estão no trabalho.')
refs = ['BARROS, J. C. G. et al. Piracema: a phishing snapshot database for building dataset features. Scientific Reports, v. 12, 2022.',
        'CHOO, E. et al. A large scale study and classification of VirusTotal reports on phishing and malware URLs. Proc. ACM Meas. Anal. Comput. Syst., v. 7, n. 3, 2023.',
        'FÓRUM BRASILEIRO DE SEGURANÇA PÚBLICA. Pesquisa de vitimização e percepção sobre violência e segurança pública 2025. FBSP, 2025.',
        'GIL, A. C. Como elaborar projetos de pesquisa. 4. ed. São Paulo: Atlas, 2002.',
        'LAIN, D. et al. URL inspection tasks: helping users detect phishing links in emails. USENIX Security Symposium, 2025.',
        'LEWIS, J. R.; SAURO, J. Item benchmarks for the System Usability Scale. Journal of Usability Studies, v. 13, n. 3, 2018.',
        'MAGGI, F. et al. Two years of short URLs internet measurement: security threats and countermeasures. WWW ’13, ACM, 2013.',
        'NEVES, L. G. T. Lupa-BR Dataset. Versão 1.0.0. Zenodo, 2026. DOI: 10.5281/zenodo.23650677.',
        'SAKA, T. et al. Judging phishing under uncertainty: how do users handle inaccurate automated advice? CHI 2025, ACM, 2025.',
        'SILVERGUARD; SOS GOLPE. Estudo Golpes com Pix 2025. 3. ed. Silverguard, 2025.',
        'SOUZA, C. H. M. et al. PhishKiller. Anais Estendidos do XIX SBSeg, SBC, 2019.',
        'THALER, R. H.; SUNSTEIN, C. R. Nudge. New Haven: Yale University Press, 2008.']
text(s, 0.5, 1.8, 9.0, 4.6, [{'t': r, 'size': 11, 'color': GRAY, 'space': 4} for r in refs], name='Referências')

# ---------------------------------------------------------------- ordem final: capa, novos slides, encerramento
lst = prs.slides._sldIdLst
ids = list(lst)
keep_first, keep_last = ids[0], ids[16]
template_mid = ids[1:16]
new = ids[17:]
for el in template_mid:
    prs.part.drop_rel(el.get(qn('r:id'))); lst.remove(el)
lst.remove(keep_last); lst.append(keep_last)
prs.save(OUT)
print('slides:', len(prs.slides))
