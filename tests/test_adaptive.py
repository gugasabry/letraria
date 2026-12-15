"""Apoio adaptativo sobe, desce e respeita as dificuldades."""

from __future__ import annotations

import unittest

from core.adaptive_engine import AdaptiveEngine, normalize_difficulty


class AdaptiveTests(unittest.TestCase):
    def test_facil_comeca_com_apoio_e_nunca_zera(self):
        engine = AdaptiveEngine("facil")
        self.assertEqual(engine.support, 2)
        for _ in range(12):
            engine.record("vogais", True, response_time=1, hints=0)
        self.assertGreaterEqual(engine.support, 1)

    def test_sobe_depois_de_erros(self):
        engine = AdaptiveEngine("facil")
        before = engine.support
        engine.record("vogais", False, response_time=2)
        engine.record("vogais", False, response_time=2)
        self.assertGreater(engine.support, before)

    def test_tempo_sozinho_nao_aumenta_apoio(self):
        engine = AdaptiveEngine("facil")
        before = engine.support
        engine.record("vogais", True, response_time=30)
        self.assertEqual(engine.support, before)

    def test_desce_depois_de_acertos_consistentes(self):
        engine = AdaptiveEngine("facil")
        engine.support = 3
        for _ in range(4):
            engine.record("silabas", True, response_time=3, hints=0)
        self.assertLess(engine.support, 3)

    def test_intermediario_limita_apoio_e_dicas(self):
        engine = AdaptiveEngine("intermediario")
        for _ in range(5):
            engine.record("palavras", False, response_time=2)
        engine.note_help("palavras")
        self.assertLessEqual(engine.support, 1)
        self.assertEqual(engine.hints_per_round(), 1)

    def test_dificil_sem_apoio_e_sem_dicas(self):
        engine = AdaptiveEngine("dificil")
        for _ in range(5):
            engine.record("frases", False, response_time=2)
        engine.note_help("frases")
        self.assertEqual(engine.support, 0)
        self.assertEqual(engine.hints_per_round(), 0)

    def test_modos_antigos_viram_dificuldades(self):
        self.assertEqual(normalize_difficulty("guiado"), "facil")
        self.assertEqual(normalize_difficulty("adaptativo"), "facil")
        self.assertEqual(normalize_difficulty("autonomo"), "intermediario")
        self.assertEqual(normalize_difficulty("qualquer"), "facil")

    def test_restaura_estado(self):
        engine = AdaptiveEngine("facil")
        engine.record("vogais", False)
        engine.record("vogais", False)
        other = AdaptiveEngine("facil")
        other.restore(engine.snapshot())
        self.assertEqual(other.support, engine.support)
        self.assertEqual(other.mastery("vogais"), engine.mastery("vogais"))


if __name__ == "__main__":
    unittest.main()
