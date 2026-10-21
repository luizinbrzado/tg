"""Gera os diagramas do TG em SVG (um HTML por diagrama), para render com Edge headless."""
import html, os

OUT = os.path.dirname(os.path.abspath(__file__))
NAVY, BLUE, YEL, GRAY, WHITE, GREEN = '#2c3e50', '#dbe4f3', '#fff1c9', '#f4f6fa', '#ffffff', '#e3f4e1'
E = html.escape


class SVG:
    def __init__(s, w, h):
        s.w, s.h, s.el = w, h, []

    def box(s, x, y, w, h, title, lines=(), fill=BLUE, dash=False, r=10, tsize=22, lsize=17, align='middle', bold=True):
        s.el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{NAVY}" stroke-width="2.5"{" stroke-dasharray=\"10 7\"" if dash else ""}/>')
        cx = x + w / 2 if align == 'middle' else x + 18
        n = len(lines)
        ty = y + h / 2 - (n * (lsize + 7)) / 2 + (tsize * 0.35 if title else 0)
        if title:
            s.el.append(f'<text x="{cx}" y="{ty}" font-size="{tsize}" font-weight="{"bold" if bold else "normal"}" text-anchor="{align if align=="middle" else "start"}">{E(title)}</text>')
            ty += tsize * 0.5 + 10
        for i, l in enumerate(lines):
            s.el.append(f'<text x="{cx}" y="{ty + i * (lsize + 7) + lsize * 0.7}" font-size="{lsize}" text-anchor="{align if align=="middle" else "start"}">{E(l)}</text>')

    def text(s, x, y, t, size=18, anchor='middle', bold=False, italic=False, color=NAVY):
        s.el.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" stroke="white" stroke-width="5" paint-order="stroke" stroke-linejoin="round"{" font-weight=\"bold\"" if bold else ""}{" font-style=\"italic\"" if italic else ""}>{E(t)}</text>')

    def arrow(s, pts, label=None, lx=None, ly=None, dash=False, both=False, anchor='middle'):
        d = 'M ' + ' L '.join(f'{x} {y}' for x, y in pts)
        s.el.append(f'<path d="{d}" fill="none" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#a)"{" marker-start=\"url(#b)\"" if both else ""}{" stroke-dasharray=\"9 6\"" if dash else ""}/>')
        if label:
            if lx is None:
                (x1, y1), (x2, y2) = pts[0], pts[-1]
                lx, ly = (x1 + x2) / 2 + 10, (y1 + y2) / 2
            s.el.append(f'<text x="{lx}" y="{ly}" font-size="16" fill="#555" stroke="white" stroke-width="5" paint-order="stroke" text-anchor="{anchor}" font-style="italic">{E(label)}</text>')

    def line(s, pts, dash=False):
        d = 'M ' + ' L '.join(f'{x} {y}' for x, y in pts)
        s.el.append(f'<path d="{d}" fill="none" stroke="{NAVY}" stroke-width="2"{" stroke-dasharray=\"8 6\"" if dash else ""}/>')

    def ellipse(s, cx, cy, rx, ry, t, fill=BLUE, size=19):
        s.el.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{NAVY}" stroke-width="2.5"/>')
        parts = t.split('\n')
        for i, p in enumerate(parts):
            s.text(cx, cy + 7 + (i - (len(parts) - 1) / 2) * 24, p, size)

    def actor(s, x, y, name):
        s.el.append(f'<g stroke="{NAVY}" stroke-width="3" fill="none"><circle cx="{x}" cy="{y}" r="22"/><line x1="{x}" y1="{y+22}" x2="{x}" y2="{y+80}"/>'
                    f'<line x1="{x-35}" y1="{y+42}" x2="{x+35}" y2="{y+42}"/><line x1="{x}" y1="{y+80}" x2="{x-28}" y2="{y+125}"/><line x1="{x}" y1="{y+80}" x2="{x+28}" y2="{y+125}"/></g>')
        s.text(x, y + 155, name, 21, bold=True)

    def diamond(s, cx, cy, w, h, lines):
        s.el.append(f'<polygon points="{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}" fill="{YEL}" stroke="{NAVY}" stroke-width="2.5"/>')
        for i, l in enumerate(lines):
            s.text(cx, cy + 7 + (i - (len(lines) - 1) / 2) * 26, l, 20, bold=True)

    def save(s, name):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" font-family="Arial, Helvetica, sans-serif" fill="{NAVY}">'
               f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{NAVY}"/></marker>'
               f'<marker id="b" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{NAVY}"/></marker></defs>'
               f'<rect width="100%" height="100%" fill="white"/>' + ''.join(s.el) + '</svg>')
        with open(os.path.join(OUT, name + '.html'), 'w', encoding='utf-8') as f:
            f.write(f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:#fff}}</style></head><body>{svg}</body></html>')
        print(name, s.w, s.h)


# ── Figura 1: arquitetura ─────────────────────────────────────────────────────
a = SVG(1600, 1120)
for x, n in ((560, 'Criador'), (800, 'Visitante'), (1040, 'Revisor (admin)')):
    a.box(x - 105, 20, 210, 54, n, fill=WHITE, tsize=20)
a.box(30, 105, 1540, 820, '', fill='#fbfcfe', dash=True)
a.text(55, 140, 'Docker Compose', 20, anchor='start', bold=True, italic=True)
a.box(430, 160, 740, 100, 'Frontend - React + TypeScript (nginx)', ['login, dashboard, detalhe, preview com fricção adaptativa, revisão de denúncias'])
for x in (560, 800, 1040):
    a.arrow([(x, 74), (x, 160)])
a.box(430, 330, 740, 100, 'API REST - Node.js + Express', ['autenticação JWT · links · denúncias · administração · limite por IP'])
a.arrow([(800, 260), (800, 330)], 'HTTP/REST (/api)', 815, 302, anchor='start')
a.box(1240, 330, 300, 100, 'Redis 7', ['fila BullMQ · limitador por IP'], fill=YEL)
a.arrow([(1170, 380), (1240, 380)], 'enfileira', 1205, 370)
a.box(430, 500, 740, 170, 'Worker de análise (BullMQ)', [
    '1. segue a cadeia sem executar JavaScript (HTTP 3xx e meta refresh, até 15 hops)',
    '2. por hop: VirusTotal em série; demais fontes em paralelo',
    '3. soma saturada em 100 + piso por evidência; score final = máximo entre hops'], fill=YEL)
a.arrow([(1390, 430), (1390, 470), (1100, 470), (1100, 500)], 'consome job', 1250, 462)
a.box(1240, 560, 300, 130, 'PostgreSQL 16', ['usuarios · links · hops · denuncias', 'analises · alertas · cache_externo'], fill=BLUE)
a.arrow([(1170, 405), (1205, 405), (1205, 600), (1240, 600)], None)
a.text(1212, 520, 'persiste', 16, anchor='start', italic=True, color='#555')
a.arrow([(1170, 640), (1240, 640)], 'grava', 1205, 628)
a.box(60, 330, 300, 100, 'migrate (job)', ['cria o esquema no PostgreSQL'], fill=WHITE, tsize=20)
a.box(60, 500, 300, 170, 'Ferramentas (perfil tools)', ['pipeline (Python): coleta, captura,', 'anotação, análise A/B, dataset', 'collect: avalia URLs pela API'], fill=GREEN, tsize=20)
a.arrow([(360, 600), (395, 600), (395, 410), (430, 410)], None)
a.text(388, 470, 'envia URLs', 16, anchor='end', italic=True, color='#555')
a.text(388, 490, 'à API', 16, anchor='end', italic=True, color='#555')
a.box(430, 760, 1110, 140, '', fill=GRAY, dash=True)
a.text(985, 790, 'Fontes de análise (por hop)', 20, bold=True)
srcs = ['VirusTotal', 'Google Safe Browsing', 'urlscan.io', 'PhishTank + URLhaus', 'WHOIS / TLS', 'Léxico BR (local)']
for i, t in enumerate(srcs):
    a.box(445 + i * 182, 810, 170, 70, t, fill=WHITE, tsize=14)
a.arrow([(800, 670), (800, 760)], 'consulta', 815, 725, anchor='start')
a.box(60, 980, 640, 110, 'Fontes públicas usadas na coleta do dataset', ['PhishStats · urlscan.io · Phishing.Database · OpenPhish · Tranco'], fill=WHITE, dash=True, tsize=19)
a.arrow([(210, 980), (210, 670)], 'coleta', 225, 830, anchor='start')
a.box(760, 980, 780, 110, 'Saídas', ['dashboard e preview para o usuário · lupa_br_dataset.csv (pacote do dataset)'], fill=WHITE, dash=True, tsize=19)
a.save('fig1_arquitetura')

# ── Figura 2: casos de uso ────────────────────────────────────────────────────
u = SVG(1760, 1000)
u.box(330, 30, 1080, 940, '', fill=WHITE, r=4)
u.text(870, 72, 'Sistema Lupa', 24, bold=True)
cri = [(575, 150, 'Cadastrar-se / entrar'), (575, 250, 'Criar link encurtado'), (575, 350, 'Visualizar dashboard'),
       (575, 450, 'Ver detalhe e reanalisar link'), (575, 550, 'Remover link')]
vis = [(1155, 230, 'Acessar link curto'), (1155, 340, 'Visualizar preview com\nfricção adaptativa'), (1155, 455, 'Prosseguir ou voltar'),
       (1155, 570, 'Reportar link suspeito\n(qualquer nível de risco)')]
rev = [(870, 850, 'Revisar denúncias\n(confirmar ou descartar)')]
u.actor(140, 250, 'Criador')
u.actor(1590, 330, 'Visitante')
u.actor(140, 750, 'Revisor (admin)')
for x, y, t in cri:
    u.ellipse(x, y, 205, 42, t, fill=BLUE, size=18)
    u.line([(180, 340), (x - 205, y)])
for x, y, t in vis:
    u.ellipse(x, y, 205, 48, t, fill=YEL, size=18)
    u.line([(1550, 420), (x + 205, y)])
for x, y, t in rev:
    u.ellipse(x, y, 230, 52, t, fill=GREEN, size=18)
    u.line([(180, 840), (x - 230, y)])
u.text(870, 960, '"Configurar alertas", previsto no projeto, não foi implementado (trabalho futuro).', 16, italic=True, color='#555')
u.save('fig2_casos_de_uso')

# ── Figura 3: fluxo por hop ───────────────────────────────────────────────────
f = SVG(1300, 1640)
f.ellipse(560, 60, 150, 42, 'Início', fill=BLUE, size=24)
f.box(320, 140, 480, 90, 'Recebe a URL do link', ['hop = 1 · URL atual = URL original'], fill=WHITE)
f.arrow([(560, 102), (560, 140)])
f.box(290, 280, 540, 100, 'Segue o redirecionamento (sem JavaScript)', ['HTTP 3xx e meta refresh · TLS inválido é registrado', 'e a cadeia continua · limite de 15 hops'], fill=WHITE)
f.arrow([(560, 230), (560, 280)])
f.box(320, 430, 480, 80, 'Registra o hop N', ['URL · status HTTP · domínio'], fill=WHITE)
f.arrow([(560, 380), (560, 430)])
f.box(250, 560, 620, 80, 'VirusTotal (em série, por limite de taxa)', [], fill=YEL, tsize=20)
f.arrow([(560, 510), (560, 560)])
f.box(110, 690, 900, 170, '', fill=YEL)
f.text(560, 722, 'Demais fontes em paralelo (mesmo hop)', 21, bold=True)
for i, t in enumerate(['Safe Browsing', 'urlscan.io', 'PhishTank + URLhaus', 'WHOIS / TLS', 'Léxico BR']):
    f.box(130 + i * 175, 750, 160, 80, t, fill=WHITE, tsize=14)
f.arrow([(560, 640), (560, 690)])
f.box(290, 910, 540, 80, 'Soma das fontes, saturada em 100', ['(score aditivo do hop)'], fill=WHITE)
f.arrow([(560, 860), (560, 910)])
f.box(250, 1040, 620, 100, 'Aplica o piso por evidência definitiva', ['Safe Browsing, PhishTank ou URLhaus ativo: ≥ 80', 'urlscan "malicious": ≥ 50'], fill=GREEN)
f.arrow([(560, 990), (560, 1040)])
f.diamond(560, 1250, 420, 170, ['O hop atual é o', 'destino final?'])
f.arrow([(560, 1140), (560, 1165)])
f.arrow([(770, 1250), (1180, 1250), (1180, 330), (830, 330)], None)
f.text(1165, 590, 'hop = hop + 1;', 18, anchor='end', italic=True, color='#555')
f.text(1165, 616, 'URL atual = destino', 18, anchor='end', italic=True, color='#555')
f.text(800, 1238, 'Não', 20, bold=True)
f.box(250, 1390, 620, 90, 'Score final = máximo entre os hops', ['destaca o pior hop · nível: baixo < 50, alto 50-79, crítico ≥ 80'], fill=WHITE)
f.arrow([(560, 1335), (560, 1390)])
f.text(580, 1370, 'Sim', 20, anchor='start', bold=True)
f.ellipse(560, 1570, 150, 42, 'Fim', fill=BLUE, size=24)
f.arrow([(560, 1480), (560, 1528)])
f.save('fig3_fluxo_por_hop')

# ── Diagrama entidade-relacionamento ──────────────────────────────────────────
er = SVG(1600, 1060)
T = {
    'usuarios': (60, 80, ['PK id', 'email', 'nome', 'password_hash', 'papel (usuario | admin)', 'criado_em']),
    'links': (610, 80, ['PK id', 'FK usuario_id (opcional)', 'slug', 'url_original', 'status', 'score_final', 'composicao_score (JSONB)', 'erro_mensagem', 'criado_em · analisado_em']),
    'hops': (1160, 80, ['PK id', 'FK link_id', 'sequencia', 'url · dominio', 'status_http', 'score_parcial', 'analise (JSONB)', 'criado_em']),
    'denuncias': (610, 610, ['PK id', 'FK link_id', 'sessao_anonima (HMAC)', 'motivo · vetor · descricao', 'status', 'FK revisado_por', 'revisado_em · criado_em']),
    'analises': (1160, 610, ['PK id', 'FK link_id', 'tipo (prosseguir, voltar...)', 'iniciado_em · finalizado_em', 'duracao_ms']),
    'alertas': (60, 610, ['PK id', 'FK link_id', 'FK usuario_id', 'tipo · mensagem', 'criado_em', '(tabela sem uso)']),
    'cache_externo': (60, 880, ['PK id', 'fonte · chave_consulta', 'resposta (JSONB) · expira_em']),
}
for name, (x, y, cols) in T.items():
    h = 50 + len(cols) * 30
    er.box(x, y, 380, h, '', fill=WHITE, r=6)
    er.el.append(f'<rect x="{x}" y="{y}" width="380" height="46" rx="6" fill="{BLUE}" stroke="{NAVY}" stroke-width="2.5"/>')
    er.text(x + 190, y + 31, name, 22, bold=True)
    for i, c in enumerate(cols):
        er.text(x + 16, y + 75 + i * 30, c, 17, anchor='start', bold=c.startswith('PK'), italic=c.startswith('('))
def rel(pts, a, b, la, lb):
    er.line(pts)
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    er.text(la[0], la[1], a, 18, bold=True)
    er.text(lb[0], lb[1], b, 18, bold=True)
rel([(440, 160), (610, 160)], '1', 'N', (460, 150), (590, 150))           # usuarios-links
rel([(990, 160), (1160, 160)], '1', 'N', (1010, 150), (1140, 150))       # links-hops
rel([(800, 400), (800, 610)], '1', 'N', (815, 425), (815, 600))          # links-denuncias
rel([(950, 400), (950, 520), (1350, 520), (1350, 610)], '1', 'N', (965, 425), (1365, 600))  # links-analises
rel([(650, 400), (650, 520), (250, 520), (250, 610)], '1', 'N', (665, 425), (265, 600))     # links-alertas
rel([(120, 310), (120, 610)], '1', 'N', (135, 335), (135, 600))          # usuarios-alertas
rel([(400, 310), (400, 470), (560, 470), (560, 800), (610, 800)], '1', 'N', (415, 335), (595, 790))  # usuarios-denuncias (revisor)
er.text(470, 465, 'revisado_por', 15, anchor='start', italic=True, color='#555')
er.text(1170, 1010, 'cache_externo guarda as respostas das fontes externas, sem relação com as demais tabelas.', 16, anchor='middle', italic=True, color='#555')
er.save('fig_er')

# ── Diagrama de sequência ─────────────────────────────────────────────────────
sq = SVG(1700, 1240)
lanes = [('Criador', 115), ('Frontend', 325), ('API', 535), ('PostgreSQL', 745), ('Fila (Redis)', 955), ('Worker', 1165), ('Fontes externas', 1375), ('Visitante', 1585)]
X = dict(lanes)
for n, x in lanes:
    sq.box(x - 95, 20, 190, 56, n, fill=YEL if n in ('Worker', 'Fila (Redis)') else BLUE, tsize=18)
    sq.line([(x, 76), (x, 1210)], dash=True)
msgs = [
    ('Criador', 'Frontend', 'informa a URL longa'),
    ('Frontend', 'API', 'POST /links'),
    ('API', 'PostgreSQL', 'grava link (pendente)'),
    ('API', 'Fila (Redis)', 'enfileira análise'),
    ('API', 'Frontend', 'slug e link curto'),
    ('Fila (Redis)', 'Worker', 'entrega o job'),
    ('Worker', 'Worker', 'segue a cadeia (até 15 hops)'),
    ('Worker', 'Fontes externas', 'consulta as 6 fontes (por hop)'),
    ('Fontes externas', 'Worker', 'respostas (com cache)'),
    ('Worker', 'PostgreSQL', 'grava hops, score e nível'),
    ('Visitante', 'API', 'GET /:slug (clica no link curto)'),
    ('API', 'Visitante', 'redireciona para /preview/:slug'),
    ('Visitante', 'Frontend', 'abre a página de preview'),
    ('Frontend', 'API', 'GET /links/:slug (até concluir)'),
    ('API', 'PostgreSQL', 'consulta resultado'),
    ('API', 'Frontend', 'score, fontes e cadeia'),
    ('Frontend', 'Visitante', 'tela crítico / alto / baixo'),
]
y = 120
for i, (a_, b_, t) in enumerate(msgs, 1):
    x1, x2 = X[a_], X[b_]
    if a_ == b_:
        sq.arrow([(x1, y), (x1 + 60, y), (x1 + 60, y + 30), (x1 + 5, y + 30)])
        sq.text(x1 + 70, y + 20, f'{i}. {t}', 16, anchor='start')
        y += 75
        continue
    back = x2 < x1
    sq.arrow([(x1, y), (x2 + (8 if back else -8), y)], dash=t.startswith(('slug', 'respostas', 'redireciona', 'score, fontes', 'tela')))
    sq.text((x1 + x2) / 2, y - 10, f'{i}. {t}', 16)
    y += 64
    if i == 10:
        sq.line([(30, y - 20), (1610, y - 20)], dash=True)
        sq.text(40, y, 'depois: acesso pelo visitante', 15, anchor='start', italic=True, color='#555')
        y += 20
sq.save('fig_sequencia')
