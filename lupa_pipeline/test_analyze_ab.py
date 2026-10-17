"""Testes de analyze_ab.py (sem rede). Rodar: python -m unittest lupa_pipeline.test_analyze_ab"""
import unittest

from . import analyze_ab as ab


def r(a, b, status="analisado"):
    return {"status": status, "score_final": "" if a is None else str(a), "score_final_sem_br": "" if b is None else str(b)}


class Estatistica(unittest.TestCase):
    def test_wilson(self):
        lo, hi = ab.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.404, places=2)
        self.assertAlmostEqual(hi, 0.596, places=2)
        self.assertEqual(ab.wilson(0, 0), (0.0, 0.0))

    def test_mcnemar_exato(self):
        self.assertEqual(ab.mcnemar_exato(0, 0), 1.0)
        self.assertAlmostEqual(ab.mcnemar_exato(10, 0), 2 / 1024, places=6)  # 2 * (1/2^10)
        self.assertEqual(ab.mcnemar_exato(5, 5), 1.0)

    def test_diff_pareada(self):
        d, lo, hi = ab.diff_pareada(10, 2, 100)
        self.assertAlmostEqual(d, 0.08)
        self.assertLess(lo, d)
        self.assertGreater(hi, d)

    def test_p95(self):
        self.assertEqual(ab.p95([float(i) for i in range(1, 101)]), 95.0)
        self.assertIsNone(ab.p95([]))


class Avaliar(unittest.TestCase):
    def test_contagens_e_erro_nao_conta_como_acerto(self):
        linhas = [r(60, 40), r(60, 60), r(30, 30), r(None, None, "erro")]
        x = ab.avaliar(linhas, True)
        self.assertEqual(x["analisaveis"], {"n": 3, "a": 2, "b": 1, "so_a": 1, "so_b": 0})
        self.assertEqual(x["todas"]["n"], 4)
        self.assertEqual(x["todas"]["a"], 2)

    def test_limiar_inclusivo(self):
        x = ab.avaliar([r(50, 49)], True)["analisaveis"]
        self.assertEqual((x["a"], x["b"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
