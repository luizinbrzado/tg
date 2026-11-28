"""TG v5 -> v6: ajustes A e B do Manual de Normas Fatec-ID 2026-2028 (parte XML).
Uso: python aplicar_v6.py TG_Lupa_v5.docx TG_Lupa_v6_xml.docx
"""
import sys, re, zipfile, copy, collections
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
SRC, OUT = sys.argv[1], sys.argv[2]
NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{%s}' % NS
XMLSPACE = '{http://www.w3.org/XML/1998/namespace}space'

zin = zipfile.ZipFile(SRC)
doc = etree.fromstring(zin.read('word/document.xml'))
sty = etree.fromstring(zin.read('word/styles.xml'))
log = collections.Counter()

def T(p): return ''.join(t.text or '' for t in p.iter(W + 't'))
def intbl(e): return any(a.tag == W + 'tbl' for a in e.iterancestors())
def el(tag, **attrs):
    e = etree.Element(W + tag)
    for k, v in attrs.items(): e.set(W + k, v)
    return e

# ordem dos filhos de rPr (schema) para inserir sem quebrar
RPR_ORDER = ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline',
             'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
             'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText',
             'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout', 'specVanish', 'oMath']
PPR_ORDER = ['pStyle', 'keepNext', 'keepLines', 'pageBreakBefore', 'framePr', 'widowControl', 'numPr',
             'suppressLineNumbers', 'pBdr', 'shd', 'tabs', 'suppressAutoHyphens', 'kinsoku', 'wordWrap',
             'overflowPunct', 'topLinePunct', 'autoSpaceDE', 'autoSpaceDN', 'bidi', 'adjustRightInd', 'snapToGrid',
             'spacing', 'ind', 'contextualSpacing', 'mirrorIndents', 'suppressOverlap', 'jc', 'textDirection',
             'textAlignment', 'textboxTightWrap', 'outlineLvl', 'divId', 'cnfStyle', 'rPr', 'sectPr', 'pPrChange']

def set_child(parent, tag, order, **attrs):
    """Cria ou atualiza o filho `tag` de parent respeitando a ordem do schema."""
    cur = parent.find(W + tag)
    if cur is None:
        cur = el(tag)
        idx = order.index(tag)
        pos = 0
        for i, c in enumerate(parent):
            name = etree.QName(c).localname
            if name in order and order.index(name) < idx: pos = i + 1
        parent.insert(pos, cur)
    for k, v in attrs.items(): cur.set(W + k, v)
    return cur

def rpr(r):
    x = r.find(W + 'rPr')
    if x is None:
        x = el('rPr'); r.insert(0, x)
    return x
def ppr(p):
    x = p.find(W + 'pPr')
    if x is None:
        x = el('pPr'); p.insert(0, x)
    return x
def set_size(r, half):
    x = rpr(r); set_child(x, 'sz', RPR_ORDER, val=str(half)); set_child(x, 'szCs', RPR_ORDER, val=str(half))

body = doc.find(W + 'body')
paras = list(doc.iter(W + 'p'))
idx = {id(p): i for i, p in enumerate(paras)}
first = lambda pred: next(i for i, p in enumerate(paras) if pred(T(p).strip(), p))
I_RESUMO = first(lambda t, p: t == 'RESUMO')
I_ABS = first(lambda t, p: t == 'ABSTRACT')
I_LQ = first(lambda t, p: t == 'LISTA DE QUADROS')
I_SIGLAS = first(lambda t, p: t == 'LISTA DE SIGLAS')
I_SUM = first(lambda t, p: t == 'SUMÁRIO')
I_INTRO = first(lambda t, p: t == 'INTRODUÇÃO' and p.find(f'{W}pPr/{W}pStyle') is not None
                and p.find(f'{W}pPr/{W}pStyle').get(W + 'val') == 'Ttulo1')
I_REF = max(i for i, p in enumerate(paras) if T(p).strip() == 'REFERÊNCIAS')
print('marcos', dict(resumo=I_RESUMO, abstract=I_ABS, listas=I_LQ, siglas=I_SIGLAS, sumario=I_SUM, intro=I_INTRO, ref=I_REF))

# ---------- A1 margens 2 cm embaixo e à direita ----------
for sp in doc.iter(W + 'sectPr'):
    m = sp.find(W + 'pgMar'); m.set(W + 'bottom', '1134'); m.set(W + 'right', '1134'); log['A1 secoes'] += 1

# ---------- A3 capa e folha de rosto (14 pt; título 16 pt) / B4 natureza do trabalho ----------
I_ROSTO_NAT = first(lambda t, p: t.startswith('Trabalho de Graduação apresentado por'))
for i in range(0, I_RESUMO):
    p = paras[i]; t = T(p).strip()
    if i == I_ROSTO_NAT:
        pp = ppr(p); set_child(pp, 'ind', PPR_ORDER, left='3969')  # 7 cm
        for r in p.iter(W + 'r'): set_size(r, 24)
        log['B4 folha de rosto'] += 1
        continue
    titulo = t.startswith('Lupa:')
    half = 32 if titulo else 28
    for r in p.iter(W + 'r'):
        set_size(r, half)
        if not titulo and t:  # manual e modelo: só o título em negrito
            x = rpr(r)
            for tag in ('b', 'bCs'):
                e = x.find(W + tag)
                if e is not None: x.remove(e)
    pm = p.find(f'{W}pPr/{W}rPr')  # marca de parágrafo das linhas com texto (linhas vazias ficam como estão)
    if pm is not None and t:
        x = set_child(ppr(p), 'rPr', PPR_ORDER)
        set_child(x, 'sz', RPR_ORDER, val=str(half)); set_child(x, 'szCs', RPR_ORDER, val=str(half))
    if t: log['A3 capa/rosto linhas'] += 1

# linhas em branco da capa e da folha de rosto: tira 1 de cada 3 para caber com a fonte maior
grupo = []
def podar(g):
    for p in g[:len(g) // 3]:
        p.getparent().remove(p); log['A3 linhas em branco removidas'] += 1
I_ROSTO = [i for i, p in enumerate(paras) if T(p).startswith('CENTRO ESTADUAL')][1]
for i in range(I_ROSTO, I_RESUMO):  # só a folha de rosto (a capa coube sem podar)
    p = paras[i]
    vazio = not T(p).strip() and p.find(f'.//{W}br') is None and p.find(f'.//{W}sectPr') is None \
        and p.find(f'.//{W}drawing') is None
    if vazio: grupo.append(p)
    else: podar(grupo); grupo = []
podar(grupo)

# ---------- B5 títulos: 14 pt; Título 1 centralizado ----------
for s in sty.iter(W + 'style'):
    if s.get(W + 'styleId') == 'Ttulo1':
        sp = s.find(W + 'pPr'); set_child(sp, 'jc', PPR_ORDER, val='center')
        r = s.find(W + 'rPr'); set_child(r, 'sz', RPR_ORDER, val='28'); set_child(r, 'szCs', RPR_ORDER, val='28')
        log['B5 estilo Titulo1'] += 1
PRE_TIT = {'RESUMO', 'ABSTRACT', 'LISTA DE QUADROS', 'LISTA DE TABELAS', 'LISTA DE FIGURAS', 'LISTA DE SIGLAS', 'SUMÁRIO'}
for i in range(I_RESUMO, I_INTRO):
    p = paras[i]
    if T(p).strip() in PRE_TIT:
        for r in p.iter(W + 'r'): set_size(r, 28)
        log['B5 titulos pre-textuais'] += 1

# ---------- A4 sem espaço entre parágrafos do texto ----------
for i in range(I_INTRO, I_REF):
    p = paras[i]
    if intbl(p): continue
    sp = p.find(f'{W}pPr/{W}spacing')
    st = p.find(f'{W}pPr/{W}pStyle'); st = st.get(W + 'val') if st is not None else 'Normal'
    jc = p.find(f'{W}pPr/{W}jc'); jc = jc.get(W + 'val') if jc is not None else None
    if sp is not None and jc == 'both' and sp.get(W + 'after') in ('120', '60') and st in ('Normal', 'PargrafodaLista'):
        sp.set(W + 'after', '0'); log['A4 paragrafos'] += 1

# ---------- A5 texto de tabelas/quadros 9 -> 10 pt ----------
for tbl in doc.iter(W + 'tbl'):
    for s in tbl.iter(W + 'sz', W + 'szCs'):
        if s.get(W + 'val') == '18': s.set(W + 'val', '20'); log['A5 sz 9->10'] += 1

# ---------- B1 legendas "Quadro 1:" -> "Quadro 1 –" (legendas e listas) ----------
CAP = re.compile(r'^(Quadro|Tabela|Figura) \d+:')
for p in paras:
    if intbl(p): continue
    full = T(p)
    m = CAP.match(full)
    if not m: continue
    pos = m.end() - 1  # índice do ':'
    acc = 0
    for t in p.iter(W + 't'):
        s = t.text or ''
        if acc <= pos < acc + len(s):
            k = pos - acc
            t.text = s[:k] + ' –' + s[k + 1:]
            t.set(XMLSPACE, 'preserve'); log['B1 legendas/listas'] += 1
            break
        acc += len(s)

# ---------- B2/B3 itálico: et al. e termos estrangeiros ----------
TERMOS = [r'threat intelligence', r'deep learning', r'phishing', r'hops?', r'scores?', r'datasets?', r'previews?',
          r'workers?', r'pipelines?', r'bots?', r'feeds?', r'backend', r'frontend', r'typosquatting',
          r'dashboards?', r'prox(?:y|ies)', r'snapshots?', r'endpoints?', r'refresh', r'sandbox', r'redirects?',
          r'retry', r'malware', r'blacklists?']
RX_TERM = re.compile(r'(?<![\w./:_\-])(' + '|'.join(TERMOS) + r')(?![\w/_]|\.[A-Za-z]|-\w)', re.I)
RX_ETAL = re.compile(r'\bet al\.')

def zona_termos(i):
    """Onde aplicar itálico de termos estrangeiros: resumo, listas de ilustrações e texto (não abstract,
    siglas, sumário, referências)."""
    if i < I_RESUMO and T(paras[i]).startswith('Lupa:'): return True  # título na capa e na folha de rosto
    if I_RESUMO <= i < I_ABS: return True
    if I_LQ <= i < I_SIGLAS: return True
    if I_INTRO <= i < I_REF: return True
    return False

def spans(text, i):
    out = [(m.start(), m.end(), 'etal') for m in RX_ETAL.finditer(text)]
    if zona_termos(i):
        for m in RX_TERM.finditer(text):
            pre = text[max(0, m.start() - 8):m.start()]
            if pre.endswith('Lupa-BR '): continue  # nome próprio "Lupa-BR Dataset"
            if text[m.start():].startswith('Phishing Guardian'): continue  # nome de ferramenta
            out.append((m.start(), m.end(), 'termo'))
    out.sort()
    res = []
    for s in out:  # remove sobreposição
        if not res or s[0] >= res[-1][1]: res.append(s)
    return res

skipped = []
for i, p in enumerate(paras):
    for r in list(p.iter(W + 'r')):
        ts = r.findall(W + 't')
        if not ts: continue
        text = ''.join(t.text or '' for t in ts)
        sp = spans(text, i)
        if not sp: continue
        kids = [c for c in r if c.tag != W + 'rPr']
        if len(kids) != 1 or kids[0].tag != W + 't':
            skipped.append((i, text[:60])); continue
        base = r.find(W + 'rPr')
        if base is not None and base.find(W + 'i') is not None and base.find(W + 'i').get(W + 'val') not in ('0', 'false'):
            continue  # já em itálico
        segs, cur = [], 0
        for a, b, kind in sp:
            if a > cur: segs.append((text[cur:a], False))
            segs.append((text[a:b], True)); log['B2 et al.' if kind == 'etal' else 'B3 termos'] += 1
            cur = b
        if cur < len(text): segs.append((text[cur:], False))
        parent = r.getparent(); pos = parent.index(r)
        for k, (s, ital) in enumerate(segs):
            nr = el('r')
            if base is not None: nr.append(copy.deepcopy(base))
            if ital:
                x = rpr(nr); set_child(x, 'i', RPR_ORDER); set_child(x, 'iCs', RPR_ORDER)
            t = el('t'); t.text = s; t.set(XMLSPACE, 'preserve'); nr.append(t)
            parent.insert(pos + k, nr)
        parent.remove(r)
if skipped: print('runs não divididos (tab/br no mesmo run):', skipped)

# termos que ficaram partidos entre runs (não pegos)
for i, p in enumerate(paras):
    if zona_termos(i):
        txt = T(p)
        for m in RX_TERM.finditer(txt):
            pass
print(dict(log))

# ---------- grava ----------
zout = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    data = zin.read(item.filename)
    if item.filename == 'word/document.xml':
        data = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif item.filename == 'word/styles.xml':
        data = etree.tostring(sty, xml_declaration=True, encoding='UTF-8', standalone=True)
    zout.writestr(item, data)
zout.close()
print('ok ->', OUT)
