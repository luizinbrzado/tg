"""Acrescenta links/DOIs conferidos em 27/11/2026 às referências do TG (docx).
Uso: python links_referencias.py entrada.docx saida.docx
"""
import sys, zipfile, copy
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
XS = '{http://www.w3.org/XML/1998/namespace}space'
AC = 'Acesso em: 27 nov. 2026.'

# prefixo da referência -> (texto antigo no fim, texto novo no fim)
EDITS = {
    'BASKOTA, S.': ('arXiv:2504.21049, 2025.',
                    f'arXiv:2504.21049, 2025. Disponível em: https://arxiv.org/abs/2504.21049. {AC}'),
    'CARR, M.': ('19 nov. 2025.',
                 f'19 nov. 2025. Disponível em: https://cofense.com/blog/the-6-url-shorteners-you-didn-t-know-were-helping-hackers. {AC}'),
    'COUTINHO, V. M.': ('Bauru, 2023.', f'Bauru, 2023. Disponível em: http://hdl.handle.net/11449/239096. {AC}'),
    'CRUZ, L. P.': ('São José do Rio Preto, 2025.',
                    f'São José do Rio Preto, 2025. Disponível em: https://hdl.handle.net/11449/314406. {AC}'),
    'FÓRUM BRASILEIRO DE SEGURANÇA PÚBLICA.': ('Acesso em: 9 nov. 2026.', AC),
    'LAIN, D.': ('p. 1435-1454.',
                 f'p. 1435-1454. Disponível em: https://www.usenix.org/conference/usenixsecurity25/presentation/lain. {AC}'),
    'LE POCHAT, V.': ('Internet Society, 2019.', 'Internet Society, 2019. DOI: 10.14722/ndss.2019.23386.'),
    'MAGGI, F.': ('p. 861-872.', 'p. 861-872. DOI: 10.1145/2488388.2488463.'),
    'MINILLO MOREIRA, H.': ('FATEC Ourinhos, 2024.',
                            f'FATEC Ourinhos, 2024. Disponível em: https://artigos.fatecseg.com.br/index.php/fatecseg/article/view/254. {AC}'),
    'NEUMANN, A.': ('Oakland: IEEE, 2011.',
                    f'Oakland: IEEE, 2011. Disponível em: https://www.ieee-security.org/TC/W2SP/2011/papers/urlShortening.pdf. {AC}'),
    'SAKA, T.': ('Yokohama: ACM, 2025.', 'Yokohama: ACM, 2025. DOI: 10.1145/3706598.3714267.'),
    'SANTANA, P. A. V. de.': ('Salvador, 2019.',
                              f'Salvador, 2019. Disponível em: https://rodrigorgs.github.io/files/orientacao/tcc-pedro-augusto.pdf. {AC}'),
    'SILVERGUARD; SOS GOLPE.': ('Silverguard, 2025.',
                                f'Silverguard, 2025. Disponível em: https://uploads.finsidersbrasil.com.br/2025/10/Silverguard-Estudo_Golpes_com_Pix_2025.pdf. {AC}'),
    'SOUZA, C. H. M.': ('Sociedade Brasileira de Computação, 2019.',
                        'Sociedade Brasileira de Computação, 2019. p. 81-90. DOI: 10.5753/sbseg_estendido.2019.14009.'),
}

zin = zipfile.ZipFile(sys.argv[1])
doc = etree.fromstring(zin.read('word/document.xml'))
T = lambda p: ''.join(t.text or '' for t in p.iter(W + 't'))
paras = list(doc.iter(W + 'p'))
ref = max(i for i, p in enumerate(paras) if T(p).strip() == 'REFERÊNCIAS')
feitos = set()
for p in paras[ref + 1:]:
    txt = T(p).strip()
    for pre, (old, new) in EDITS.items():
        if not txt.startswith(pre): continue
        if not txt.endswith(old):
            print('NÃO BATE O FIM:', pre, '|', txt[-60:]); break
        # remove `old` do fim, varrendo os w:t de trás para frente
        ts = [t for t in p.iter(W + 't')]
        while ts and not (ts[-1].text or '').strip():  # descarta w:t vazios/espaços no fim
            ts[-1].text = ''; ts.pop()
        ts[-1].text = ts[-1].text.rstrip()
        resto = len(old)
        while resto:
            s = ts[-1].text or ''
            if len(s) > resto:
                ts[-1].text = s[:len(s) - resto]; resto = 0
            else:
                resto -= len(s); ts[-1].text = ''
                if resto: ts.pop()
        last = ts[-1]
        last.set(XS, 'preserve')  # mantém o espaço final que sobrou (ex.: "Bahia, ")
        run = last.getparent()
        nr = copy.deepcopy(run)
        for c in list(nr):
            if c.tag != W + 'rPr': nr.remove(c)
        rpr = nr.find(W + 'rPr')
        if rpr is not None:
            for tag in ('b', 'bCs', 'i', 'iCs'):
                e = rpr.find(W + tag)
                if e is not None: rpr.remove(e)
        nt = etree.SubElement(nr, W + 't'); nt.text = new; nt.set(XS, 'preserve')
        run.addnext(nr)
        feitos.add(pre)
        break
print('alteradas:', len(feitos), 'de', len(EDITS)); print('faltaram:', set(EDITS) - feitos)

# ---------- notas de rodapé: 2 links quebrados (404) e 3 que mudaram de endereço ----------
NOTAS = [
    ('https://www.cert.br/stats/', 'https://stats.cert.br/'),                       # 404 -> nova página de estatísticas
    ('https://new.safernet.org.br/indicadores', 'https://indicadores.safernet.org.br/'),  # 404 -> painel de indicadores
    ('https://developers.cloudflare.com/cloudflare-one/traffic-policies/domain-categories/',
     'https://developers.cloudflare.com/cloudflare-one/traffic-controls/domain-categories/'),
    ('https://urlscan.io/docs/api/', 'https://docs.urlscan.io/pages/api-intro'),
    ('https://github.com/mitchellkrogza/Phishing.Database', 'https://github.com/Phishing-Database/Phishing.Database'),
    ('Acesso em: 21 out. 2026.', AC),  # todos os links das notas foram reabertos em 27/11/2026
]
fn = etree.fromstring(zin.read('word/footnotes.xml'))
cont = {}
for t in fn.iter(W + 't'):
    s = t.text or ''
    for old, new in NOTAS:
        if old in s:
            cont[old] = cont.get(old, 0) + s.count(old); s = s.replace(old, new)
    t.text = s
print('notas:', {k[:45]: v for k, v in cont.items()})
faltou = [o for o, _ in NOTAS if o not in cont]
if faltou: print('NÃO ENCONTRADO NAS NOTAS:', faltou)

# ---------- hiperlinks de verdade em URLs e DOIs ----------
# Sem isso, o leitor de PDF "adivinha" a URL e, quando a linha quebra num hífen
# (ex.: "helping-" / "hackers"), junta as linhas sem o hífen e o link dá 404.
import re
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
RELNS = 'http://schemas.openxmlformats.org/package/2006/relationships'
HL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'
RX_LINK = re.compile(r'https?://[^\s<>]+?(?=[.,;)]?(?:\s|$|>))|(?<=DOI: )10\.\d{4,9}/[^\s]+?(?=\.?(?:\s|$))')

def load_rels(name):
    try: return etree.fromstring(zin.read(name))
    except KeyError: return etree.Element('{%s}Relationships' % RELNS, nsmap={None: RELNS})

def add_rel(rels, url):
    ids = {r.get('Id') for r in rels}
    for r in rels:
        if r.get('Type') == HL and r.get('Target') == url: return r.get('Id')
    n = 1
    while f'rIdLink{n}' in ids: n += 1
    e = etree.SubElement(rels, '{%s}Relationship' % RELNS)
    e.set('Id', f'rIdLink{n}'); e.set('Type', HL); e.set('Target', url); e.set('TargetMode', 'External')
    return f'rIdLink{n}'

def linkify(root, rels, paras_iter):
    total = 0
    for p in paras_iter:
        for r in list(p.iter(W + 'r')):
            if r.getparent().tag == W + 'hyperlink': continue
            for c in r.findall(W + 'lastRenderedPageBreak'): r.remove(c)  # só marca de renderização
            kids = [c for c in r if c.tag != W + 'rPr']
            if len(kids) != 1 or kids[0].tag != W + 't': continue
            s = kids[0].text or ''
            ms = list(RX_LINK.finditer(s))
            if not ms: continue
            base = r.find(W + 'rPr'); parent = r.getparent(); pos = parent.index(r); cur = 0; novos = []
            def run(txt):
                nr = etree.Element(W + 'r')
                if base is not None: nr.append(copy.deepcopy(base))
                t = etree.SubElement(nr, W + 't'); t.text = txt; t.set(XS, 'preserve'); return nr
            for m in ms:
                if m.start() > cur: novos.append(run(s[cur:m.start()]))
                url = m.group(0); alvo = url if url.startswith('http') else 'https://doi.org/' + url
                h = etree.Element(W + 'hyperlink'); h.set('{%s}id' % R, add_rel(rels, alvo)); h.set(W + 'history', '1')
                h.append(run(url)); novos.append(h); cur = m.end(); total += 1
            if cur < len(s): novos.append(run(s[cur:]))
            for k, e in enumerate(novos): parent.insert(pos + k, e)
            parent.remove(r)
    return total

doc_rels = load_rels('word/_rels/document.xml.rels')
fn_rels = load_rels('word/_rels/footnotes.xml.rels')
n_ref = linkify(doc, doc_rels, list(doc.iter(W + 'p'))[ref + 1:])
n_fn = linkify(fn, fn_rels, fn.iter(W + 'p'))
print(f'hiperlinks: {n_ref} nas referências, {n_fn} nas notas')

zout = zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED)
escritos = set()
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == 'word/document.xml':
        data = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml':
        data = etree.tostring(fn, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/_rels/document.xml.rels':
        data = etree.tostring(doc_rels, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/_rels/footnotes.xml.rels':
        data = etree.tostring(fn_rels, xml_declaration=True, encoding='UTF-8', standalone=True)
    escritos.add(it.filename)
    zout.writestr(it, data)
if 'word/_rels/footnotes.xml.rels' not in escritos and len(fn_rels):
    zout.writestr('word/_rels/footnotes.xml.rels',
                  etree.tostring(fn_rels, xml_declaration=True, encoding='UTF-8', standalone=True))
zout.close()
