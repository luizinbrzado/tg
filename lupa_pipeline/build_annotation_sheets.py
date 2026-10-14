"""
build_annotation_sheets.py — Gera o material de anotação do Lupa-BR Dataset (Quadro 5 do PTG).

O que sai em lupa_pipeline/anotacao/:
  anotacao_anotador_A.xlsx / _B.xlsx   mesma amostra de 120 URLs, ordem diferente, para anotação INDEPENDENTE e às cegas
  gabarito_NAO_DISTRIBUIR.csv          grupo, rótulo de origem e sugestões automáticas de cada item da amostra (não entregar a quem anota)
  dataset_auto_anotado.csv             as 1.200 URLs com todos os campos que NÃO precisam de gente (ver docs/anotacao.md)

Amostra (10% de 1.200 = 120, estratificada, seed fixa): 60 maliciosas (30 BR + 30 internacionais; 20 vivas + 10 fora do ar em cada) e
60 benignas (30 BR: 15 institucional_dificil + 15 outras; 30 internacionais). As benignas funcionam como controle contra o viés de
"tudo é golpe". Quem anota NÃO vê o grupo, o rótulo de origem, as sugestões automáticas nem a pontuação do Lupa.

Segurança: as URLs aparecem como texto (nunca como link) e o texto da página é lido sem executar JavaScript. Células de texto são
gravadas como texto puro (uma página não pode injetar fórmula no Excel).

Uso (dentro do Docker; antes, gerar o léxico com scripts/export-lexical.ts):
  docker compose run --rm pipeline lupa_pipeline.build_annotation_sheets
"""

import csv
import gzip
import json
import os
import random
import re
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation

from . import annotation as an
from . import config, content, features

BASE = os.path.dirname(__file__)
EXP = os.path.join(BASE, "experimento")
OUT = os.path.join(BASE, "anotacao")
SEED = 42
GRUPOS = {"mal_br": "mal_br_300.csv", "mal_intl": "mal_intl_300.csv", "ben_br": "ben_br_300.csv", "ben_intl": "ben_intl_300.csv"}


def _read(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _alive(r: dict) -> bool:
    return (r.get("url_alive_at_capture") or "").lower() in ("true", "1")


def _pick(rng: random.Random, pool: list[dict], n: int, prefer=lambda r: True, n_prefer: int | None = None) -> list[dict]:
    """n itens; se n_prefer for dado, tenta n_prefer que satisfazem `prefer` e completa com o resto."""
    if n_prefer is None:
        return rng.sample(pool, min(n, len(pool)))
    a = [r for r in pool if prefer(r)]
    b = [r for r in pool if not prefer(r)]
    pick = rng.sample(a, min(n_prefer, len(a)))
    pick += rng.sample(b, min(n - len(pick), len(b)))
    if len(pick) < n:  # faltou: completa com o que sobrou de `a`
        resto = [r for r in a if r not in pick]
        pick += rng.sample(resto, min(n - len(pick), len(resto)))
    return pick


def _trecho(html: str) -> tuple[str, str]:
    """(título, trecho do texto visível) da página, sem executar nada."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    titulo = soup.title.get_text(" ", strip=True) if soup.title else ""
    texto, _ = content._visible_text(html)
    return titulo[:120], re.sub(r"\s+", " ", texto)[:300]


def _html_do_snapshot(sha: str) -> str:
    path = os.path.join(content.SNAPSHOT_DIR, sha[:16] + ".html.gz")
    try:
        with gzip.open(path, "rb") as f:
            return f.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def _put(ws, row: int, col: int, value, **fmt):
    """Grava SEMPRE como texto (data_type 's'): '=...' vindo de uma página não vira fórmula."""
    c = ws.cell(row=row, column=col, value=value)
    if isinstance(value, str):
        c.data_type = "s"
    c.alignment = Alignment(wrap_text=True, vertical="top")
    for k, v in fmt.items():
        setattr(c, k, v)
    return c


INSTRUCOES = [
    ("INSTRUÇÕES PARA QUEM ANOTA", True),
    ("Objetivo: classificar 120 URLs para medir a qualidade da anotação do dataset (kappa de Cohen, meta ≥ 0,75). Anote SOZINHO, sem conversar com o outro anotador até terminar.", False),
    ("", False),
    ("SEGURANÇA", True),
    ("• NÃO abra as URLs no navegador e não clique em nada. Elas vêm como texto de propósito. Muitas são golpes ativos.", False),
    ("• Julgue pela URL e pelo trecho da página (coluna D). Se for realmente preciso conferir, use um serviço que não abre o site na sua máquina (urlscan.io ou virustotal.com, buscando a URL).", False),
    ("• Nunca digite dados em nenhum desses sites.", False),
    ("", False),
    ("COMO PREENCHER (colunas brancas; as cinzas são só leitura)", True),
    ("E. É phishing/golpe?  sim = tenta enganar a vítima (imita marca/órgão, pede dados, senha, Pix ou pagamento). não = site legítimo ou inofensivo. não-sei = fora do ar e a URL sozinha não permite decidir.", False),
    ("F. Visa o Brasil?  sim = o golpe é voltado a brasileiros (português, marcas e órgãos brasileiros, Pix, CPF...). não = voltado a outro país. indeterminado = não dá para saber.", False),
    ("G. Tipo de golpe (só se E = sim):", False),
    ("     pix = pede pagamento/chave Pix ou promete dinheiro por Pix   |   falsa-central = falsa central de atendimento/suporte/cancelamento", False),
    ("     renda-extra = oferta de trabalho/investimento/ganho fácil   |   falso-govbr = imita gov.br, Receita, INSS, Detran, FGTS, CNH...", False),
    ("     falso-correios = falsa taxa/rastreio de encomenda   |   falso-banco = imita banco, fintech ou cartão   |   loja-falsa = loja/oferta falsa", False),
    ("     outro = é golpe mas não se encaixa   |   nao-se-aplica = use quando E = não", False),
    ("H. Marca imitada: escolha/escreva a marca brasileira imitada (veja a aba Marcas). Escreva 'nenhuma' se não imita marca, 'outra: <nome>' se for marca fora da lista.", False),
    ("I. Confiança da sua resposta: alta, média ou baixa.", False),
    ("J. Observações: o que o fez decidir; dúvidas; qualquer coisa estranha.", False),
    ("", False),
    ("REGRAS PARA CASOS DIFÍCEIS", True),
    ("• Site comprometido (página de um site de empresa hackeada com formulário falso): é golpe (sim).", False),
    ("• Página de 'conta suspensa', 404 ou em manutenção: se a URL é de kit de phishing (caminho tipo /login.php, /verify, nome de marca num domínio alheio), marque 'sim' com confiança baixa e explique; senão 'não-sei'.", False),
    ("• Site legítimo de banco/governo com palavras como pix, boleto, segurança no caminho: é 'não' (não confunda com golpe).", False),
    ("• Encurtador/redirecionador (bit.ly, away.vk.ru...): julgue pelo destino se visível; senão 'não-sei'.", False),
    ("", False),
    ("Ao terminar: salve o arquivo (mantenha o nome) e envie de volta. Não altere as colunas A a D.", False),
]


def _planilha(path: str, itens: list[dict], marcas: list[str], titulo_anotador: str):
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "Instruções"
    for i, (texto, negrito) in enumerate(INSTRUCOES, 1):
        _put(ws0, i, 1, texto, font=Font(bold=negrito, size=12 if negrito else 11))
    ws0.column_dimensions["A"].width = 150

    ws = wb.create_sheet("Anotação")
    cab = ["item", "url (NÃO ABRIR)", "idioma da página", "trecho da página (texto, sem executar nada)", "É phishing/golpe?",
           "Visa o Brasil?", "Tipo de golpe", "Marca imitada", "Confiança", "Observações"]
    cinza = PatternFill("solid", fgColor="E7E6E6")
    azul = PatternFill("solid", fgColor="DDEBF7")
    for j, h in enumerate(cab, 1):
        _put(ws, 1, j, h, font=Font(bold=True), fill=cinza if j <= 4 else azul)
    for i, it in enumerate(itens, 2):
        for j, v in enumerate([it["item"], it["url"], it["idioma"], it["trecho"]], 1):
            _put(ws, i, j, v, fill=cinza)
        for j in range(5, 11):
            _put(ws, i, j, None, protection=Protection(locked=False))
    n = len(itens) + 1
    for col, lista in (("E", an.EH_PHISHING), ("F", an.VISA_BRASIL), ("G", an.TIPOS_GOLPE), ("I", an.CONFIANCA)):
        dv = DataValidation(type="list", formula1='"' + ",".join(lista) + '"', allow_blank=True, showErrorMessage=True,
                            errorTitle="Valor inválido", error="Escolha um valor da lista.")
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{n}")
    for col, w in zip("ABCDEFGHIJ", (7, 55, 14, 60, 16, 14, 18, 22, 11, 40)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "C2"
    ws.protection.sheet = True  # só as colunas brancas (E a J) são editáveis; sem senha

    wm = wb.create_sheet("Marcas")
    _put(wm, 1, 1, "Marcas brasileiras (escolha/escreva em H)", font=Font(bold=True))
    for i, m in enumerate(marcas + ["nenhuma", "outra: <nome>"], 2):
        _put(wm, i, 1, m)
    wm.column_dimensions["A"].width = 40
    wb.properties.title = f"Lupa-BR anotação {titulo_anotador}"
    wb.save(path)


def main():
    lexical_path = os.path.join(OUT, "lexical.json")
    if not os.path.exists(lexical_path):
        raise SystemExit("Falta lupa_pipeline/anotacao/lexical.json. Gere com: docker compose run --rm --entrypoint npx collect "
                         "tsx scripts/export-lexical.ts --input ../lupa_pipeline/experimento/<grupo>.csv ... --output ../lupa_pipeline/anotacao/lexical.json")
    with open(lexical_path, encoding="utf-8") as f:
        lexical = json.load(f)

    por_grupo = {g: _read(os.path.join(EXP, f)) for g, f in GRUPOS.items()}
    rng = random.Random(SEED)

    # ── 1) amostra estratificada de 120 ────────────────────────────────────────
    amostra: list[dict] = []
    for g in ("mal_br", "mal_intl"):
        for r in _pick(rng, por_grupo[g], 30, prefer=_alive, n_prefer=20):
            amostra.append({**r, "grupo": g})
    ben_br = por_grupo["ben_br"]
    for r in _pick(rng, ben_br, 30, prefer=lambda r: r.get("benign_stratum") == "institucional_dificil", n_prefer=15):
        amostra.append({**r, "grupo": "ben_br"})
    for r in _pick(rng, por_grupo["ben_intl"], 30):
        amostra.append({**r, "grupo": "ben_intl"})

    # ── 2) trecho de página (snapshot existente, ou leitura agora; sem executar nada) ─
    print(f"Amostra: {len(amostra)} URLs. Lendo o texto das páginas...")
    sem_snapshot = [r for r in amostra if not r.get("snapshot_sha256")]
    novos = content.fetch_content_batch([r["url"] for r in sem_snapshot])
    for r, c in zip(sem_snapshot, novos):
        r["snapshot_sha256"], r["idioma_conteudo"] = c.snapshot_sha256, c.idioma_conteudo
    for r in amostra:
        html = _html_do_snapshot(r.get("snapshot_sha256") or "")
        titulo, texto = _trecho(html) if html else ("", "")
        r["idioma"] = r.get("idioma_conteudo") or ""
        r["trecho"] = (f"[{titulo}] " if titulo else "") + texto if (titulo or texto) else "(página indisponível ou sem texto)"

    # ── 3) ids e ordens ───────────────────────────────────────────────────────
    ordem = list(range(len(amostra)))
    random.Random(SEED).shuffle(ordem)
    for k, idx in enumerate(ordem, 1):
        amostra[idx]["item"] = f"L{k:03d}"
    itens_a = sorted(amostra, key=lambda r: r["item"])
    itens_b = list(itens_a)
    random.Random(SEED + 1).shuffle(itens_b)  # B vê os mesmos itens em outra ordem (o id é o mesmo)

    marcas = [m for m, _ in config.BRANDS_BR]
    os.makedirs(OUT, exist_ok=True)
    _planilha(os.path.join(OUT, "anotacao_anotador_A.xlsx"), itens_a, marcas, "A")
    _planilha(os.path.join(OUT, "anotacao_anotador_B.xlsx"), itens_b, marcas, "B")

    with open(os.path.join(OUT, "gabarito_NAO_DISTRIBUIR.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "grupo", "rotulo_origem", "url", "tipo_golpe_sugerido", "marca_sugerida", "lexical_score"])
        for r in itens_a:
            lx = lexical.get(r["url"], {"score": 0, "signals": []})
            mal = r["grupo"].startswith("mal")
            w.writerow([r["item"], r["grupo"], "phishing" if mal else "benigna", r["url"],
                        an.tipo_golpe_sugerido(r["url"], lx["signals"]) if mal else "nao-se-aplica",
                        an.marca_sugerida(lx["signals"]), lx["score"]])

    # ── 4) campos automáticos para as 1.200 URLs ─────────────────────────────
    # idioma_conteudo: lê as páginas que ainda não tinham (fora do ar vira 'indisponivel'); cache evita refazer a leitura
    cache_path = os.path.join(OUT, "idioma_cache.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}
    faltam = sorted({r["url"] for rows in por_grupo.values() for r in rows if not r.get("idioma_conteudo")} - set(cache))
    if faltam:
        print(f"Lendo o idioma de {len(faltam)} URLs que ainda não tinham...")
        for u, c in zip(faltam, content.fetch_content_batch(faltam, snapshot_dir=None)):
            cache[u] = c.idioma_conteudo
        json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)
    for rows in por_grupo.values():
        for r in rows:
            if not r.get("idioma_conteudo"):
                r["idioma_conteudo"] = cache.get(r["url"], "")

    item_por_url = {r["url"]: r["item"] for r in amostra}
    with open(os.path.join(OUT, "dataset_auto_anotado.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["grupo", "url", "label", "tipo_golpe_sugerido", "marca_impersonada_sugerida", "vetor_distribuicao", "fonte_coleta",
                    "data_observacao", "idioma_conteudo", "tld", "features_lexicas", "anotacao_humana_na_amostra"])
        total = 0
        for g, rows in por_grupo.items():
            for r in rows:
                lx = lexical.get(r["url"], {"score": 0, "signals": []})
                mal = g.startswith("mal")
                tld = r.get("tld") or features.extract_domain_tld(r["url"])[1]
                w.writerow([g, r["url"], "phishing" if mal else "benigna",
                            an.tipo_golpe_sugerido(r["url"], lx["signals"]) if mal else "nao-se-aplica",
                            an.marca_sugerida(lx["signals"]), "desconhecido", r.get("source", ""), r.get("discovery_date", ""),
                            r.get("idioma_conteudo", ""), tld, json.dumps(lx, ensure_ascii=False),
                            item_por_url.get(r["url"], "")])
                total += 1

    cont = Counter(r["grupo"] for r in amostra)
    vivas = sum(r["trecho"] != "(página indisponível ou sem texto)" for r in amostra)
    print(f"Amostra por grupo: {dict(cont)} | com texto de página: {vivas}/{len(amostra)}")
    print(f"Planilhas A e B, gabarito e dataset_auto_anotado ({total} URLs) em {OUT}")
    os._exit(0)  # threads presas em servidores lentos não devem segurar o encerramento


if __name__ == "__main__":
    main()
