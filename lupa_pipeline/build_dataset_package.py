"""
build_dataset_package.py — Monta o pacote de publicação do Lupa-BR Dataset (Zenodo, CC-BY 4.0).

Junta, para as 1.200 URLs dos quatro grupos do experimento:
  - lupa_pipeline/experimento/<grupo>_300.csv       (seleção, captura, fonte)
  - lupa_pipeline/anotacao/dataset_auto_anotado.csv (idioma, features léxicas, sugestões)
  - dataset/lupa_br_dataset_<grupo>_300_*.csv       (resultado da avaliação pela API do Lupa)
  - anotação humana (se as planilhas A e B preenchidas existirem em lupa_pipeline/anotacao/preenchidas/)

Grava em lupa_pipeline/publicacao/lupa-br-dataset/:
  lupa_br_dataset.csv, schema.json, README.md, LICENSE, CITATION.cff, .zenodo.json, validate.py
e um .zip do pacote. Um único lugar (FIELDS) define os campos: o CSV, o JSON Schema e a tabela do README saem dele.

Uso (dentro do Docker):
  docker compose run --rm pipeline lupa_pipeline.build_dataset_package
"""

import csv
import glob
import json
import os
import shutil
import zipfile
from collections import Counter
from urllib.parse import urlsplit

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
OUT = os.path.join(BASE, "publicacao", "lupa-br-dataset")
VERSION = "1.0.0"
DOI = "10.5281/zenodo.23650677"  # reservado no Zenodo em 25/10/2026
GRUPOS = [("mal_br", "phishing"), ("ben_br", "benigna"), ("mal_intl", "phishing"), ("ben_intl", "benigna")]

TIPOS_GOLPE = ["pix", "falsa-central", "renda-extra", "falso-govbr", "falso-correios", "falso-banco", "loja-falsa", "outro", "nao-se-aplica"]
# Rótulos de origem que sabemos estar errados. NÃO alteram `label` (o dataset reproduz o experimento do TG);
# ficam sinalizados em rotulo_suspeito/motivo_suspeita. Para rótulo limpo, use label_humano quando existir.
ROTULO_SUSPEITO = {
    ("mal_intl", "https://example.com/"): "domínio reservado para exemplos (RFC 2606); veio com tag de phishing de terceiro no urlscan.io",
    ("mal_br", "https://www.nfe.fazenda.gov.br/portal/consultaRecaptcha.aspx?tipoConsulta=resumo&tipoConteudo=7PhJ+gAVw2g=&AspxAutoDetectCookieSupport=1"):
        "página do portal oficial da Nota Fiscal Eletrônica (gov.br)",
}

IDIOMAS = ["pt-BR", "pt", "en", "es", "misto", "outro", "desconhecido", "indisponivel"]

# (nome, tipo JSON, pode ser vazio, descrição, restrições extras do JSON Schema)
FIELDS = [
    ("id", "string", False, "Identificador estável do registro no dataset (LBR-0001...).", {"pattern": r"^LBR-\d{4}$"}),
    ("grupo", "string", False, "Grupo do experimento: maliciosas BR, benignas BR, maliciosas internacionais, benignas internacionais.", {"enum": ["mal_br", "ben_br", "mal_intl", "ben_intl"]}),
    ("url", "string", False, "URL completa observada. ATENÇÃO: URLs maliciosas reais; não abrir em navegador.", {"pattern": r"^https?://"}),
    ("label", "string", False, "Rótulo de origem (Quadro 5 do PTG): phishing (feeds públicos) ou benigna (listas curadas).", {"enum": ["phishing", "benigna"]}),
    ("rotulo_suspeito", "boolean", False, "true se o rótulo de origem é sabidamente duvidoso (o label NÃO foi alterado; ver motivo_suspeita).", {}),
    ("motivo_suspeita", "string", True, "Por que o rótulo de origem é duvidoso (vazio se rotulo_suspeito = false).", {}),
    ("dominio", "string", False, "Host da URL.", {}),
    ("tld", "string", False, "Sufixo público do domínio, com ponto inicial (ex.: .com.br).", {"pattern": r"^\."}),
    ("fonte_coleta", "string", False, "Origem da observação.", {"enum": ["phishstats", "urlscan", "tranco", "manual"]}),
    ("criterio_selecao", "string", False, "Como a URL entrou no grupo (seleção independente do léxico nas maliciosas).", {}),
    ("benign_stratum", "string", True, "Estrato das benignas BR adicionais: institucional_dificil ou popular (vazio nas demais).", {"enum": ["", "institucional_dificil", "popular"]}),
    ("data_observacao", "string", True, "Data em que a URL foi vista na fonte (ISO 8601, AAAA-MM-DD).", {"pattern": r"^(\d{4}-\d{2}-\d{2})?$"}),
    ("data_captura", "string", True, "Data da captura HTTP feita pelo pipeline (ISO 8601).", {"pattern": r"^(\d{4}-\d{2}-\d{2})?$"}),
    ("url_viva_na_captura", "boolean", True, "A URL respondeu na captura (vazio = não capturada).", {}),
    ("idioma_conteudo", "string", False, "Idioma predominante da página (indisponivel = fora do ar ou sem resposta).", {"enum": IDIOMAS}),
    ("features_lexicas", "string", False, "JSON com score (0 a 15) e sinais detectados pelo modelo léxico brasileiro do Lupa.", {}),
    ("anotacao_humana", "boolean", False, "true se a URL está na amostra anotada por dois anotadores (10%).", {}),
    ("label_humano", "string", True, "Consenso dos anotadores para 'é phishing?' (só na amostra).", {"enum": ["", "sim", "nao", "nao-sei"]}),
    ("visa_brasil", "string", True, "Consenso: o golpe visa o público brasileiro? (só na amostra).", {"enum": ["", "sim", "nao", "indeterminado"]}),
    ("tipo_golpe", "string", True, "Tipo de golpe por consenso humano (só na amostra; vocabulário do Quadro 5).", {"enum": [""] + TIPOS_GOLPE}),
    ("marca_impersonada", "string", True, "Marca imitada por consenso humano (só na amostra).", {}),
    ("tipo_golpe_sugerido", "string", True, "Sugestão automática por regras (NÃO é anotação humana).", {"enum": [""] + TIPOS_GOLPE}),
    ("marca_impersonada_sugerida", "string", True, "Marca detectada pelo modelo léxico (NÃO é anotação humana).", {}),
    ("vetor_distribuicao", "string", False, "Canal de distribuição; os feeds não informam, por isso 'desconhecido'.", {"enum": ["whatsapp", "sms", "email", "instagram", "facebook", "telegram", "desconhecido"]}),
    ("lupa_status", "string", True, "Resultado da avaliação pela API do Lupa (14 a 17/10/2026): analisado; erro (URL não pôde ser seguida); nao_concluido (o script de coleta desistiu de esperar a análise).", {"enum": ["", "analisado", "erro", "nao_concluido"]}),
    ("lupa_score_final", "integer", True, "Score final do Lupa (0 a 100), com léxico BR e pisos por evidência.", {"minimum": 0, "maximum": 100}),
    ("lupa_score_final_sem_br", "integer", True, "Mesmo score sem a contribuição do léxico BR (variante exata).", {"minimum": 0, "maximum": 100}),
    ("lupa_score_aditivo", "integer", True, "Soma das fontes sem os pisos por evidência (0 a 100).", {"minimum": 0, "maximum": 100}),
    ("lupa_tier", "string", True, "Nível de risco: baixo (<50), alto (50 a 79), critico (>=80).", {"enum": ["", "baixo", "alto", "critico"]}),
    ("lupa_total_hops", "integer", True, "Número de hops da cadeia de redirecionamento.", {"minimum": 0}),
    ("lupa_score_virustotal", "integer", True, "Pontos do VirusTotal (0 a 25). Ver limitação no README.", {"minimum": 0, "maximum": 25}),
    ("lupa_score_safe_browsing", "integer", True, "Pontos do Google Safe Browsing (0 ou 20).", {"minimum": 0, "maximum": 20}),
    ("lupa_score_urlscan", "integer", True, "Pontos do urlscan.io (0 a 20).", {"minimum": 0, "maximum": 20}),
    ("lupa_score_phishtank_urlhaus", "integer", True, "Pontos do PhishTank/URLhaus (0 a 15).", {"minimum": 0, "maximum": 15}),
    ("lupa_score_whois", "integer", True, "Pontos de WHOIS/SSL (0 a 10).", {"minimum": 0, "maximum": 10}),
    ("lupa_score_lexical_br", "integer", True, "Pontos do léxico brasileiro (0 a 15).", {"minimum": 0, "maximum": 15}),
    ("lupa_tempo_analise_ms", "integer", True, "Tempo total da análise, em milissegundos.", {"minimum": 0}),
    ("lupa_avaliado_em", "string", True, "Momento da avaliação (ISO 8601, UTC).", {}),
]
NAMES = [f[0] for f in FIELDS]


# ── normalização (funções puras, testadas em test_dataset_package.py) ────────────
def norm_tld(url: str, tld: str) -> str:
    t = (tld or "").strip()
    if not t:
        host = urlsplit(url).hostname or ""
        t = host.rsplit(".", 1)[-1] if "." in host else ""
    return "." + t.lstrip(".") if t else ""


def norm_bool(v) -> str:
    s = str(v or "").strip().lower()
    return "true" if s in ("true", "1", "sim") else "false" if s in ("false", "0", "nao", "não") else ""


def norm_int(v) -> str:
    try:
        return str(int(round(float(v))))
    except (TypeError, ValueError):
        return ""


def norm_date(v) -> str:
    s = str(v or "").strip()
    return s[:10] if len(s) >= 10 and s[4] == "-" else ""


def sem_acento(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").strip().lower()


def consenso(a: str, b: str, resolvido: str = "") -> str:
    """Valor final de um campo anotado: igual nos dois anotadores, ou o consenso preenchido em divergencias.csv; senão vazio."""
    a, b = sem_acento(a), sem_acento(b)
    if a and a == b:
        return a
    return sem_acento(resolvido)


# ── leitura das entradas ──────────────────────────────────────────────────────────
def _csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def avaliacao(grupo: str) -> dict:
    arqs = sorted(f for f in glob.glob(os.path.join(ROOT, "dataset", f"lupa_br_dataset_{grupo}_300_*.csv")) if "_partial" not in f)
    return {r["url"]: r for r in _csv(arqs[-1])} if arqs else {}


def anotacao_humana() -> dict:
    """url -> campos de consenso, se as duas planilhas preenchidas existirem."""
    pasta = os.path.join(BASE, "anotacao", "preenchidas")
    pa, pb = os.path.join(pasta, "anotacao_anotador_A.xlsx"), os.path.join(pasta, "anotacao_anotador_B.xlsx")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        return {}
    from .kappa import ler_planilha
    A, B = ler_planilha(pa), ler_planilha(pb)
    gab = {g["item"]: g for g in _csv(os.path.join(BASE, "anotacao", "gabarito_NAO_DISTRIBUIR.csv"))}
    res = {}
    div = os.path.join(BASE, "anotacao", "divergencias.csv")
    if os.path.exists(div):
        for d in _csv(div):
            res[(d["item"], d["campo"])] = d.get("consenso (preencher)", "")
    out = {}
    for item in set(A) & set(B) & set(gab):
        f = lambda c: consenso(A[item][c], B[item][c], res.get((item, c), ""))
        out[gab[item]["url"]] = {"label_humano": f("eh_phishing").replace(" ", "-"), "visa_brasil": f("visa_brasil"),
                                 "tipo_golpe": f("tipo_golpe"), "marca_impersonada": f("marca")}
    return out


def montar() -> list[dict]:
    auto = {(r["grupo"], r["url"]): r for r in _csv(os.path.join(BASE, "anotacao", "dataset_auto_anotado.csv"))}
    humana = anotacao_humana()
    linhas, n = [], 0
    for grupo, label in GRUPOS:
        av = avaliacao(grupo)
        for r in _csv(os.path.join(BASE, "experimento", f"{grupo}_300.csv")):
            n += 1
            url = r["url"]
            a = auto.get((grupo, url), {})
            e = av.get(url, {})
            h = humana.get(url, {})
            crit = r.get("selection_basis") or ("tranco_topo_do_ranking" if grupo == "ben_intl" else "benignas_iniciais_tranco_e_curadoria")
            linhas.append({
                "id": f"LBR-{n:04d}", "grupo": grupo, "url": url, "label": label,
                "rotulo_suspeito": "true" if (grupo, url) in ROTULO_SUSPEITO else "false",
                "motivo_suspeita": ROTULO_SUSPEITO.get((grupo, url), ""),
                "dominio": r.get("domain") or (urlsplit(url).hostname or ""),
                "tld": norm_tld(url, r.get("tld", "")),
                "fonte_coleta": r.get("source", ""), "criterio_selecao": crit,
                "benign_stratum": r.get("benign_stratum", "") or "",
                "data_observacao": norm_date(r.get("discovery_date")), "data_captura": norm_date(r.get("capture_date")),
                "url_viva_na_captura": norm_bool(r.get("url_alive_at_capture")),
                "idioma_conteudo": a.get("idioma_conteudo") or "indisponivel",
                "features_lexicas": a.get("features_lexicas") or '{"score": 0, "signals": []}',
                "anotacao_humana": "true" if (a.get("anotacao_humana_na_amostra") or "").strip() or h else "false",
                "label_humano": h.get("label_humano", ""), "visa_brasil": h.get("visa_brasil", ""),
                "tipo_golpe": h.get("tipo_golpe", ""), "marca_impersonada": h.get("marca_impersonada", ""),
                "tipo_golpe_sugerido": a.get("tipo_golpe_sugerido", "") if label == "phishing" else "nao-se-aplica",
                "marca_impersonada_sugerida": a.get("marca_impersonada_sugerida", ""),
                "vetor_distribuicao": a.get("vetor_distribuicao") or "desconhecido",
                "lupa_status": {"erro_script": "nao_concluido"}.get(e.get("status", ""), e.get("status", "")),
                "lupa_score_final": norm_int(e.get("score_final")), "lupa_score_final_sem_br": norm_int(e.get("score_final_sem_br")),
                "lupa_score_aditivo": norm_int(e.get("score_aditivo")), "lupa_tier": e.get("tier", "") or "",
                "lupa_total_hops": norm_int(e.get("total_hops")) if e.get("status") == "analisado" else "",
                "lupa_score_virustotal": norm_int(e.get("score_virustotal")), "lupa_score_safe_browsing": norm_int(e.get("score_safe_browsing")),
                "lupa_score_urlscan": norm_int(e.get("score_urlscan")), "lupa_score_phishtank_urlhaus": norm_int(e.get("score_phishtank_urlhaus")),
                "lupa_score_whois": norm_int(e.get("score_whois")), "lupa_score_lexical_br": norm_int(e.get("score_lexical_br")),
                "lupa_tempo_analise_ms": norm_int(e.get("tempo_analise_ms")), "lupa_avaliado_em": e.get("coletado_em", ""),
            })
    return linhas


# ── saídas ────────────────────────────────────────────────────────────────────────
def json_schema() -> dict:
    props = {}
    for nome, tipo, vazio, desc, extra in FIELDS:
        p = {"description": desc, **extra}
        if tipo in ("integer", "boolean"):
            p["type"] = [tipo, "null"] if vazio else tipo
        else:
            p["type"] = "string"
            if not vazio and "enum" not in p and "pattern" not in p:
                p["minLength"] = 1
        props[nome] = p
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Lupa-BR Dataset: registro",
        "description": "Uma linha do lupa_br_dataset.csv. No CSV, campos vazios correspondem a null nos campos inteiros e booleanos.",
        "type": "object", "additionalProperties": False,
        "required": NAMES, "properties": props,
    }


def readme(linhas: list[dict]) -> str:
    total = f"{len(linhas):,}".replace(",", ".")
    por = Counter(l["grupo"] for l in linhas)
    viva = Counter(l["grupo"] for l in linhas if l["url_viva_na_captura"] == "true")
    anal = Counter(l["grupo"] for l in linhas if l["lupa_status"] == "analisado")
    hum = sum(l["anotacao_humana"] == "true" for l in linhas)
    hum_cons = sum(bool(l["label_humano"]) for l in linhas)
    n_susp = sum(l["rotulo_suspeito"] == "true" for l in linhas)
    idi = Counter(l["idioma_conteudo"] for l in linhas)
    nomes = {"mal_br": "Maliciosas BR", "ben_br": "Benignas BR", "mal_intl": "Maliciosas internacionais", "ben_intl": "Benignas internacionais"}
    tab = "\n".join(f"| {nomes[g]} (`{g}`) | {por[g]} | {viva[g]} | {anal[g]} |" for g, _ in GRUPOS)
    campos = "\n".join(f"| `{n}` | {t}{' (pode ser vazio)' if v else ''} | {d} |" for n, t, v, d, _ in FIELDS)
    status_humana = (f"{hum_cons} registros com consenso humano preenchido." if hum_cons
                     else "**Ainda sem consenso preenchido nesta versão** (a anotação dupla está em andamento); os campos humanos estão vazios.")
    return f"""# Lupa-BR Dataset

Versão {VERSION} · DOI: [{DOI}](https://doi.org/{DOI}). Conjunto anotado de **{total} URLs** maliciosas e benignas, brasileiras e internacionais, usado na avaliação do **Lupa**, encurtador de URLs
com análise de segurança por hop e modelo de ameaças para o ecossistema brasileiro de fraude digital (Trabalho de Graduação, FATEC Indaiatuba, 2026).

> ⚠️ **Contém URLs de phishing reais.** Não abra as URLs dos grupos `mal_*` em um navegador. Use-as apenas em ambiente controlado e para pesquisa.

**English summary.** {len(linhas)} URLs in four groups of 300 (Brazilian and international, phishing and benign), with collection metadata, content language,
lexical features from a Brazilian-Portuguese threat model, a human-annotated stratified sample (10%), and the scores produced by the Lupa system. License: CC BY 4.0.

## Composição
| Grupo | URLs | Vivas na captura | Analisadas pelo Lupa |
|---|---|---|---|
{tab}

- **Maliciosas BR:** selecionadas por **país de hospedagem = BR** (PhishStats e urlscan.io), **sem** filtro por palavras ou marcas, para não favorecer o modelo léxico (circularidade).
- **Maliciosas internacionais:** hospedagem fora do Brasil, recentes, no máximo 3 URLs por domínio registrável; descartadas as que tinham sinal brasileiro na URL ou conteúdo em português.
- **Benignas BR:** 150 páginas iniciais (Tranco `.br` e curadoria) + 71 páginas reais de bancos, governo e comércio com caminhos parecidos com golpes (`institucional_dificil`) + 79 domínios `.br` populares (`popular`).
  Sites adultos e de pirataria foram excluídos; apostas regulamentadas foram mantidas.
- **Benignas internacionais:** topo do ranking Tranco. Limitação: cerca de 30% são domínios de infraestrutura sem site na raiz.
- **Idioma do conteúdo** (todas as URLs): {", ".join(f"{k} {v}" for k, v in idi.most_common())}.

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| `lupa_br_dataset.csv` | os registros (UTF-8, separador vírgula, cabeçalho na primeira linha) |
| `schema.json` | JSON Schema (draft 2020-12) de cada registro |
| `validate.py` | validação do CSV contra o esquema (só biblioteca padrão do Python): `python validate.py` |
| `LICENSE` | Creative Commons Attribution 4.0 International |
| `CITATION.cff` | como citar |

## Campos
| Campo | Tipo | Descrição |
|---|---|---|
{campos}

## Anotação
- **Automática (todas as URLs):** `fonte_coleta`, `data_observacao`, `tld`, `idioma_conteudo` (leitura do HTML sem executar JavaScript), `features_lexicas` (modelo léxico do Lupa),
  `vetor_distribuicao` = `desconhecido`. As colunas `*_sugerido(a)` são **regras automáticas, não anotação humana** (em 90% das maliciosas a sugestão de tipo é `outro`).
- **Humana (amostra estratificada de {hum} URLs, 10%):** dois anotadores independentes e às cegas (sem ver grupo, rótulo de origem ou score), com o vocabulário do Quadro 5 (IA generativa usada só na redação das observações; a classificação é dos anotadores);
  campos humanos preenchidos onde os dois anotadores concordaram (ou onde houve consenso registrado); nas divergências sem consenso, ficam vazios.
  Concordância (kappa de Cohen, 120 itens): é phishing? 0,88; visa o Brasil? 0,84; tipo de golpe 1,00 (24 itens); marca 0,70 (24 itens). {status_humana}

## Avaliação pelo Lupa (colunas `lupa_*`)
Cada URL foi submetida à API do Lupa entre 14 e 17/10/2026, com o cache das fontes externas zerado e o algoritmo congelado. `lupa_status = erro` significa que a URL não pôde ser seguida
(em geral, domínio sem DNS). Positivo = `lupa_score_final >= 50`.
**Limitação conhecida:** o VirusTotal ficou indisponível em cerca de 24% dos hops (defeito na leitura da análise de URLs novas e cota diária do plano gratuito), e nesses casos `lupa_score_virustotal` é 0.
Somando o teto do VirusTotal (25 pontos) a esses casos, nenhuma URL mudaria de classificação.

## Problemas conhecidos (rótulos de origem e avaliação)
- **Ruído no rótulo `phishing`:** os feeds trazem URLs legítimas. As encontradas estão **sinalizadas** com `rotulo_suspeito = true` e o motivo em `motivo_suspeita`
  ({n_susp} registros: `https://www.nfe.fazenda.gov.br/...` em `mal_br` e `https://example.com/` em `mal_intl`, que também aparece em `ben_intl`).
  O `label` **não foi alterado**, para que o dataset reproduza os números do experimento. Para análises com rótulo mais limpo, use `label_humano` quando existir e exclua `rotulo_suspeito = true`.
  A amostra anotada por humanos mede a extensão desse ruído; outras URLs legítimas podem existir entre as rotuladas como `phishing`.
- **`lupa_status = nao_concluido`:** 1 URL (`https://ozon.ru/`) cuja análise não terminou dentro do prazo de espera do script de coleta.
- **VirusTotal:** ver a limitação na seção anterior.

## Fontes
PhishStats, urlscan.io, Tranco (Le Pochat et al., 2019) e curadoria manual. O CERT.br e a SaferNet não publicam listas de URLs, e o URLhaus é majoritariamente de malware; por isso não foram usados como fonte.

## Como citar
NEVES, L. G. T. **Lupa-BR Dataset**: URLs maliciosas e benignas brasileiras e internacionais anotadas. Versão {VERSION}. Indaiatuba: FATEC Indaiatuba, 2026. Dataset. Zenodo. DOI: {DOI}. Disponível em: https://doi.org/{DOI}.

## Licença
CC BY 4.0: uso livre, inclusive comercial, com atribuição. As URLs são fatos observados em fontes públicas; as marcas citadas pertencem a seus titulares e aparecem apenas como alvo de imitação.
"""


LICENSE_TXT = """Lupa-BR Dataset
Copyright (c) 2026 Luiz Gustavo Trindade Neves

This dataset is licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0).
You are free to share and adapt the material for any purpose, even commercially, provided that you give
appropriate credit, provide a link to the license, and indicate if changes were made.

Full legal code: https://creativecommons.org/licenses/by/4.0/legalcode
Summary:         https://creativecommons.org/licenses/by/4.0/

Este conjunto de dados está licenciado sob a Licença Creative Commons Atribuição 4.0 Internacional (CC BY 4.0).
"""


def citation_cff() -> str:
    return f"""cff-version: 1.2.0
message: "Se usar este dataset, cite-o como abaixo."
type: dataset
title: "Lupa-BR Dataset: URLs maliciosas e benignas brasileiras e internacionais anotadas"
version: "{VERSION}"
date-released: "2026-10-26"
doi: "{DOI}"
url: "https://doi.org/{DOI}"
license: CC-BY-4.0
authors:
  - family-names: Neves
    given-names: Luiz Gustavo Trindade
    affiliation: "Faculdade de Tecnologia de Indaiatuba (FATEC Indaiatuba)"
keywords: [phishing, url, dataset, brazil, url-shortener, threat-intelligence]
"""


def zenodo_json() -> dict:
    return {
        "title": "Lupa-BR Dataset: URLs maliciosas e benignas brasileiras e internacionais anotadas",
        "upload_type": "dataset", "version": VERSION, "license": "cc-by-4.0", "language": "por",
        "creators": [{"name": "Neves, Luiz Gustavo Trindade", "affiliation": "FATEC Indaiatuba"}],
        "contributors": [{"name": "Rodrigues, Marlon Palata Fanger", "affiliation": "FATEC Indaiatuba", "type": "Supervisor"}],
        "keywords": ["phishing", "URL", "dataset", "Brasil", "encurtador de URL", "threat intelligence"],
        "description": "1.200 URLs (4 grupos de 300: maliciosas e benignas, brasileiras e internacionais) com metadados de coleta, idioma do conteúdo, "
                       "features léxicas de um modelo de ameaças brasileiro, amostra anotada por dois anotadores e scores do sistema Lupa. "
                       "Contém URLs de phishing reais: não abrir em navegador.",
    }


def main():
    linhas = montar()
    urls = Counter(l["url"] for l in linhas)
    dup = [u for u, c in urls.items() if c > 1]
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "lupa_br_dataset.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=NAMES)
        w.writeheader()
        w.writerows(linhas)
    with open(os.path.join(OUT, "schema.json"), "w", encoding="utf-8") as f:
        json.dump(json_schema(), f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(linhas))
    with open(os.path.join(OUT, "LICENSE"), "w", encoding="utf-8") as f:
        f.write(LICENSE_TXT)
    with open(os.path.join(OUT, "CITATION.cff"), "w", encoding="utf-8") as f:
        f.write(citation_cff())
    with open(os.path.join(OUT, ".zenodo.json"), "w", encoding="utf-8") as f:
        json.dump(zenodo_json(), f, ensure_ascii=False, indent=2)
    shutil.copy(os.path.join(BASE, "dataset_validate.py"), os.path.join(OUT, "validate.py"))

    zpath = os.path.join(os.path.dirname(OUT), f"lupa-br-dataset-v{VERSION}.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in sorted(os.listdir(OUT)):
            z.write(os.path.join(OUT, nome), f"lupa-br-dataset/{nome}")

    print(f"{len(linhas)} registros em {OUT}")
    print("por grupo:", dict(Counter(l["grupo"] for l in linhas)))
    print("avaliadas pelo Lupa:", dict(Counter(l["lupa_status"] for l in linhas)))
    print("na amostra humana:", sum(l["anotacao_humana"] == "true" for l in linhas), "| com consenso:", sum(bool(l["label_humano"]) for l in linhas))
    print("URLs repetidas entre grupos:", len(dup), dup[:5])
    susp = [l["id"] for l in linhas if l["rotulo_suspeito"] == "true"]
    print("rótulos suspeitos:", susp)
    if len(susp) != len(ROTULO_SUSPEITO):
        raise SystemExit(f"ERRO: {len(ROTULO_SUSPEITO)} rótulos suspeitos declarados, {len(susp)} encontrados no dataset (URL digitada errada?)")
    print("zip:", zpath)


if __name__ == "__main__":
    main()
