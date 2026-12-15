"""Banco de palavras, gerador dos cinco mundos, falas e história."""

from __future__ import annotations

import os
import re
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from data import speech as S
from data.pedagogical_db import LETTER_PATHS, SENTENCES, WORDS, say_letter, say_syllable, validate_content
from data.worlds import (
    SLOTS,
    STAR_GOAL,
    WORLD_COUNT,
    WORLDS,
    WorldGenerator,
    all_phase_ids,
    phase_id,
    split_phase,
)

ANSWER_KINDS = ("carry", "bubbles", "pick")
LONE_CAPITAL = re.compile(r"\s[AEIOU](?:[\s.,!?:]|$)")


def challenges(world: int, seed: int, support: int):
    generator = WorldGenerator(world, seed=seed, support=support)
    for slot in range(1, SLOTS):
        for index in range(4):
            yield slot, generator.make(slot, index)
    for index, kind in enumerate(generator.portal_plan(4)):
        yield SLOTS, generator.portal(index, kind)


class ContentTests(unittest.TestCase):
    def test_cada_palavra_tem_foto(self):
        from graphics.icons import icon_file

        missing = [item["icon"] for item in WORDS if not icon_file(item["icon"]).exists()]
        self.assertEqual(missing, [])

    def test_banco_e_valido(self):
        self.assertGreaterEqual(len(WORDS), 60)
        self.assertGreaterEqual(len(SENTENCES), 25)
        self.assertEqual(validate_content(), [])

    def test_cinco_mundos_de_dez_fases(self):
        self.assertEqual(WORLD_COUNT, 5)
        self.assertEqual(len(all_phase_ids()), 50)
        self.assertEqual(split_phase(phase_id(3, 7)), (3, 7))
        self.assertEqual([WORLDS[w]["skill"] for w in range(1, 6)],
                         ["vogais", "consoantes", "silabas", "palavras", "frases"])
        self.assertEqual(STAR_GOAL, {"facil": 26, "intermediario": 28, "dificil": 30})

    def test_gerador_cobre_todos_os_mundos(self):
        for world in range(1, WORLD_COUNT + 1):
            for support in (0, 2, 4):
                for seed in range(6):
                    for slot, item in challenges(world, seed, support):
                        with self.subTest(world=world, slot=slot, seed=seed):
                            self.assertTrue(item["spoken"])
                            self.assertEqual(item["world"], world)
                            if item["kind"] in ANSWER_KINDS and "cards" in item:
                                ids = [card["id"] for card in item["cards"]]
                                self.assertEqual(ids.count(item["answer"]), 1)

    def test_semente_reproduz(self):
        first = WorldGenerator(2, seed=99, support=1).make(3)
        second = WorldGenerator(2, seed=99, support=1).make(3)
        self.assertEqual(first, second)

    def test_aleatoriedade_varia_as_rodadas(self):
        answers = {str(WorldGenerator(1, seed=seed, support=0).make(1)["answer"]) for seed in range(20)}
        self.assertGreaterEqual(len(answers), 3)

    def test_unidade_pedida_fica_sozinha_no_trecho(self):
        """Nada de "a letra E" emendado: o nome da unidade sai num trecho próprio."""
        for world in range(1, WORLD_COUNT + 1):
            for seed in range(4):
                for slot, item in challenges(world, seed, 2):
                    for text in (item["spoken"], item.get("hint_spoken") or ""):
                        for part in S.segments(text):
                            with self.subTest(world=world, slot=slot, part=part):
                                self.assertIsNone(LONE_CAPITAL.search(part))

    def test_vogais_abertas_e_isoladas(self):
        self.assertEqual(S.segments(S.letter("E")), ["é."])
        self.assertEqual(S.voiced(S.letter("A")), [("á.", True)])
        self.assertEqual(S.voiced(S.say(S.ASK_FIRST_VOWEL, S.word({"spoken": "estrela"}))),
                         [(S.ASK_FIRST_VOWEL, False), ("estrela.", True)])
        self.assertEqual(say_letter("O"), "ó")
        self.assertEqual(say_syllable("BA"), "bá")
        self.assertEqual(S.segments(S.say(S.ASK_FIRST_VOWEL, S.letter("E"))), [S.ASK_FIRST_VOWEL, "é."])

    def test_escada_de_palavras_sem_desvio(self):
        from data.word_ladder import LADDER_EASY, LADDER_PUZZLES, LADDER_WORDS, distance, shortest_path

        self.assertNotIn("TAPA", LADDER_WORDS)
        self.assertNotIn("FADO", LADDER_WORDS)
        for steps, pairs in ((2, LADDER_EASY), (3, LADDER_PUZZLES)):
            for source, target in pairs:
                with self.subTest(source=source, target=target):
                    path = shortest_path(source, target)
                    self.assertEqual(distance(source, target), steps)
                    self.assertEqual(len(path) - 1, steps)
                    self.assertTrue(all(word in LADDER_WORDS for word in path))

    def test_tracos_da_vogal(self):
        for letter in ("A", "E"):
            strokes = LETTER_PATHS[letter]
            self.assertGreaterEqual(len(strokes), 3)
        # O precisa fechar o ciclo até o primeiro ponto.
        oval = LETTER_PATHS["O"][0]
        self.assertEqual(oval[0], oval[-1])

    def test_curvas_das_letras_sao_redondas(self):
        """U tem fundo redondo (não vira V); O, C, S, G, J com arcos de muitos pontos."""
        u = LETTER_PATHS["U"][0]
        bottom = [x for x, y in u if y > 92]
        self.assertGreater(max(bottom) - min(bottom), 20, "o fundo do U é largo, não um bico")
        v = LETTER_PATHS["V"][0]
        self.assertEqual([x for x, y in v if y > 92], [50])
        for letter in "OCSGJ":
            self.assertGreaterEqual(sum(len(stroke) for stroke in LETTER_PATHS[letter]), 25, letter)
        for letter, strokes in LETTER_PATHS.items():
            for stroke in strokes:
                for x, y in stroke:
                    self.assertTrue(0 <= x <= 100 and -0.01 <= y <= 100.01, (letter, x, y))

    def test_historia_completa(self):
        from core.voice import load_story

        story = load_story()
        self.assertGreaterEqual(len(story["prologue"]), 6)
        speakers = {panel.get("who") for panel in story["prologue"]}
        self.assertTrue({"leo", "papaletras"} <= speakers)
        self.assertFalse(any(panel.get("choices") for panel in story["prologue"]))
        self.assertFalse(any(panel.get("who") == "jogador" for panel in story["prologue"]))
        self.assertEqual(sorted(story["transitions"]), ["1", "2", "3", "4"])
        for data in story["transitions"].values():
            self.assertTrue(any(panel.get("who") == "leo" for panel in data["panels"]))
            self.assertFalse(any(panel.get("choices") for panel in data["panels"]))
        self.assertTrue(story["ending"])

    def test_catalogo_de_voz_completo(self):
        from core.voice import PROFILES, catalog_lines, voice_root

        lines = catalog_lines()
        speakers = {who for who, _text in lines}
        self.assertTrue({"narradora", "leo", "papaletras"} <= speakers)
        self.assertGreater(len(lines), 400)
        texts = {text for _who, text in lines}
        self.assertIn(S.MISS_SOFT, texts)
        self.assertIn("é.", texts)
        self.assertEqual(voice_root().name, "voice")
        for voice_name, *_rest in PROFILES.values():
            self.assertTrue(voice_name.startswith("pt-BR-"))
            self.assertNotIn("Multilingual", voice_name)

    def test_vozes_gravadas_offline(self):
        from core.voice import missing_count, voice_root

        missing, total = missing_count(voice_root())
        self.assertGreater(total, 400)
        self.assertEqual(missing, 0, "rode: python tools/gerar_vozes.py")


if __name__ == "__main__":
    unittest.main()
