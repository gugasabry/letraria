"""Pergunta e resposta precisam combinar em 100% dos desafios sorteados."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from data.pedagogical_db import CONSONANTS, SENTENCES, VOWEL_PLAIN, WORD_BY_ID, starts_like
from data.worlds import SLOTS, WORLD_COUNT, WorldGenerator, same_head

SEEDS = range(40)
SUPPORTS = (0, 1, 2, 3, 4)
SENTENCE_BY_ID = {item["id"]: item for item in SENTENCES}


def every_challenge():
    for world in range(1, WORLD_COUNT + 1):
        for support in SUPPORTS:
            for seed in SEEDS:
                generator = WorldGenerator(world, seed=seed, support=support)
                for slot in range(1, SLOTS):
                    for index in range(4):
                        yield world, slot, generator.make(slot, index)
                for index, kind in enumerate(generator.portal_plan(4)):
                    yield world, SLOTS, generator.portal(index, kind)


def first_vowel(item: dict) -> str:
    return VOWEL_PLAIN.get(item["upper"][0], item["upper"][0])


def head(item: dict) -> str:
    return item["syllables"][0].upper()


class AnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = list(every_challenge())

    def each(self, predicate):
        for world, slot, item in self.items:
            if predicate(world, slot, item):
                yield world, slot, item

    def test_resposta_aparece_uma_vez(self):
        for world, slot, item in self.items:
            with self.subTest(world=world, slot=slot, kind=item["kind"]):
                if "cards" in item:
                    ids = [card["id"] for card in item["cards"]]
                    self.assertEqual(ids.count(item["answer"]), 1)
                    self.assertEqual(len(ids), len(set(ids)))
                if item["kind"] == "carry":
                    keys = [orb["key"] for orb in item["orbs"]]
                    self.assertEqual(keys.count(item["answer"]), 1)
                if item["kind"] == "rhythm":
                    self.assertEqual(item["answer"], len(item["pieces"]))
                if item["kind"] == "forge":
                    for row, value in zip(item["rows"], item["answer"]):
                        self.assertEqual(row.count(value), 1)
                if item["kind"] == "trace":
                    self.assertEqual("".join(glyph["char"] for glyph in item["glyphs"]), item["answer"])

    def test_tracado_nos_mundos_1_a_4(self):
        for world, slot, item in self.each(lambda w, s, c: s == 4):
            self.assertEqual(item["kind"], "ladder" if world == 5 else "trace")

    def test_escada_comeca_e_termina_no_dicionario(self):
        from data.word_ladder import LADDER_WORDS

        for world, slot, item in self.each(lambda w, s, c: c["kind"] == "ladder"):
            self.assertEqual(world, 5)
            self.assertEqual(item["path"][0], item["source"])
            self.assertEqual(item["path"][-1], item["target"])
            self.assertTrue(all(word in LADDER_WORDS for word in item["path"]))

    def test_figura_comeca_com_a_letra_da_placa(self):
        """Trilha: "Qual figura começa com a letra G?" só aceita G (e nunca J de jaca)."""
        for world, slot, item in self.each(lambda w, s, c: c["kind"] == "pick" and c.get("walk") and w in (1, 2)):
            letter = item["sign"]["text"]
            with self.subTest(world=world, letter=letter, answer=item["answer"]):
                for card in item["cards"]:
                    word = WORD_BY_ID[card["id"]]
                    starts = first_vowel(word) == letter
                    self.assertEqual(starts, card["id"] == item["answer"])
                    if world == 2 and card["id"] != item["answer"]:
                        self.assertFalse(starts_like(word["upper"], letter))

    def test_mesmo_comeco_nas_bolhas(self):
        for world, slot, item in self.each(lambda w, s, c: c["kind"] == "bubbles" and w in (1, 2, 3)):
            cue = WORD_BY_ID[item["cue"]["label"].lower()]
            answer = WORD_BY_ID[item["answer"]]
            with self.subTest(world=world, cue=cue["id"], answer=answer["id"]):
                if world == 1:
                    self.assertEqual(first_vowel(cue), first_vowel(answer))
                elif world == 2:
                    self.assertEqual(cue["initial"], answer["initial"])
                    self.assertEqual(cue["phoneme"], answer["phoneme"])
                else:
                    self.assertEqual(head(cue), head(answer))
                for card in item["cards"]:
                    if card["id"] == item["answer"]:
                        continue
                    other = WORD_BY_ID[card["id"]]
                    if world == 1:
                        self.assertNotEqual(first_vowel(other), first_vowel(cue))
                    elif world == 2:
                        self.assertNotEqual(other["initial"], cue["initial"])
                        self.assertNotEqual(other["phoneme"], cue["phoneme"])
                    else:
                        self.assertFalse(same_head(head(other), head(cue)))

    def test_letra_inicial_da_figura(self):
        for world, slot, item in self.each(lambda w, s, c: w in (1, 2) and c["kind"] in ("carry", "pick")):
            icon = item.get("picture") if item["kind"] == "carry" else (item.get("sign") or {}).get("icon")
            if not icon or icon not in WORD_BY_ID:
                continue
            word = WORD_BY_ID[icon]
            with self.subTest(world=world, word=word["id"], answer=item["answer"]):
                self.assertEqual(first_vowel(word), item["answer"])
                options = [orb["key"] for orb in item["orbs"]] if item["kind"] == "carry" else [card["id"] for card in item["cards"]]
                for option in options:
                    if option != item["answer"]:
                        self.assertFalse(starts_like(word["upper"], option), option)

    def test_silabas_sem_homofonas(self):
        for world, slot, item in self.each(lambda w, s, c: w == 3):
            options = []
            if item["kind"] == "carry":
                options = [orb["key"] for orb in item["orbs"]]
            elif item["kind"] == "pick" and item.get("walk"):
                answer = head(WORD_BY_ID[item["answer"]])
                for card in item["cards"]:
                    if card["id"] != item["answer"]:
                        self.assertFalse(same_head(head(WORD_BY_ID[card["id"]]), answer), card["id"])
                continue
            elif item["kind"] == "pick" and all(len(card["id"]) <= 3 for card in item["cards"]):
                options = [card["id"] for card in item["cards"]]
            with self.subTest(kind=item["kind"], options=options):
                for i, left in enumerate(options):
                    for right in options[i + 1:]:
                        self.assertFalse(same_head(left, right), f"{left}/{right}")

    def test_rimas(self):
        for world, slot, item in self.each(lambda w, s, c: w == 4 and c["kind"] in ("bubbles", "pick") and c.get("cue", c.get("sign", {})).get("label", c.get("sign", {}).get("text"))):
            label = (item.get("cue") or {}).get("label") or (item.get("sign") or {}).get("text")
            if item["answer"] not in WORD_BY_ID or label.lower() not in WORD_BY_ID or item["kind"] == "pick" and not item["sign"].get("icon"):
                continue
            cue = WORD_BY_ID[label.lower()]
            answer = WORD_BY_ID[item["answer"]]
            with self.subTest(cue=cue["id"], answer=answer["id"]):
                self.assertEqual(cue["rhyme"], answer["rhyme"])
                for card in item["cards"]:
                    if card["id"] != item["answer"]:
                        self.assertNotEqual(WORD_BY_ID[card["id"]]["rhyme"], cue["rhyme"])

    def test_frase_e_figura(self):
        for world, slot, item in self.each(lambda w, s, c: w == 5 and c.get("sentence") and "cards" in c):
            sentence = item["sentence"]
            if item["answer"] not in WORD_BY_ID:
                continue
            with self.subTest(sentence=sentence["id"]):
                self.assertEqual(item["answer"], sentence["image"])
                for card in item["cards"]:
                    if card["id"] != item["answer"]:
                        self.assertNotIn(WORD_BY_ID[card["id"]]["upper"], sentence["tiles"])

    def test_lacuna_e_a_palavra_da_figura(self):
        for sentence in SENTENCES:
            with self.subTest(sentence=sentence["id"]):
                self.assertEqual(sentence["blank"], WORD_BY_ID[sentence["image"]]["upper"])

    def test_consoantes_da_fase_existem(self):
        for world, slot, item in self.each(lambda w, s, c: w == 2 and c["kind"] == "carry"):
            for orb in item["orbs"]:
                self.assertIn(orb["key"], CONSONANTS)


if __name__ == "__main__":
    unittest.main()
