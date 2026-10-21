"""Testes do pacote do dataset (sem rede). Rodar: python -m unittest lupa_pipeline.test_dataset_package"""
import unittest

from . import build_dataset_package as pk
from . import dataset_validate as dv


class Normalizacao(unittest.TestCase):
    def test_tld(self):
        self.assertEqual(pk.norm_tld("https://google.com/", "com"), ".com")
        self.assertEqual(pk.norm_tld("https://x.com.br/", ".com.br"), ".com.br")
        self.assertEqual(pk.norm_tld("https://exemplo.org/a", ""), ".org")

    def test_bool_int_data(self):
        self.assertEqual(pk.norm_bool("True"), "true")
        self.assertEqual(pk.norm_bool("False"), "false")
        self.assertEqual(pk.norm_bool(""), "")
        self.assertEqual(pk.norm_int("12.0"), "12")
        self.assertEqual(pk.norm_int(""), "")
        self.assertEqual(pk.norm_date("2026-10-14T03:34:06.197Z"), "2026-10-14")
        self.assertEqual(pk.norm_date(""), "")

    def test_consenso(self):
        self.assertEqual(pk.consenso("Sim", "sim"), "sim")
        self.assertEqual(pk.consenso("pix", "falso-banco"), "")
        self.assertEqual(pk.consenso("pix", "falso-banco", "falso-banco"), "falso-banco")
        self.assertEqual(pk.consenso("Não", "não"), "nao")


class Esquema(unittest.TestCase):
    def setUp(self):
        self.schema = pk.json_schema()
        self.reg = {n: "" for n in pk.NAMES} | {
            "id": "LBR-0001", "grupo": "mal_br", "url": "https://a.com.br/x", "label": "phishing", "dominio": "a.com.br", "tld": ".com.br",
            "rotulo_suspeito": "false", "fonte_coleta": "phishstats", "criterio_selecao": "hosting_country_BR", "idioma_conteudo": "pt-BR",
            "features_lexicas": '{"score": 0, "signals": []}', "anotacao_humana": "false", "vetor_distribuicao": "desconhecido",
            "lupa_status": "analisado", "lupa_score_final": "80", "lupa_tier": "critico",
        }

    def test_registro_valido(self):
        self.assertEqual(dv.validar_registro(self.reg, self.schema), [])

    def test_erros_detectados(self):
        r = self.reg | {"label": "maligna", "lupa_score_final": "120", "url": "ftp://x", "anotacao_humana": "talvez"}
        erros = " | ".join(dv.validar_registro(r, self.schema))
        for campo in ("label", "lupa_score_final", "url", "anotacao_humana"):
            self.assertIn(campo, erros)

    def test_campo_extra_e_ausente(self):
        r = dict(self.reg)
        del r["grupo"]
        r["coluna_nova"] = "x"
        erros = " | ".join(dv.validar_registro(r, self.schema))
        self.assertIn("ausente: grupo", erros)
        self.assertIn("não previsto no esquema: coluna_nova", erros)

    def test_rotulo_suspeito_obrigatorio_e_booleano(self):
        self.assertIn("rotulo_suspeito", " ".join(dv.validar_registro(self.reg | {"rotulo_suspeito": ""}, self.schema)))
        self.assertEqual(dv.validar_registro(self.reg | {"rotulo_suspeito": "true", "motivo_suspeita": "x"}, self.schema), [])

    def test_suspeitos_nao_mudam_o_label(self):
        for (grupo, _url) in pk.ROTULO_SUSPEITO:
            self.assertIn(grupo, ("mal_br", "mal_intl"))

    def test_campos_unicos_e_documentados(self):
        self.assertEqual(len(pk.NAMES), len(set(pk.NAMES)))
        self.assertTrue(all(f[3] for f in pk.FIELDS))


if __name__ == "__main__":
    unittest.main()
