"""Testes de content.py (sem rede). Rodar: python -m unittest lupa_pipeline.test_content"""
import gzip
import os
import tempfile
import unittest
from unittest import mock

from . import content

PT_BR = """<html><body><h1>Atualize seus dados</h1><p>Para sua segurança, você precisa confirmar o CPF e
a senha da sua conta para que o Pix não seja bloqueado. Clique no botão abaixo e siga as instruções, pois
esta é uma verificação obrigatória e o prazo está acabando.</p></body></html>"""
EN = """<html><body><p>Your account has been suspended. Please verify your identity and confirm the
payment details to restore access. This is the last notice that you will receive from our team and it
will be removed if you do not act.</p></body></html>"""
ES = """<html><body><p>Su cuenta ha sido bloqueada. Para recuperar el acceso debe confirmar los datos de
la tarjeta con el banco y verificar que sus datos son correctos. Este es el último aviso que usted recibirá
sobre el estado de su cuenta en el sistema.</p></body></html>"""
MISTO = EN.replace("</p>", "</p><p>") + PT_BR.split("<body>")[1].replace("</body></html>", "")
SO_JS = "<html><head><script>var x=1;</script></head><body><div id='app'></div></body></html>"


class DetectLanguage(unittest.TestCase):
    def test_pt_br_por_marcadores(self):
        self.assertEqual(content.detect_language(PT_BR)[0], "pt-BR")

    def test_ingles(self):
        self.assertEqual(content.detect_language(EN)[0], "en")

    def test_espanhol(self):
        self.assertEqual(content.detect_language(ES)[0], "es")

    def test_misto(self):
        idioma, _ = content.detect_language(MISTO)
        self.assertEqual(idioma, "misto")

    def test_pt_sem_marcador_br_vira_pt(self):
        html = ("<html><body><p>O utilizador deve confirmar os dados para que a conta não seja "
                "encerrada. Esta é uma mensagem para os clientes que não atualizaram os dados "
                "dentro do prazo estabelecido pela instituição.</p></body></html>")
        self.assertEqual(content.detect_language(html)[0], "pt")

    def test_pagina_so_javascript_usa_lang_ou_desconhecido(self):
        self.assertEqual(content.detect_language(SO_JS), ("desconhecido", ""))
        self.assertEqual(content.detect_language(SO_JS.replace("<html>", '<html lang="pt-BR">')),
                         ("pt-BR", "atributo_lang"))

    def test_pagina_curta_de_manutencao_em_portugues(self):
        html = ("<html><body><h1>Manutenção DILENE TORTAS</h1><p>NOSSO SITE ESTÁ EM MANUTENÇÃO "
                "Rua Rio Guandu Bairro Centro Telefone contato horário</p></body></html>")
        self.assertIn(content.detect_language(html)[0], ("pt", "pt-BR"))

    def test_scripts_e_estilos_nao_contam(self):
        html = PT_BR.replace("<body>", "<body><script>the and of to in is for with that this you your are</script>")
        self.assertEqual(content.detect_language(html)[0], "pt-BR")

    def test_texto_prevalece_sobre_lang_errado(self):
        # kit copiado: <html lang="en"> mas conteúdo em português do Brasil
        self.assertEqual(content.detect_language(PT_BR.replace("<html>", '<html lang="en">'))[0], "pt-BR")


class FetchContent(unittest.TestCase):
    def _resp(self, status=200, ctype="text/html; charset=utf-8", body=PT_BR):
        r = mock.Mock()
        r.status_code = status
        r.headers = {"Content-Type": ctype}
        r.encoding = "utf-8"
        r.iter_content = lambda chunk_size: iter([body.encode("utf-8")])
        r.close = lambda: None
        return r

    def test_grava_snapshot_comprimido_e_devolve_hash(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("requests.get", return_value=self._resp()):
            res = content.fetch_content("https://x.test/", snapshot_dir=d)
            self.assertEqual(res.idioma_conteudo, "pt-BR")
            self.assertEqual(len(res.snapshot_sha256), 64)
            path = os.path.join(d, res.snapshot_sha256[:16] + ".html.gz")
            with gzip.open(path, "rb") as f:
                self.assertIn("CPF".encode(), f.read())

    def test_erro_http_ou_sem_resposta_vira_indisponivel(self):
        with mock.patch("requests.get", return_value=self._resp(status=404)):
            self.assertEqual(content.fetch_content("https://x.test/", snapshot_dir=None).idioma_conteudo, "indisponivel")
        with mock.patch("requests.get", side_effect=ConnectionError()):
            self.assertEqual(content.fetch_content("https://x.test/", snapshot_dir=None).idioma_conteudo, "indisponivel")

    def test_conteudo_nao_html_vira_indisponivel(self):
        with mock.patch("requests.get", return_value=self._resp(ctype="application/zip")):
            self.assertEqual(content.fetch_content("https://x.test/a.zip", snapshot_dir=None).idioma_conteudo, "indisponivel")

    def test_limita_o_tamanho_lido(self):
        grande = "<p>" + ("palavra " * 200_000) + "</p>"
        with mock.patch("requests.get", return_value=self._resp(body=grande)), tempfile.TemporaryDirectory() as d:
            res = content.fetch_content("https://x.test/", snapshot_dir=d)
            path = os.path.join(d, res.snapshot_sha256[:16] + ".html.gz")
            with gzip.open(path, "rb") as f:
                self.assertLessEqual(len(f.read()), content.MAX_BYTES)


if __name__ == "__main__":
    unittest.main()
