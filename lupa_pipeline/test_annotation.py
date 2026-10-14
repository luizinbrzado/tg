"""Testes de annotation.py (sem rede). Rodar: python -m unittest lupa_pipeline.test_annotation"""
import unittest

from . import annotation as an


class Kappa(unittest.TestCase):
    def test_exemplo_classico(self):
        # 50 itens: ambos "sim" em 20, ambos "não" em 15, A sim/B não em 5, A não/B sim em 10 → po=0,70, pe=0,50, kappa=0,40
        a = ["sim"] * 20 + ["não"] * 15 + ["sim"] * 5 + ["não"] * 10
        b = ["sim"] * 20 + ["não"] * 15 + ["não"] * 5 + ["sim"] * 10
        k, po = an.cohen_kappa(a, b)
        self.assertAlmostEqual(po, 0.70)
        self.assertAlmostEqual(k, 0.40)

    def test_concordancia_total_e_acaso(self):
        k, _ = an.cohen_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"])
        self.assertAlmostEqual(k, 1.0)
        k, _ = an.cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"])
        self.assertAlmostEqual(k, 0.0)

    def test_categoria_unica_nao_divide_por_zero(self):
        self.assertEqual(an.cohen_kappa(["x"] * 5, ["x"] * 5)[0], 1.0)

    def test_tamanhos_diferentes_dao_erro(self):
        with self.assertRaises(ValueError):
            an.cohen_kappa(["a"], ["a", "b"])

    def test_interpretacao(self):
        self.assertEqual(an.interpretar_kappa(0.75), "substancial")
        self.assertEqual(an.interpretar_kappa(0.85), "quase perfeita")
        self.assertEqual(an.interpretar_kappa(-0.1), "pior que o acaso")


class Sugestoes(unittest.TestCase):
    def test_marca(self):
        self.assertEqual(an.marca_sugerida(["risk_word:pix", "brand:itau"]), "itau")
        self.assertEqual(an.marca_sugerida(["risk_word:pix"]), "")

    def test_tipos(self):
        casos = [
            ("http://rastreio-correios-br.top/x", [], "falso-correios"),
            ("http://receita-federal-regularize.site/", ["brand:receita federal"], "falso-govbr"),
            ("http://pix-bonus-hoje.xyz/", ["risk_word:pix"], "pix"),
            ("http://itau-clientes.online/login", ["brand:itau"], "falso-banco"),
            ("http://magalu-ofertas.shop/", ["brand:magalu"], "loja-falsa"),
            ("http://central-atendimento-seguro.com/", [], "falsa-central"),
            ("http://ganhe-renda-extra.top/", [], "renda-extra"),
            ("http://exemplo-qualquer.com/", [], "outro"),
        ]
        for url, sig, esperado in casos:
            self.assertEqual(an.tipo_golpe_sugerido(url, sig), esperado, url)

    def test_vocabulario_do_ptg_esta_completo(self):
        for v in ("pix", "falsa-central", "renda-extra", "falso-govbr", "falso-correios", "falso-banco", "loja-falsa", "outro"):
            self.assertIn(v, an.TIPOS_GOLPE)



class CompararAnotadores(unittest.TestCase):
    def test_comparar_pure(self):
        from . import kappa as kp

        def reg(e, v="sim", t="pix", m="itau"):
            return {"eh_phishing": e, "visa_brasil": v, "tipo_golpe": t, "marca": m, "confianca": "alta", "observacoes": ""}

        a = {f"L{i:03d}": reg("sim") for i in range(1, 7)} | {"L007": reg("não", t="nao-se-aplica", m="nenhuma"), "L008": reg("não", t="nao-se-aplica", m="nenhuma")}
        b = dict(a)
        b["L003"] = reg("sim", t="falso-banco")          # diverge no tipo de golpe
        b["L008"] = reg("sim", t="outro", m="outra: x")  # diverge em "é phishing?"
        r = kp.comparar(a, b)
        self.assertEqual(r["itens"], 8)
        self.assertAlmostEqual(r["campos"]["eh_phishing"]["concordancia"], 7 / 8)
        # tipo/marca só contam onde os DOIS marcaram "sim": 6 itens (L001..L006), 1 diverge em tipo
        self.assertEqual(r["campos"]["tipo_golpe"]["n"], 6)
        self.assertIn(("L003", "tipo_golpe", "pix", "falso-banco"), r["divergencias"])

    def test_respostas_em_branco_sao_listadas_e_ignoradas(self):
        from . import kappa as kp
        base = {"eh_phishing": "sim", "visa_brasil": "", "tipo_golpe": "pix", "marca": "x", "confianca": "", "observacoes": ""}
        r = kp.comparar({"L1": base, "L2": base, "L3": base}, {"L1": base, "L2": base, "L3": base})
        self.assertTrue(any(c == "visa_brasil" for _, c in r["incompletos"]))
        self.assertIsNone(r["campos"]["visa_brasil"]["kappa"])


if __name__ == "__main__":
    unittest.main()
