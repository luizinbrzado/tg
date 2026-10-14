"""
annotation.py — Lógica compartilhada da anotação do Lupa-BR Dataset (Quadro 5 do PTG): vocabulário, sugestões automáticas e kappa.

Ficam aqui, sem dependência de rede nem de arquivo, para serem testadas (test_annotation.py).
"""

import unicodedata
from collections import Counter

# Vocabulário fechado (os valores de tipo_golpe são os do Quadro 5 do PTG, mais "nao-se-aplica" para benignas)
TIPOS_GOLPE = ["pix", "falsa-central", "renda-extra", "falso-govbr", "falso-correios", "falso-banco", "loja-falsa", "outro", "nao-se-aplica"]
EH_PHISHING = ["sim", "não", "não-sei"]
VISA_BRASIL = ["sim", "não", "indeterminado"]
CONFIANCA = ["alta", "média", "baixa"]

_BANCOS = ("itau", "bradesco", "santander", "banco do brasil", "bancodobrasil", "caixa", "nubank", "inter", "c6", "picpay",
           "mercado pago", "mercadopago", "sicoob", "sicredi", "pagseguro", "pagbank", "neon", "safra")
_GOV = ("receita", "inss", "gov", "detran", "bolsa", "fgts", "serpro")
_LOJAS = ("magalu", "magazine", "mercado livre", "mercadolivre", "americanas", "casas bahia", "casasbahia", "amazon", "shopee", "aliexpress")


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def marca_sugerida(signals: list[str]) -> str:
    """Primeira marca brasileira que o modelo léxico detectou (sinal `brand:...`); vazio se nenhuma."""
    for sig in signals or []:
        if sig.startswith("brand:"):
            return sig.split(":", 1)[1]
    return ""


def tipo_golpe_sugerido(url: str, signals: list[str]) -> str:
    """Sugestão por regras (NÃO é anotação humana): precisa ser validada na amostra anotada. Ordem de precedência fixa."""
    u = _norm(url)
    marca = _norm(marca_sugerida(signals))
    if "correios" in u or "correios" in marca or any(k in u for k in ("rastreio", "sedex", "encomenda")):
        return "falso-correios"
    if any(g in marca for g in _GOV) or any(k in u for k in ("receita", "inss", "detran", "govbr", "gov-br", "fgts", "restituicao", "irpf", "cnh", "bolsa-familia", "auxilio")):
        return "falso-govbr"
    if "pix" in u:
        return "pix"
    if any(b == marca or (len(b) > 3 and b in marca) for b in _BANCOS) or any(k in u for k in ("banco", "bank", "cartao", "internetbanking")):
        return "falso-banco"
    if any(l in marca for l in _LOJAS) or any(k in u for k in ("loja", "shop", "store", "oferta", "promo", "outlet", "magalu")):
        return "loja-falsa"
    if any(k in u for k in ("central", "atendimento", "suporte", "sac")):
        return "falsa-central"
    if any(k in u for k in ("renda", "ganhe", "investimento", "bonus", "trabalho-em-casa")):
        return "renda-extra"
    return "outro"


def cohen_kappa(a: list, b: list) -> tuple[float, float]:
    """(kappa de Cohen, concordância observada) para dois anotadores sobre os mesmos itens. kappa = (po - pe) / (1 - pe)."""
    if len(a) != len(b) or not a:
        raise ValueError("listas com tamanhos diferentes ou vazias")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(a) | set(b))
    if pe == 1.0:  # os dois sempre escolheram a mesma única categoria: kappa indefinido
        return (1.0 if po == 1.0 else 0.0), po
    return (po - pe) / (1 - pe), po


def interpretar_kappa(k: float) -> str:
    """Escala de Landis e Koch (1977), a mais usada; o PTG pede kappa ≥ 0,75 ('substancial' ou melhor)."""
    if k < 0:
        return "pior que o acaso"
    for limite, nome in ((0.20, "fraca"), (0.40, "razoável"), (0.60, "moderada"), (0.80, "substancial")):
        if k <= limite:
            return nome
    return "quase perfeita"
