"""Aplica as correções do orientador (09/11/2026) ao TG v3 -> v4, direto no document.xml."""
import re, sys, html

SRC = sys.argv[1]  # document.xml (v3 descompactado)
DST = sys.argv[2]
s = open(SRC, encoding='utf-8').read()
log = []

def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def paras(x):
    return [(m.start(), m.end()) for m in re.finditer(r'<w:p[ >].*?</w:p>', x, flags=re.S)]

T_RE = re.compile(r'(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)')

def ptext(p):
    return ''.join(html.unescape(m.group(2)) for m in T_RE.finditer(p))

def replace_span(p, a, b, new):
    """Substitui o trecho [a,b) do texto do parágrafo p por new, preservando a formatação do 1o run atingido."""
    ts = list(T_RE.finditer(p))
    pos = 0; segs = []
    for m in ts:
        t = html.unescape(m.group(2)); segs.append((m, pos, pos + len(t), t)); pos += len(t)
    assert b > a
    out = []; done = False
    for m, s0, s1, t in segs:
        if not (s0 < b and s1 > a):
            continue
        if not done:
            nt = t[:a - s0] + new + (t[b - s0:] if b <= s1 else '')
            done = True
        else:
            nt = t[b - s0:] if b < s1 else ''
        out.append((m, nt))
    assert done
    res = []; last = 0
    for m, nt in out:
        res.append(p[last:m.start()])
        res.append('<w:t xml:space="preserve">' + esc(nt) + '</w:t>')
        last = m.end()
    res.append(p[last:])
    return ''.join(res)

def sub_text(old, new, count=1, where=None):
    """Troca old por new no texto (pode atravessar runs). count = nº esperado de parágrafos."""
    global s
    hits = 0
    for (a, b) in reversed(paras(s)):
        p = s[a:b]; t = ptext(p)
        if old in t and (where is None or where in t):
            i = t.index(old)
            p2 = replace_span(p, i, i + len(old), new)
            s = s[:a] + p2 + s[b:]; hits += 1
    assert hits == count, f'{old[:60]!r}: {hits} ocorrências (esperado {count})'
    log.append(f'OK  {old[:70]!r} -> {new[:70]!r} ({hits}x)')

def find_para(contains):
    for (a, b) in paras(s):
        if contains in ptext(s[a:b]):
            return a, b
    raise KeyError(contains)

# ---------------- Item 2: nome da faculdade ----------------
sub_text('DR. ARCHIMEDES LAMOGLIA', 'DR. ARCHIMEDES LAMMOGLIA', count=2)

# ---------------- Item 1: palavras-chave ----------------
sub_text(' encurtador de URL; phishing; threat intelligence; cadeia de redirecionamento; modelo de ameaças brasileiro.',
         ' encurtador de URL; phishing; threat intelligence.')
sub_text(' URL shortener; phishing; threat intelligence; redirection chain; Brazilian threat model.',
         ' URL shortener; phishing; threat intelligence.')

# ---------------- Item 10: Conceitos-chave ----------------
sub_text('1.1 Conceitos chave', '1.1 Conceitos-chave', count=2)  # título e entrada do sumário
sub_text('apresentam-se os conceitos chave', 'apresentam-se os conceitos-chave')

# ---------------- Item 3: Considerações finais ----------------
a, b = None, None
for (x, y) in paras(s):
    if ptext(s[x:y]) == '3.5 Considerações finais':
        a, b = x, y
p = s[a:b]
p = re.sub(r'<w:pPr>.*?</w:pPr>', '<w:pPr><w:pStyle w:val="Ttulo1"/><w:pageBreakBefore/></w:pPr>', p, count=1, flags=re.S)
p = replace_span(p, 0, len('3.5 Considerações finais'), 'CONSIDERAÇÕES FINAIS')
s = s[:a] + p + s[b:]
log.append('OK  3.5 Considerações finais -> CONSIDERAÇÕES FINAIS (Título 1, nova página)')
sub_text('as ameaças à validade, os trabalhos futuros e as considerações finais.',
         'as ameaças à validade e os trabalhos futuros. As considerações finais retomam as questões norteadoras e encerram o trabalho.')

# ---------------- Item 5: referências ao PTG ----------------
sub_text('Os tetos de cada fonte implementados diferem dos pesos do Quadro 3 do projeto (VirusTotal 30, urlscan 15 e listas comunitárias 10): a própria figura de protótipo do projeto já exibia os tetos 25/20/20/15/15/10, adotados na implementação. A soma dos tetos é 105 e o score é limitado a 100. Os pesos foram definidos a priori e não foram calibrados com o dataset, ao contrário do que o projeto previa.',
         'Os tetos de cada fonte foram revisados em relação ao planejamento inicial, e os valores adotados são os da Tabela 3: VirusTotal 25, Google Safe Browsing 20, urlscan.io 20, PhishTank/URLhaus 15, léxico brasileiro 15 e WHOIS/SSL 10. A soma dos tetos é 105 e o score é limitado a 100. Os pesos foram definidos a priori, antes da coleta do experimento, e não foram calibrados com o dataset.')
sub_text('Duas diferenças em relação ao projeto merecem registro: o texto do PTG previa "confirmação digitada" no risco crítico, mas a figura do próprio projeto mostrava o bloqueio sem botão de prosseguir, que foi o comportamento implementado; e a camada de "repositórios" prevista não foi criada, pois o acesso ao banco ficou nos serviços.',
         'Duas diferenças em relação ao planejamento inicial merecem registro: no risco crítico, previa-se uma confirmação digitada, mas adotou-se o bloqueio sem botão de prosseguir, que protege o usuário independentemente da leitura do aviso; e a camada de "repositórios" prevista não foi criada, pois o acesso ao banco ficou nos serviços.')
sub_text('O esquema de anotação segue o Quadro 5 do projeto (Tabela 7).',
         'O esquema de anotação adotado é apresentado na Tabela 7.')

# ---------------- Item 6: regra de piso definida antes da coleta ----------------
sub_text('que só eleva o score e nunca o reduz. O score aditivo puro continua registrado para o experimento.',
         'que só eleva o score e nunca o reduz. O score aditivo puro continua registrado para o experimento. A regra foi definida durante o desenvolvimento, em 07/10/2026, antes da coleta do experimento (14 a 17/10/2026), e nenhum parâmetro do algoritmo, incluindo tetos e pisos, foi alterado durante ou depois dela (seção 2.3.5).')
sub_text('com o cache das fontes externas zerado antes do início e sem alteração do algoritmo durante a coleta.',
         'com o cache das fontes externas zerado antes do início. Os tetos e a regra de piso (seção 2.3.2) foram definidos antes da coleta, e nenhum parâmetro do algoritmo foi alterado durante ou depois dela.')

# ---------------- Item 7: seis fontes ----------------
sub_text('integrando ao menos cinco fontes de threat intelligence (VirusTotal, Google Safe Browsing, urlscan.io, PhishTank e URLhaus),',
         'integrando seis fontes de análise (VirusTotal, Google Safe Browsing, urlscan.io, PhishTank/URLhaus, WHOIS/SSL e um modelo léxico brasileiro),')
sub_text('As ferramentas e referências do Capítulo I foram utilizadas da seguinte forma:',
         'O Lupa analisa cada hop com seis fontes: VirusTotal, Google Safe Browsing, urlscan.io, PhishTank/URLhaus, WHOIS/SSL e o modelo léxico brasileiro (seção 2.3.3). PhishTank e URLhaus são tratadas como uma única fonte composta, pois ambas são bases comunitárias de URLs verificadas e dividem o mesmo teto no score. As ferramentas e referências do Capítulo I foram utilizadas da seguinte forma:')

# ---------------- Item 9: P95 ----------------
sub_text('medidos sobre os quatro grupos de 300 URLs.',
         'medidos sobre os quatro grupos de 300 URLs. O tempo de análise é medido pelo percentil 95 (P95), ou seja, o tempo dentro do qual 95% das URLs foram analisadas.')
sub_text('e a Tabela 11 compara os resultados com as metas do projeto.',
         'e a Tabela 11 compara os resultados com as metas do projeto. Na Tabela 10, a coluna P95 é o tempo de análise no percentil 95, ou seja, 95% das URLs do grupo foram analisadas em até esse tempo.')

# ---------------- Item 8: decomposição da acurácia ----------------
sub_text('61,5% (544 de 884); 63,5% só nos grupos BR',
         '61,5% (544 de 884): benignas 99,8% (484 de 485) e maliciosas 15,0% (60 de 399); 63,5% só nos grupos BR')
sub_text('popular (0 de 78) e iniciais (0 de 127).',
         'popular (0 de 78) e iniciais (0 de 127). A acurácia geral de 61,5% (Tabela 11) reúne dois comportamentos opostos: o sistema acertou 99,8% das benignas analisáveis (484 de 485) e apenas 15,0% das maliciosas (60 de 399).')

# ---------------- Item 11: fonte primária (FBSP/Datafolha) ----------------
sub_text('cerca de 24 milhões de brasileiros foram vítimas de golpes envolvendo Pix ou boletos falsos, com prejuízo estimado em quase R$ 29 bilhões',
         'cerca de 24 milhões de brasileiros (14,3% da população com 16 anos ou mais) foram vítimas de golpes envolvendo Pix ou boletos falsos, com prejuízo estimado em R$ 28,8 bilhões (Fórum Brasileiro de Segurança Pública, 2025)')
sub_text('entre julho de 2024 e junho de 2025, com prejuízo estimado em quase R$ 29 bilhões.',
         'entre julho de 2024 e junho de 2025, com prejuízo estimado em R$ 28,8 bilhões (Fórum Brasileiro de Segurança Pública, 2025).')
a, b = find_para('CRUZ, L. P.')
ref = s[a:b]
nova = re.sub(r'<w:t[^>]*>[^<]*</w:t>', '<w:t xml:space="preserve">' + esc(
    'FÓRUM BRASILEIRO DE SEGURANÇA PÚBLICA. Pesquisa de vitimização e percepção sobre violência e segurança pública 2025: '
    'um olhar sobre crime patrimonial e violência. Pesquisa realizada pelo Instituto de Pesquisas Datafolha. [S. l.]: FBSP, ago. 2025. '
    'Disponível em: https://publicacoes.forumseguranca.org.br/handle/fbsp/283. Acesso em: 9 nov. 2026.') + '</w:t>', ref, count=1)
nova = re.sub(r' w14:paraId="[^"]*"', '', nova)
s = s[:b] + nova + s[b:]
log.append('OK  referência FBSP inserida após CRUZ')

# ---------------- Item 4: Quadros x Tabelas ----------------
QUADRO = {1: 1, 2: 2, 5: 3, 7: 4, 8: 5, 9: 6}
TABELA = {3: 1, 4: 2, 6: 3, 10: 4, 11: 5, 12: 6, 13: 7, 14: 8}
ART = {'a': 'o', 'A': 'O', 'na': 'no', 'Na': 'No', 'da': 'do', 'Da': 'Do', 'pela': 'pelo', 'à': 'ao', 'À': 'Ao'}

def novo(n):
    return ('Quadro', QUADRO[n]) if n in QUADRO else ('Tabela', TABELA[n])

ref_re = re.compile(r'(?:\b(a|A|na|Na|da|Da|pela|à|À) )?\bTabelas? (\d+)(?: e (\d+))?')

def renum(t):
    def f(m):
        art, n1, n2 = m.group(1), int(m.group(2)), m.group(3)
        k1, v1 = novo(n1)
        pre = ((ART[art] if k1 == 'Quadro' else art) + ' ') if art else ''
        if n2 is None:
            return f'{pre}{k1} {v1}'
        k2, v2 = novo(int(n2))
        if k1 == k2:
            return f'{pre}{k1}s {v1} e {v2}'
        raise ValueError('referência mista: ' + m.group(0))
    return ref_re.sub(f, t)

n_ref = 0
for (a, b) in reversed(paras(s)):
    p = s[a:b]; t = ptext(p)
    if 'Tabela' not in t:
        continue
    ms = list(ref_re.finditer(t))
    for m in reversed(ms):
        new = renum(m.group(0))
        if new != m.group(0):
            p = replace_span(p, m.start(), m.end(), new); n_ref += 1
            log.append(f'REN {m.group(0)!r} -> {new!r}   | {t[max(0,m.start()-50):m.end()+40]!r}')
    s = s[:a] + p + s[b:]
log.append(f'OK  {n_ref} referências/legendas renumeradas')

# Lista de Quadros (antes da Lista de Tabelas) e Lista de Tabelas reordenada
a_lt, b_lt = None, None
for (x, y) in paras(s):
    if ptext(s[x:y]) == 'LISTA DE TABELAS':
        a_lt, b_lt = x, y; break
items = []
pos = b_lt
for (x, y) in paras(s):
    if x < b_lt: continue
    t = ptext(s[x:y])
    if t.startswith('Quadro ') or t.startswith('Tabela '):
        items.append((x, y, t)); continue
    break
head = s[a_lt:b_lt]
item_xml = s[items[0][0]:items[0][1]]
def mk_item(text):
    return re.sub(r'<w:t[^>]*>[^<]*</w:t>', '<w:t xml:space="preserve">' + esc(text) + '</w:t>', re.sub(r' w14:paraId="[^"]*"', '', item_xml), count=1)
def num(t): return int(re.match(r'\w+ (\d+)', t).group(1))
quadros = sorted([t for *_, t in items if t.startswith('Quadro')], key=num)
tabelas = sorted([t for *_, t in items if t.startswith('Tabela')], key=num)
assert len(quadros) == 6 and len(tabelas) == 8, (quadros, tabelas)
bloco = (head.replace('LISTA DE TABELAS', 'LISTA DE QUADROS').replace(re.search(r' w14:paraId="[^"]*"', head).group(0), '')
         + ''.join(mk_item(t) for t in quadros) + head + ''.join(mk_item(t) for t in tabelas))
s = s[:a_lt] + bloco + s[items[-1][1]:]
log.append('OK  LISTA DE QUADROS (6) criada; LISTA DE TABELAS com 8')

# Tabelas numéricas com laterais abertas (norma IBGE); quadros continuam fechados
def table_after(caption_start):
    i = s.index('<w:tbl>', caption_start); return i, s.index('</w:tbl>', i) + 8
n_open = 0
cur = s.index('>SUMÁRIO<')
while True:
    nxt = None
    for (x, y) in paras(s):
        if x > cur and re.match(r'Tabela \d+: ', ptext(s[x:y])):
            nxt = (x, y); break
    if not nxt: break
    x, y = nxt
    if True:
        i, j = table_after(y)
        cur = i
        tb = s[i:j]
        tb = tb.replace('<w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>', '<w:left w:val="nil"/>', 1)
        tb = tb.replace('<w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>', '<w:right w:val="nil"/>', 1)
        L = '<w:left w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
        R = '<w:right w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
        def fix_row(mr):
            r = mr.group(0)
            cells = list(re.finditer(r'<w:tc>.*?</w:tc>', r, flags=re.S))
            parts = []; last = 0
            for k, c in enumerate(cells):
                ct = c.group(0)
                if k == 0: ct = ct.replace(L, '<w:left w:val="nil"/>', 1)
                if k == len(cells) - 1: ct = ct.replace(R, '<w:right w:val="nil"/>', 1)
                parts.append(r[last:c.start()]); parts.append(ct); last = c.end()
            parts.append(r[last:])
            return ''.join(parts)
        tb = re.sub(r'<w:tr[ >].*?</w:tr>', fix_row, tb, flags=re.S)
        s = s[:i] + tb + s[j:]; n_open += 1
log.append(f'OK  {n_open} tabelas com laterais abertas')

# ---------------- Item 12: siglas usadas uma vez ou nenhuma ----------------
if '--siglas' in sys.argv:  # siglas usadas uma única vez passam a vir por extenso no texto
    sub_text('Aumento de FP causado pelo léxico', 'Aumento de falsos positivos causado pelo léxico')
    sub_text('Ética e LGPD.', 'Ética e Lei Geral de Proteção de Dados Pessoais (LGPD).')
    sub_text('Explicação local do score (SHAP)', 'Explicação local do score (SHapley Additive exPlanations, SHAP)')
    sub_text('Como recomenda o modelo de TG da instituição', 'Como recomenda o modelo de trabalho de graduação da instituição')

def heading1(text):
    for (x, y) in paras(s):
        if 'w:val="Ttulo1"' in s[x:y] and ptext(s[x:y]) == text:
            return x
    raise KeyError(text)
body_start = heading1('INTRODUÇÃO'); body_end = heading1('REFERÊNCIAS')
corpo = ' '.join(ptext(s[x:y]) for (x, y) in paras(s) if body_start <= x < body_end)
REMOVE_SIGLAS = '--siglas' in sys.argv
remover = []
a_sig = s.index('>LISTA DE SIGLAS<')
for (x, y) in paras(s):
    if x < a_sig: continue
    t = ptext(s[x:y])
    if t == 'SUMÁRIO': break
    m = re.match(r'(\S+) - ', t)
    if not m: continue
    sig = m.group(1)
    n = len(re.findall(r'(?<![\w.-])' + re.escape(sig) + r'(?![\w-])', corpo))
    log.append(f'SIG {sig}: {n} uso(s) no corpo')
    if n <= 1 and REMOVE_SIGLAS:
        remover.append((x, y, sig))
for x, y, sig in reversed(remover):
    s = s[:x] + s[y:]
log.append('OK  siglas removidas: ' + ', '.join(sg for *_, sg in remover))

open(DST, 'w', encoding='utf-8').write(s)
open(DST + '.log', 'w', encoding='utf-8').write('\n'.join(log))
print('\n'.join(log))
