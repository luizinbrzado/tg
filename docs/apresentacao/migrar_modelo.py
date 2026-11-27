"""Leva o deck v2 do TG Lupa para o modelo 2026 (período eleitoral), usando só as versões de fundo branco.

Uso: python migrar_modelo.py <deck_v2.pptx> <modelo.pptx> <saida.pptx>
- Capa: slide 1 do modelo (fundo branco); conteúdo: slide 2 do modelo; encerramento: slide 3 ("OBRIGADO").
- O modelo é 16:9 e o deck é 4:3: o conteúdo de cada slide é ampliado em 1,2x (posição, tamanho, fonte e
  espaçamentos) e centralizado; o cabeçalho e o rodapé antigos (logos e faixa) não são copiados.
"""
import copy, io, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

SRC, MODELO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
K = 1.2                                   # fator de ampliação
X0, Y0, YREF = Inches(0.665), Inches(0.6), Inches(1.12)   # 0,5 pol. antigo -> 1,265 pol.; título 1,12 -> 0,6
VELHOS = {'Retângulo 7', 'Retângulo 8', 'Picture 11', 'Picture 14', 'Número do slide'}
MUTED = RGBColor(0x59, 0x59, 0x59)
NAVY = RGBColor(0x00, 0x20, 0x60)

src = Presentation(SRC)
prs = Presentation(MODELO)
T = list(prs.slides)
capa, proto, fim = T[0], T[1], T[2]
REL_IMG = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'


def tx(x): return int(X0 + K * x)
def ty(y): return int(Y0 + K * (y - YREF))
def sc(v): return int(round(K * v))


def escalar_xml(el):
    """Amplia fontes, espaçamentos, recuos, margens, tabelas e linhas dentro do elemento."""
    for tag in ('a:rPr', 'a:defRPr', 'a:endParaRPr'):
        for e in el.iter(qn(tag)):
            if e.get('sz'):
                e.set('sz', str(int(round(int(e.get('sz')) * K / 50.0)) * 50))
    for e in el.iter(qn('a:spcPts')):
        e.set('val', str(sc(int(e.get('val')))))
    for e in el.iter(qn('a:pPr')):
        for a in ('marL', 'indent'):
            if e.get(a): e.set(a, str(sc(int(e.get(a)))))
    for e in el.iter(qn('a:bodyPr')):
        for a in ('lIns', 'tIns', 'rIns', 'bIns'):
            if e.get(a): e.set(a, str(sc(int(e.get(a)))))
    for e in el.iter(qn('a:tcPr')):
        for a in ('marL', 'marR', 'marT', 'marB'):
            if e.get(a): e.set(a, str(sc(int(e.get(a)))))
    for e in el.iter(qn('a:gridCol')):
        e.set('w', str(sc(int(e.get('w')))))
    for e in el.iter(qn('a:tr')):
        e.set('h', str(sc(int(e.get('h')))))
    for e in el.iter(qn('a:ln')):
        if e.get('w'): e.set('w', str(sc(int(e.get('w')))))


def mover(el):
    """Reposiciona o xfrm de primeiro nível (forma, caixa de texto ou tabela)."""
    xfrm = el.find(qn('p:spPr') + '/' + qn('a:xfrm'))
    if xfrm is None:
        xfrm = el.find(qn('p:xfrm'))
    off, ext = xfrm.find(qn('a:off')), xfrm.find(qn('a:ext'))
    off.set('x', str(tx(int(off.get('x'))))); off.set('y', str(ty(int(off.get('y')))))
    ext.set('cx', str(sc(int(ext.get('cx'))))); ext.set('cy', str(sc(int(ext.get('cy')))))


def copiar_modelo(dst, origem, pular_texto=False):
    """Copia as formas de um slide do modelo (imagem de fundo branco e textos) para dst."""
    for sh in origem.shapes:
        if pular_texto and sh.has_text_frame:
            continue
        el = copy.deepcopy(sh._element)
        if sh.shape_type == 13:
            part = origem.part.related_part(sh._element.blipFill.blip.rEmbed)
            el.blipFill.blip.set(qn('r:embed'), dst.part.relate_to(part, REL_IMG))
        dst.shapes._spTree.append(el)


def novo_conteudo():
    s = prs.slides.add_slide(proto.slide_layout)
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    copiar_modelo(s, proto)
    return s


def caixa(s, x, y, w, h, linhas, name):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tb.name = name
    tf = tb.text_frame; tf.word_wrap = True
    for i, (t, size, bold, color, align) in enumerate(linhas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = t; r.font.name = 'Arial'; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
        p.alignment = align; p.space_after = Pt(2)
    return tb


S = list(src.slides)

# ------------------------------------------------------------------ capa (slide 1 do modelo)
for sh in capa.shapes:
    if not sh.is_placeholder:
        continue
    tf = sh.text_frame
    if sh.placeholder_format.type == 3:          # título
        p = tf.paragraphs[0]
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        for br in p._p.findall(qn('a:br')):
            p._p.remove(br)
        p.runs[0].text = ('Lupa: encurtador de URLs com análise multifatorial de segurança por hop e modelo de ameaças '
                          'adaptado ao ecossistema brasileiro de fraude digital')
        p.runs[0].font.size = Pt(24)
        sh.height = Inches(2.05)
    else:                                         # subtítulo: troca "Data" e "Versão" por 4 linhas
        sh.top, sh.height = Inches(3.1), Inches(1.75)
        itens = ['Aluno: Luiz Gustavo Trindade Neves', 'Orientador: Prof. Marlon Palata Fanger Rodrigues',
                 'Fatec Indaiatuba · Tecnologia em Análise e Desenvolvimento de Sistemas', 'Novembro/2026']
        base_p = tf.paragraphs[0]._p
        for p in list(tf.paragraphs)[1:]:
            p._p.getparent().remove(p._p)
        tf.paragraphs[0].runs[0].text = itens[0]
        for t in itens[1:]:
            novo = copy.deepcopy(base_p); base_p.getparent().append(novo)
            tf.paragraphs[-1].runs[0].text = t
capa.notes_slide.notes_text_frame.text = S[0].notes_slide.notes_text_frame.text

# ------------------------------------------------------------------ slides de conteúdo (2 a 19 do v2)
novos = []
for s_old in S[1:-1]:
    s = novo_conteudo()
    for sh in s_old.shapes:
        if sh.name in VELHOS:
            continue
        if sh.shape_type == 13:                   # imagem: reinsere o arquivo com a geometria ampliada
            pic = s.shapes.add_picture(io.BytesIO(sh.image.blob), Emu(tx(sh.left)), Emu(ty(sh.top)),
                                       Emu(sc(sh.width)), Emu(sc(sh.height)))
            pic.name = sh.name
            continue
        el = copy.deepcopy(sh._element)
        mover(el); escalar_xml(el)
        s.shapes._spTree.append(el)
    s.notes_slide.notes_text_frame.text = s_old.notes_slide.notes_text_frame.text
    novos.append(s)

# ------------------------------------------------------------------ encerramento (slide 3 do modelo)
caixa(fim, 1.67, 6.12, 10.0, 0.95, [
    ('Luiz Gustavo Trindade Neves', 14, True, NAVY, PP_ALIGN.CENTER),
    ('Código: github.com/luizinbrzado/tg  ·  Lupa-BR Dataset: doi.org/10.5281/zenodo.23650677', 12, False, MUTED, PP_ALIGN.CENTER)],
    'Contato')
fim.notes_slide.notes_text_frame.text = S[-1].notes_slide.notes_text_frame.text

# ------------------------------------------------------------------ ordem: capa, conteúdo, obrigado; tira os slides de exemplo
lst = prs.slides._sldIdLst
ids = list(lst)
n_modelo = len(T)
for el in ids[3:n_modelo]:                         # slides 4 a 6 do modelo (fundo escuro)
    prs.part.drop_rel(el.get(qn('r:id')))
for el in ids:
    lst.remove(el)
for el in [ids[0]] + ids[n_modelo:] + [ids[2]]:
    lst.append(el)
# o slide 2 do modelo (protótipo vazio) também sai
prs.part.drop_rel(ids[1].get(qn('r:id')))

# ------------------------------------------------------------------ número dos slides
for n, sl in enumerate(prs.slides, start=1):
    if n == 1 or n == len(prs.slides):
        continue
    caixa(sl, 12.15, 6.88, 0.8, 0.32, [(str(n), 12, False, MUTED, PP_ALIGN.RIGHT)], 'Número do slide')

prs.save(OUT)
print('slides:', len(prs.slides))
