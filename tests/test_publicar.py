import unittest

from core import updater
from tools.publicar import bump_version, commit_message


class PublicarVersaoTest(unittest.TestCase):
    def test_aumenta_como_o_guia(self):
        self.assertEqual(bump_version("1.0.0", "correcao"), "1.0.1")
        self.assertEqual(bump_version("1.0.9", "correcao"), "1.0.10")
        self.assertEqual(bump_version("1.0.1", "conteudo"), "1.1.0")
        self.assertEqual(bump_version("1.1.0", "grande"), "2.0.0")

    def test_numero_novo_e_maior_para_o_jogo(self):
        current = "1.0.9"
        for kind in ("correcao", "conteudo", "grande"):
            newer = bump_version(current, kind)
            self.assertTrue(updater.is_newer(newer, current))
            self.assertFalse(updater.is_newer(current, newer))
            self.assertFalse(updater.is_newer(current, current))

    def test_mensagem_segue_o_guia(self):
        self.assertEqual(commit_message("1.0.0", "", True), "Letraria 1.0.0")
        self.assertEqual(commit_message("1.0.1", "ajuste no menu", False), "Versão 1.0.1: ajuste no menu")
