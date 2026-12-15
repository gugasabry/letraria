"""Os cinco mundos do Letraria e o gerador de desafios de cada fase.

Cada mundo trabalha só uma unidade (vogais, consoantes, sílabas, palavras ou
frases curtas) e repete a mesma escada de dez mecânicas descrita em FASES.md.
O gerador só recombina o corpus revisado de data/pedagogical_db.py e sorteia
tudo com o RNG da rodada, para nenhuma partida ser igual à outra.
"""

from __future__ import annotations

import random
import re
from collections import deque

from data import speech as S
from data.pedagogical_db import (
    CONSONANTS,
    HOMOPHONE_SYLLABLES,
    LETTER_PATHS,
    MINIMAL_PAIRS,
    MOUTH,
    RHYME_PAIRS,
    SENTENCES,
    SYLLABLE_FAMILIES,
    VOWEL_PLAIN,
    VOWELS,
    WORD_BY_ID,
    WORDS,
    confusable_letters,
    load_rules,
    mouth_for,
    starts_like,
)
from data.word_ladder import LADDER_EASY, LADDER_PUZZLES, shortest_path

DIFFICULTIES = ("facil", "intermediario", "dificil")
DIFFICULTY_LABEL = {"facil": "Fácil", "intermediario": "Intermediário", "dificil": "Difícil"}
DIFFICULTY_NOTE = {
    "facil": "Muitas dicas. Bom para começar.",
    "intermediario": "Poucas dicas.",
    "dificil": "Sem dicas. Para quem já sabe muito.",
}
STAR_GOAL = {"facil": 26, "intermediario": 28, "dificil": 30}
SLOTS = 10
WORLD_COUNT = 5

WORLDS = {
    1: {
        "name": "Floresta das Vogais",
        "short": "Floresta",
        "unit": "vogais",
        "skill": "vogais",
        "music": "world1",
        "color": (34, 197, 94),
        "titles": (
            "Cestas da Clareira", "Bolhas do Riacho", "Trilha das Folhas", "Varinha de Galho",
            "Pontes de Cipó", "Oficina do Tronco", "Cama Elástica da Coruja", "Trenzinho do Bosque",
            "Feira dos Cogumelos", "Portal da Árvore Antiga",
        ),
        "labels": ("Cestas", "Bolhas", "Trilha", "Varinha", "Cipós", "Oficina", "Elástica", "Trenzinho", "Feira", "Portal"),
    },
    2: {
        "name": "Mar das Consoantes",
        "short": "Mar",
        "unit": "consoantes",
        "skill": "consoantes",
        "music": "world2",
        "color": (14, 165, 233),
        "titles": (
            "Conchas das Consoantes", "Bolhas do Coral", "Trilha das Algas", "Varinha da Água-Viva",
            "Pontes de Recife", "Oficina do Polvo", "Cama Elástica da Baleia", "Trem do Cardume",
            "Feira das Pérolas", "Portal do Navio Afundado",
        ),
        "labels": ("Conchas", "Bolhas", "Algas", "Água-viva", "Recifes", "Polvo", "Elástica", "Cardume", "Pérolas", "Navio"),
    },
    3: {
        "name": "Montanhas das Sílabas",
        "short": "Neve",
        "unit": "sílabas",
        "skill": "silabas",
        "music": "world3",
        "color": (125, 211, 252),
        "titles": (
            "Trenós das Sílabas", "Bolhas do Lago Gelado", "Trilha de Pegadas", "Varinha de Gelo",
            "Pontes de Gelo", "Oficina do Iglu", "Cama Elástica do Pinguim", "Trem da Neve",
            "Feira de Inverno", "Portal da Aurora",
        ),
        "labels": ("Trenós", "Lago", "Pegadas", "Gelo", "Pontes", "Iglu", "Elástica", "Trem", "Feira", "Aurora"),
    },
    4: {
        "name": "Deserto das Palavras",
        "short": "Deserto",
        "unit": "palavras",
        "skill": "palavras",
        "music": "world4",
        "color": (245, 158, 11),
        "titles": (
            "Jarros do Oásis", "Miragens do Deserto", "Trilha das Dunas", "Varinha de Areia",
            "Pontes do Cânion", "Oficina da Caravana", "Cama Elástica do Camelo", "Trem das Dunas",
            "Bazar das Palavras", "Portal da Pirâmide",
        ),
        "labels": ("Oásis", "Miragens", "Dunas", "Areia", "Cânion", "Caravana", "Elástica", "Trem", "Bazar", "Pirâmide"),
    },
    5: {
        "name": "Galáxia das Frases",
        "short": "Galáxia",
        "unit": "frases",
        "skill": "frases",
        "music": "world5",
        "color": (168, 85, 247),
        "titles": (
            "Cápsulas de Recados", "Planetas Bolha", "Trilha dos Cometas", "Escada Estelar de Palavras",
            "Pontes de Asteroides", "Oficina do Foguete", "Cama Elástica dos Planetas", "Trem Espacial",
            "Mercado Lunar", "Portal da Nave do Papaletras",
        ),
        "labels": ("Cápsulas", "Planetas", "Cometas", "Escada", "Asteroides", "Foguete", "Elástica", "Trem", "Mercado", "Nave"),
    },
}

SKILLS = {world: meta["skill"] for world, meta in WORLDS.items()}


def phase_id(world: int, slot: int) -> int:
    return (int(world) - 1) * SLOTS + int(slot)


def split_phase(pid: int) -> tuple[int, int]:
    world, slot = divmod(int(pid) - 1, SLOTS)
    return world + 1, slot + 1


def all_phase_ids() -> list[int]:
    return list(range(1, WORLD_COUNT * SLOTS + 1))


def phase_info(pid: int) -> dict:
    world, slot = split_phase(pid)
    meta = WORLDS[world]
    return {
        "id": int(pid),
        "world": world,
        "slot": slot,
        "title": meta["titles"][slot - 1],
        "label": meta["labels"][slot - 1],
        "background": f"bg_{world}_{slot}",
        "music": meta["music"],
        "skill": meta["skill"],
    }


# ------------------------------------------------------------------ corpus
_PLAIN = re.compile(r"[A-Z]+")
_CV = re.compile(r"[BCDFGJLMNPRSTV]?[AEIOU]")
LETTER_SET = set(VOWELS) | set(CONSONANTS)

PLAIN_WORDS = [item for item in WORDS if _PLAIN.fullmatch(item["upper"])]
SPELL_WORDS = [item for item in PLAIN_WORDS if set(item["upper"]) <= LETTER_SET]
SIMPLE_SYLLABLE_WORDS = [
    item for item in PLAIN_WORDS if all(_CV.fullmatch(piece.upper()) for piece in item["syllables"])
]
CV_SYLLABLES = sorted({piece for family in SYLLABLE_FAMILIES.values() for piece in family})
ENCOUNTERS = ("AI", "AU", "EI", "EU", "OI", "OU", "UI")
CLUSTERS = {
    "BR": ("brinco",),
    "PR": ("praia",),
    "DR": ("pedra",),
    "TR": ("estrela",),
    "GR": ("igreja",),
    "VR": ("livro",),
    "FL": ("flor",),
    "CH": ("chave", "chuva"),
    # "pilha" fica de fora: com N no lugar do L vira "pinha", outra palavra certa.
    "LH": ("folha", "milho", "olho", "ilha", "orelha", "abelha", "espelho"),
    "NH": ("ninho", "banho", "unha", "galinha"),
}
CLUSTER_FIRST = ("B", "P", "D", "T", "G", "V", "F", "C", "L", "N")
CLUSTER_SECOND = ("R", "L", "H")
TRACE_WORDS = ("sol", "mar", "mel", "lua", "rio", "ovo", "uva", "asa")
SUBJECT_ARTICLES = {"O", "A"}
LOOKALIKE = {
    "B": "DP", "D": "BP", "P": "BDR", "M": "NV", "N": "MV", "F": "TL", "T": "FL", "L": "TF",
    "C": "GS", "G": "CJ", "J": "GL", "R": "PN", "S": "CV", "V": "NS",
    "A": "OE", "E": "AO", "I": "LU", "O": "AU", "U": "OV",
}


def initial_vowel(item: dict) -> str | None:
    plain = VOWEL_PLAIN.get(item["initial"], item["initial"])
    return plain if plain in VOWELS else None


def vowel_words(letter: str, sound: bool = False) -> list[dict]:
    """Palavras que começam pela vogal. Com sound=True, tira o ES- (dito "is")."""
    found = [item for item in WORDS if initial_vowel(item) == letter]
    if sound:
        found = [item for item in found if not item["lower"].startswith("es")]
    return found


def same_head(a: str, b: str) -> bool:
    """Sílabas iguais ou que soam igual (CE/SE)."""
    return a == b or HOMOPHONE_SYLLABLES.get(a) == b


def in_sentence(item: dict, sentence: dict) -> bool:
    """A figura é citada na frase (ex.: FLOR em "A fada cuida da flor")."""
    return item["upper"] in sentence["tiles"]


def sentence_text(item: dict, blank: str | None = None) -> str:
    tiles = ["____" if blank and tile == blank else tile for tile in item["tiles"]]
    return " ".join(tiles) + "."


SENTENCE_TEXTS = {sentence_text(item) for item in SENTENCES}
WORD_IDS = {item["id"] for item in WORDS}


# --------------------------------------------------------------- gerador
class WorldGenerator:
    """Sorteia desafios válidos de um mundo, sem repetir o estímulo imediato."""

    def __init__(self, world: int, seed: int | None = None, support: int = 0, rules: dict | None = None):
        self.world = int(world)
        self.rng = random.Random(seed)
        self.support = int(support)
        self.rules = rules or load_rules()
        self.recent: deque[str] = deque(maxlen=6)
        self.position_counts: dict[int, list[int]] = {}
        self.skill = SKILLS[self.world]

    # ----- utilidades
    def count(self, cap: int = 4) -> int:
        table = self.rules.get("alt_counts", {})
        options = table.get(str(max(0, min(4, self.support))), [3])
        return max(2, min(cap, int(self.rng.choice(options))))

    def fresh(self, items: list, key=lambda item: item):
        pool = [item for item in items if f"{self.world}:{key(item)}" not in self.recent]
        picked = self.rng.choice(pool or list(items))
        self.recent.append(f"{self.world}:{key(picked)}")
        return picked

    def place(self, correct, distractors: list, count: int) -> list:
        unique = []
        for item in distractors:
            if item == correct or item in unique:
                continue
            unique.append(item)
        self.rng.shuffle(unique)
        chosen = unique[: max(1, count - 1)]
        counts = self.position_counts.setdefault(len(chosen) + 1, [0] * (len(chosen) + 1))
        lowest = min(counts)
        position = self.rng.choice([index for index, value in enumerate(counts) if value == lowest])
        counts[position] += 1
        chosen.insert(position, correct)
        return chosen

    def word_card(self, item: dict, label: bool = True) -> dict:
        return {"id": item["id"], "label": item["upper"] if label else "", "icon": item["icon"]}

    def text_card(self, key: str, label: str | None = None) -> dict:
        return {"id": key, "label": label if label is not None else key, "icon": None}

    def base(self, kind: str, spoken: str, hint: str, **extra) -> dict:
        payload = {"kind": kind, "skill": self.skill, "spoken": spoken, "hint_spoken": hint, "world": self.world}
        payload.update(extra)
        return payload

    def level_cap(self) -> int:
        return 1 if self.support >= 3 else (2 if self.support >= 1 else 3)

    def words(self, pool: list[dict], cap: int | None = None) -> dict:
        cap = self.level_cap() if cap is None else cap
        limited = [item for item in pool if item["level"] <= cap] or pool
        return self.fresh(limited, key=lambda item: item["id"])

    def sentences(self, predicate=lambda item: True) -> dict:
        pool = [item for item in SENTENCES if predicate(item)]
        return self.fresh(pool, key=lambda item: item["id"])

    def labels_on(self) -> bool:
        return self.support >= 3

    # ----- despacho
    def make(self, slot: int, index: int = 0) -> dict:
        builder = {
            1: self.carry,
            2: self.bubbles,
            3: self.trail,
            4: self.trace,
            5: self.platform,
            6: self.forge,
            7: self.rhythm,
            8: self.train,
            9: self.market,
            10: self.portal,
        }[int(slot)]
        return builder(index)

    # ================================================================ 1 — levar até a cesta
    def carry(self, index: int = 0) -> dict:
        world = self.world
        if world == 1:
            if self.rng.random() < 0.6:
                target = self.fresh(list(VOWELS))
                first, second = self.rng.choice(S.CARRY_VOWEL)
                spoken = S.say(first, S.letter(target), second)
                hint = S.say(S.CARRY_VOWEL_HINT, S.letter(target))
                picture = None
            else:
                target = self.rng.choice(VOWELS)
                item = self.words(vowel_words(target), 3)
                picture = item["icon"]
                spoken = S.say(S.ASK_FIRST_VOWEL, S.word(item), S.CARRY_PICTURE_TO_BASKET)
                hint = S.say(S.HINT_WORD, S.word(item), S.HINT_STARTS_VOWEL, S.letter(target))
            units = list(VOWELS)
            orbs = list(units)
            self.rng.shuffle(orbs)
            return self.base(
                "carry", spoken, hint,
                baskets=[{"key": unit, "label": unit, "icon": None} for unit in units],
                orbs=[{"key": unit, "label": unit} for unit in orbs],
                answer=target, target=target, picture=picture, mouth=mouth_for(target.lower()),
            )
        if world == 2:
            avoid: set[str] = set()
            if self.rng.random() < 0.6:
                target = self.fresh(list(CONSONANTS))
                first, second = self.rng.choice(S.CARRY_CONSONANT)
                spoken = S.say(first, S.letter(target), second)
                hint = S.say(S.CARRY_CONSONANT_HINT, S.letter(target))
                picture = None
            else:
                pool = [item for item in SPELL_WORDS if item["initial"] in CONSONANTS]
                item = self.words(pool, 2)
                target = item["initial"]
                avoid = confusable_letters(item["upper"])
                picture = item["icon"]
                spoken = S.say(S.ASK_FIRST_LETTER, S.word(item), S.CARRY_PICTURE_TO_BASKET)
                hint = S.say(S.HINT_WORD, S.word(item), S.HINT_STARTS_LETTER, S.letter(target))
            others = [char for char in CONSONANTS if char != target and char not in avoid]
            self.rng.shuffle(others)
            units = sorted([target] + others[:4])
            orbs = list(units)
            self.rng.shuffle(orbs)
            return self.base(
                "carry", spoken, hint,
                baskets=[{"key": unit, "label": unit, "icon": None} for unit in units],
                orbs=[{"key": unit, "label": unit} for unit in orbs],
                answer=target, target=target, picture=picture, mouth=mouth_for(target.lower()),
            )
        if world == 3:
            if self.rng.random() < 0.55:
                target = self.fresh(CV_SYLLABLES)
                first, second = self.rng.choice(S.CARRY_SYLLABLE)
                spoken = S.say(first, S.syllable(target), second)
                hint = S.say(S.CARRY_SYLLABLE_HINT, S.syllable(target))
                picture = None
            else:
                item = self.words(SIMPLE_SYLLABLE_WORDS, 2)
                target = item["syllables"][0].upper()
                picture = item["icon"]
                spoken = S.say(S.ASK_FIRST_SYLLABLE, S.word(item), S.CARRY_PICTURE_TO_BASKET)
                hint = S.say(S.HINT_WORD, S.word(item), S.HINT_STARTS_SYLLABLE, S.syllable(target))
            units = [target] + self._near_syllables(target, 4)
            units.sort()
            orbs = list(units)
            self.rng.shuffle(orbs)
            return self.base(
                "carry", spoken, hint,
                baskets=[{"key": unit, "label": unit, "icon": None} for unit in units],
                orbs=[{"key": unit, "label": unit} for unit in orbs],
                answer=target, target=target, picture=picture,
            )
        if world == 4:
            count = 3 if self.support >= 3 else 4
            pool = [item for item in PLAIN_WORDS if len(item["upper"]) <= 7]
            target = self.words(pool, 2)
            others = [item for item in pool if item["id"] != target["id"] and item["initial"] != target["initial"]]
            self.rng.shuffle(others)
            chosen = self.place(target, others, count)
            first, second = self.rng.choice(S.CARRY_WORD)
            spoken = S.say(first, S.word(target), second)
            hint = S.say(S.CARRY_WORD_HINT, S.word(target))
            orbs = list(chosen)
            self.rng.shuffle(orbs)
            return self.base(
                "carry", spoken, hint,
                baskets=[{"key": item["id"], "label": "", "icon": item["icon"]} for item in chosen],
                orbs=[{"key": item["id"], "label": item["upper"]} for item in orbs],
                answer=target["id"], target=target["id"], picture=None,
            )
        sentence = self.sentences()
        blank = sentence["blank"]
        count = 2 if self.support >= 3 else 3
        options = self.place(blank, list(sentence["distractors"]), count)
        return self.base(
            "carry", S.CARRY_SENTENCE,
            S.say(S.HINT_SENTENCE, S.sentence(sentence)),
            baskets=[{"key": "frase", "label": sentence_text(sentence, blank), "icon": None}],
            orbs=[{"key": option, "label": option} for option in options],
            answer=blank, target="frase", picture=sentence["image"], sentence=sentence,
        )

    def _near_syllables(self, target: str, amount: int) -> list[str]:
        consonant, vowel = (target[:-1], target[-1]) if len(target) > 1 else ("", target)
        options = [piece for piece in CV_SYLLABLES if not same_head(piece, target)]
        near = [piece for piece in options if piece[:-1] == consonant or piece[-1] == vowel]
        far = [piece for piece in options if piece not in near]
        self.rng.shuffle(near)
        self.rng.shuffle(far)
        picked: list[str] = []
        for piece in near[: max(2, amount - 1)] + far:
            if not any(same_head(piece, other) for other in picked):
                picked.append(piece)
        return picked[:amount]

    # ================================================================ 2 — bolhas
    def bubbles(self, index: int = 0) -> dict:
        world = self.world
        count = self.count()
        if world == 1:
            groups = {letter: vowel_words(letter, sound=True) for letter in VOWELS}
            letters = [letter for letter, items in groups.items() if len(items) >= 2]
            letter = self.fresh(letters)
            cue = self.rng.choice(groups[letter])
            answer = self.rng.choice([item for item in groups[letter] if item["id"] != cue["id"]])
            distractors = []
            for other in letters:
                if other != letter:
                    distractors.append(self.rng.choice(groups[other]))
            cards = self.place(answer, distractors, count)
            return self.base(
                "bubbles", S.say(S.SAME_SOUND, S.word(cue)),
                S.say(S.HINT_LISTEN_START, S.word(cue), S.word(answer)),
                cue={"icon": cue["icon"], "label": cue["upper"]},
                cards=[self.word_card(item) for item in cards], answer=answer["id"],
                show_text=self.support >= 1, mouth=mouth_for(letter.lower()), caption=letter,
            )
        if world == 2:
            # Resposta: mesma letra E mesmo som (GElo pede GIrafa, nunca JAca).
            pool = [item for item in WORDS if item["initial"] in CONSONANTS and item["phoneme"] in MOUTH]
            groups: dict[tuple[str, str], list[dict]] = {}
            for item in pool:
                groups.setdefault((item["initial"], item["phoneme"]), []).append(item)
            keys = sorted(key for key, items in groups.items() if len(items) >= 2)
            key = self.fresh(keys, key=lambda pair: "".join(pair))
            initial, same = key
            group = groups[key]
            cap = self.level_cap()
            cue = self.words(group, cap)
            answer = self.rng.choice([item for item in group if item["id"] != cue["id"]])
            others = [
                item for item in pool
                if item["initial"] != initial and item["phoneme"] != same and not starts_like(item["upper"], initial)
            ]
            close = [item for item in others if any(same in pair and item["phoneme"] in pair for pair in MINIMAL_PAIRS)]
            rest = [item for item in others if item not in close]
            self.rng.shuffle(close)
            self.rng.shuffle(rest)
            distractors, seen = [], set()
            for item in close + rest:
                if item["initial"] in seen or item["level"] > max(cap, 2):
                    continue
                distractors.append(item)
                seen.add(item["initial"])
            cards = self.place(answer, distractors, count)
            return self.base(
                "bubbles", S.say(S.SAME_LETTER, S.word(cue)),
                S.say(S.HINT_LISTEN_START, S.word(cue), S.word(answer)),
                cue={"icon": cue["icon"], "label": cue["upper"]},
                cards=[self.word_card(item) for item in cards], answer=answer["id"],
                show_text=self.support >= 1, mouth=mouth_for(same), caption=initial,
            )
        if world == 3:
            groups: dict[str, list[dict]] = {}
            for item in SIMPLE_SYLLABLE_WORDS:
                groups.setdefault(item["syllables"][0].upper(), []).append(item)
            heads = [head for head, items in groups.items() if len(items) >= 2]
            head = self.fresh(heads)
            cue = self.rng.choice(groups[head])
            answer = self.rng.choice([item for item in groups[head] if item["id"] != cue["id"]])
            distractors, seen = [], {head}
            others = [item for item in SIMPLE_SYLLABLE_WORDS if not same_head(item["syllables"][0].upper(), head)]
            others.sort(key=lambda item: (item["syllables"][0][0].upper() != head[0], self.rng.random()))
            for item in others:
                first = item["syllables"][0].upper()
                if first in seen:
                    continue
                distractors.append(item)
                seen.add(first)
            cards = self.place(answer, distractors[: count + 2], count)
            return self.base(
                "bubbles", S.say(S.SAME_SYLLABLE, S.word(cue)),
                S.say(S.HINT_LISTEN_START, S.syllable(head), S.word(answer)),
                cue={"icon": cue["icon"], "label": cue["upper"]},
                cards=[self.word_card(item) for item in cards], answer=answer["id"],
                show_text=self.support >= 1, caption=head,
            )
        if world == 4:
            left, right = self.fresh(list(RHYME_PAIRS), key=lambda pair: pair[0])
            if self.rng.random() < 0.5:
                left, right = right, left
            cue, answer = WORD_BY_ID[left], WORD_BY_ID[right]
            distractors = [item for item in WORDS if item["rhyme"] != cue["rhyme"] and item["level"] <= 2]
            cards = self.place(answer, distractors, count)
            return self.base(
                "bubbles", S.say(S.RHYME_ASK, S.word(cue)),
                S.say(S.HINT_LISTEN, S.word(cue), S.word(answer)),
                cue={"icon": cue["icon"], "label": cue["upper"]},
                cards=[self.word_card(item) for item in cards], answer=answer["id"],
                show_text=self.support >= 1, caption="",
            )
        sentence = self.sentences()
        image = WORD_BY_ID[sentence["image"]]
        images = {WORD_BY_ID[item["image"]]["id"] for item in SENTENCES}
        distractors = [
            item for item in WORDS
            if item["id"] != image["id"] and item["level"] <= 2 and item["id"] in images and not in_sentence(item, sentence)
        ]
        cards = self.place(image, distractors, count)
        return self.base(
            "bubbles", S.say(S.BUBBLE_SENTENCE, S.sentence(sentence)),
            S.say(S.HINT_AGAIN, S.sentence(sentence)),
            cue={"icon": None, "label": ""},
            cards=[self.word_card(item, label=False) for item in cards], answer=image["id"],
            show_text=False, caption="", sentence=sentence,
        )

    # ================================================================ 3 — trilha (placa → figura)
    def trail(self, index: int = 0) -> dict:
        world = self.world
        count = self.count()
        if world == 1:
            letter = self.fresh([letter for letter in VOWELS if vowel_words(letter)])
            answer = self.words(vowel_words(letter), 3)
            distractors = [item for item in WORDS if initial_vowel(item) not in (None, letter)]
            cards = self.place(answer, distractors, count)
            return self.base(
                "pick", S.say(S.PICK_VOWEL, S.letter(letter)), S.say(S.HINT_RIGHT_PICTURE, S.word(answer)),
                sign={"text": letter, "icon": None}, cards=[self.word_card(item, self.labels_on()) for item in cards],
                answer=answer["id"], walk=True, letter=letter,
            )
        if world == 2:
            letters = sorted({item["initial"] for item in WORDS if item["initial"] in CONSONANTS})
            letter = self.fresh(letters)
            answer = self.words([item for item in WORDS if item["initial"] == letter], 2)
            distractors = [
                item for item in WORDS
                if item["initial"] in CONSONANTS and item["initial"] != letter and item["level"] <= 2
                and not starts_like(item["upper"], letter)
            ]
            cards = self.place(answer, distractors, count)
            return self.base(
                "pick", S.say(S.PICK_CONSONANT, S.letter(letter)), S.say(S.HINT_RIGHT_PICTURE, S.word(answer)),
                sign={"text": letter, "icon": None}, cards=[self.word_card(item, self.labels_on()) for item in cards],
                answer=answer["id"], walk=True, letter=letter,
            )
        if world == 3:
            answer = self.words(SIMPLE_SYLLABLE_WORDS, 2)
            head = answer["syllables"][0].upper()
            distractors = [item for item in SIMPLE_SYLLABLE_WORDS if not same_head(item["syllables"][0].upper(), head)]
            distractors.sort(key=lambda item: (item["syllables"][0][0].upper() != head[0], self.rng.random()))
            cards = self.place(answer, distractors[: count + 3], count)
            return self.base(
                "pick", S.say(S.PICK_SYLLABLE, S.syllable(head)), S.say(S.HINT_RIGHT_PICTURE, S.word(answer)),
                sign={"text": head, "icon": None}, cards=[self.word_card(item, self.labels_on()) for item in cards],
                answer=answer["id"], walk=True,
            )
        if world == 4:
            answer = self.words([item for item in WORDS if len(item["upper"]) <= 8], 2)
            distractors = [item for item in WORDS if item["id"] != answer["id"] and item["level"] <= 2]
            cards = self.place(answer, distractors, count)
            return self.base(
                "pick", S.PICK_WORD, S.say(S.HINT_SIGN_SAYS, S.word(answer)),
                sign={"text": answer["upper"], "icon": None}, cards=[self.word_card(item, False) for item in cards],
                answer=answer["id"], walk=True,
            )
        sentence = self.sentences()
        image = WORD_BY_ID[sentence["image"]]
        distractors = [item for item in WORDS if item["id"] != image["id"] and item["level"] <= 2 and not in_sentence(item, sentence)]
        cards = self.place(image, distractors, count)
        return self.base(
            "pick", S.PICK_SENTENCE, S.say(S.HINT_SIGN_SAYS, S.sentence(sentence)),
            sign={"text": sentence_text(sentence), "icon": None}, cards=[self.word_card(item, False) for item in cards],
            answer=image["id"], walk=True, sentence=sentence,
        )

    # ================================================================ 4 — traçado
    def trace(self, index: int = 0) -> dict:
        world = self.world
        if world == 5:
            return self.ladder(index)
        if world in (1, 2):
            letters = list(VOWELS) if world == 1 else [char for char in CONSONANTS if char in LETTER_PATHS]
            letter = self.fresh(letters)
            ask, hint = (S.TRACE_VOWEL, S.TRACE_HINT_VOWEL) if world == 1 else (S.TRACE_CONSONANT, S.TRACE_HINT_LETTER)
            return self.base(
                "trace", S.say(ask, S.letter(letter)), S.say(hint, S.letter(letter)),
                glyphs=[_glyph(letter)], answer=letter, picture=None, mouth=mouth_for(letter.lower()),
            )
        if world == 3:
            syllable = self.fresh([piece for piece in CV_SYLLABLES if all(char in LETTER_PATHS for char in piece)])
            return self.base(
                "trace", S.say(S.TRACE_SYLLABLE, S.syllable(syllable)), S.say(S.TRACE_HINT_SYLLABLE, S.syllable(syllable)),
                glyphs=[_glyph(char) for char in syllable], answer=syllable, picture=None,
            )
        item = WORD_BY_ID[self.fresh(list(TRACE_WORDS))]
        return self.base(
            "trace", S.say(S.TRACE_WORD, S.word(item)),
            S.say(S.TRACE_HINT_WORD, *[S.letter(char) for char in item["upper"]]),
            glyphs=[_glyph(char) for char in item["upper"]], answer=item["upper"], picture=item["icon"],
        )

    def ladder(self, index: int = 0) -> dict:
        """Escada de palavras: troca uma letra por vez até a origem virar o destino."""
        easy = self.support >= 3 or index < 2
        pairs = list(LADDER_EASY if easy else LADDER_PUZZLES)
        source, target = self.fresh(pairs, key=lambda pair: "-".join(sorted(pair)))
        if self.rng.random() < 0.5:
            source, target = target, source
        path = shortest_path(source, target)
        intro = (S.LADDER_INTRO, S.LADDER_RULE, S.LADDER_HOW) if index == 0 else ()
        return self.base(
            "ladder", S.say(*intro, S.LADDER_FROM, S.tile(source), S.LADDER_TO, S.tile(target)),
            S.say(S.LADDER_HINT, S.tile(path[1])),
            source=source, target=target, path=path, answer=target,
        )

    # ================================================================ 5 — campo (pegar na ordem)
    def platform(self, index: int = 0) -> dict:
        world = self.world
        stage = int(index) % 3
        decoy_count = 0 if stage < 2 else (1 if self.support >= 3 else 2)
        if world == 1:
            pool = [item for item in PLAIN_WORDS if 2 <= sum(char in VOWELS for char in item["upper"]) <= 3 and len(item["upper"]) <= 6]
            item = self.words(pool, 2)
            units = [char for char in item["upper"] if char in VOWELS]
            template = _template(item["upper"], lambda char: char in VOWELS)
            bag = [char for char in VOWELS if char not in units]
            spoken = S.say(S.PLATFORM_VOWELS, S.word(item), S.IN_ORDER)
            hint = S.say(S.HINT_VOWELS_OF, S.word(item), S.HINT_ARE, *[S.letter(char) for char in units])
            picture = item["icon"]
        elif world == 2:
            pool = [item for item in SPELL_WORDS if 2 <= sum(char in CONSONANTS for char in item["upper"]) <= 3 and len(item["upper"]) <= 6]
            item = self.words(pool, 2)
            units = [char for char in item["upper"] if char in CONSONANTS]
            template = _template(item["upper"], lambda char: char in CONSONANTS)
            bag = [char for char in CONSONANTS if char not in units]
            spoken = S.say(S.PLATFORM_CONSONANTS, S.word(item), S.IN_ORDER)
            hint = S.say(S.HINT_CONSONANTS_OF, S.word(item), S.HINT_ARE, *[S.letter(char) for char in units])
            picture = item["icon"]
        elif world == 3:
            pool = [item for item in SIMPLE_SYLLABLE_WORDS if 2 <= len(item["syllables"]) <= 3]
            item = self.words(pool, 2)
            units = [piece.upper() for piece in item["syllables"]]
            template = list(range(len(units)))
            bag = [piece for piece in CV_SYLLABLES if piece not in units]
            spoken = S.say(S.PLATFORM_SYLLABLES, S.word(item), S.IN_ORDER)
            hint = S.say(S.HINT_SYLLABLES_ARE, *[S.syllable(piece) for piece in units])
            picture = item["icon"]
        elif world == 4:
            pool = [item for item in SPELL_WORDS if 3 <= len(item["upper"]) <= 5]
            item = self.words(pool, 2)
            units = list(item["upper"])
            template = list(range(len(units)))
            bag = [char for char in CONSONANTS if char not in units]
            spoken = S.say(S.PLATFORM_LETTERS, S.word(item), S.IN_ORDER)
            hint = S.say(S.HINT_SPELL, *[S.letter(char) for char in units])
            picture = item["icon"]
        else:
            sentence = self.sentences(lambda entry: len(entry["tiles"]) <= 5)
            units = list(sentence["tiles"])
            template = list(range(len(units)))
            bag = [word for word in sentence["distractors"] if word not in units]
            spoken = S.say(S.HINT_SENTENCE, S.sentence(sentence), S.PLATFORM_SENTENCE)
            hint = S.say(S.HINT_AGAIN, S.sentence(sentence))
            picture = sentence["image"]
        self.rng.shuffle(bag)
        return self.base(
            "platform", spoken, hint,
            units=units, decoys=bag[:decoy_count], template=template, picture=picture, level=stage,
        )

    # ================================================================ 6 — oficina (juntar duas partes)
    def forge(self, index: int = 0) -> dict:
        world = self.world
        count = 2 if self.support >= 4 else min(4, self.count())
        if world == 1:
            pair = self.fresh(list(ENCOUNTERS))
            rows = [
                self.place(pair[0], [char for char in VOWELS if char != pair[0]], count),
                self.place(pair[1], [char for char in VOWELS if char != pair[1]], count),
            ]
            return self.base(
                "forge", S.say(S.FORGE_VOWELS, S.encounter(pair)),
                S.say(S.HINT_FIRST, S.letter(pair[0]), S.HINT_THEN, S.letter(pair[1])),
                rows=rows, answer=[pair[0], pair[1]], joiner="", titles=("Primeira vogal", "Segunda vogal"),
                result=pair, picture=None, display=None,
            )
        if world == 2:
            cluster = self.fresh(list(CLUSTERS))
            item = WORD_BY_ID[self.rng.choice(CLUSTERS[cluster])]
            spot = item["upper"].index(cluster)
            display = item["upper"][:spot] + "__" + item["upper"][spot + 2:]
            rows = [
                self.place(cluster[0], [char for char in CLUSTER_FIRST if char != cluster[0]], count),
                self.place(cluster[1], [char for char in CLUSTER_SECOND if char != cluster[1]], min(3, count)),
            ]
            return self.base(
                "forge", S.say(S.FORGE_CLUSTER, S.word(item), S.FORGE_CLUSTER_ASK),
                S.say(S.HINT_JOIN_LETTER, S.letter(cluster[0]), S.HINT_WITH_LETTER, S.letter(cluster[1])),
                rows=rows, answer=[cluster[0], cluster[1]], joiner="", titles=("Primeira letra", "Segunda letra"),
                result=item["upper"], picture=item["icon"], display=display,
            )
        if world == 3:
            families = list(SYLLABLE_FAMILIES)
            if self.support >= 3:
                families = ["M", "P", "B", "T", "L"]
            consonant = self.rng.choice(families)
            vowel = self.rng.choice(VOWELS)
            target = self.fresh([consonant + vowel])
            rows = [
                self.place(consonant, [char for char in families if char != consonant], count),
                self.place(vowel, [char for char in VOWELS if char != vowel], count),
            ]
            return self.base(
                "forge", S.say(S.FORGE_SYLLABLE, S.syllable(target)),
                S.say(S.HINT_JOIN_LETTER, S.letter(consonant), S.HINT_WITH_VOWEL, S.letter(vowel)),
                rows=rows, answer=[consonant, vowel], joiner="", titles=("Consoante", "Vogal"),
                result=target, picture=None, display=None,
            )
        if world == 4:
            pool = [item for item in SIMPLE_SYLLABLE_WORDS if len(item["syllables"]) == 2]
            item = self.words(pool, 1)
            first, second = (piece.upper() for piece in item["syllables"])
            firsts = [piece for piece in CV_SYLLABLES if piece != first and (piece + second).lower() not in WORD_IDS]
            seconds = [piece for piece in CV_SYLLABLES if piece != second and (first + piece).lower() not in WORD_IDS]
            firsts.sort(key=lambda piece: (piece[0] != first[0], self.rng.random()))
            seconds.sort(key=lambda piece: (piece[-1] != second[-1], self.rng.random()))
            rows = [
                self.place(first, firsts[: count + 1], count),
                self.place(second, seconds[: count + 1], count),
            ]
            return self.base(
                "forge", S.say(S.FORGE_WORD, S.word(item)),
                S.say(S.HINT_FIRST, S.syllable(first), S.HINT_THEN, S.syllable(second)),
                rows=rows, answer=[first, second], joiner="", titles=("Primeira sílaba", "Segunda sílaba"),
                result=item["upper"], picture=item["icon"], display=None,
            )
        pool = [item for item in SENTENCES if item["tiles"][0] in SUBJECT_ARTICLES and len(item["tiles"]) >= 3]
        sentence = self.fresh(pool, key=lambda item: item["id"])
        subject = " ".join(sentence["tiles"][:2])
        predicate = " ".join(sentence["tiles"][2:])
        subjects = [" ".join(item["tiles"][:2]) for item in pool if item["id"] != sentence["id"]]
        predicates = [" ".join(item["tiles"][2:]) for item in pool if item["id"] != sentence["id"]]
        subjects = [text for text in dict.fromkeys(subjects) if f"{text} {predicate}." not in SENTENCE_TEXTS and text != subject]
        predicates = [text for text in dict.fromkeys(predicates) if f"{subject} {text}." not in SENTENCE_TEXTS and text != predicate]
        small = min(3, count)
        rows = [self.place(subject, subjects, small), self.place(predicate, predicates, small)]
        return self.base(
            "forge", S.FORGE_SENTENCE, S.say(S.HINT_RIGHT_SENTENCE, S.sentence(sentence)),
            rows=rows, answer=[subject, predicate], joiner=" ", titles=("Quem", "O que faz"),
            result=sentence_text(sentence), picture=sentence["image"], display=None, sentence=sentence,
        )

    # ================================================================ 7 — tambor
    def rhythm(self, index: int = 0) -> dict:
        world = self.world
        if world == 1:
            pool = [item for item in PLAIN_WORDS if 2 <= sum(char in VOWELS for char in item["upper"]) <= (2 if self.support >= 2 else 4)]
            item = self.words(pool, 2)
            pieces = [char for char in item["upper"] if char in VOWELS]
            spoken_pieces = [S.letter(char) for char in pieces]
            ask, hint_head = S.RHYTHM_VOWELS, S.HINT_VOWELS_OF
        elif world == 2:
            pool = [item for item in SPELL_WORDS if 2 <= sum(char in CONSONANTS for char in item["upper"]) <= (2 if self.support >= 2 else 4)]
            item = self.words(pool, 2)
            pieces = [char for char in item["upper"] if char in CONSONANTS]
            spoken_pieces = [S.letter(char) for char in pieces]
            ask, hint_head = S.RHYTHM_CONSONANTS, S.HINT_CONSONANTS_OF
        elif world == 3:
            pool = [item for item in SIMPLE_SYLLABLE_WORDS if 2 <= len(item["syllables"]) <= (2 if self.support >= 2 else 4)]
            item = self.words(pool)
            pieces = [piece.upper() for piece in item["syllables"]]
            spoken_pieces = [S.syllable(piece) for piece in pieces]
            ask, hint_head = S.RHYTHM_SYLLABLES, None
        elif world == 4:
            pool = [item for item in SPELL_WORDS if 3 <= len(item["upper"]) <= (4 if self.support >= 2 else 5)]
            item = self.words(pool, 3)
            pieces = list(item["upper"])
            spoken_pieces = [S.letter(char) for char in pieces]
            ask, hint_head = S.RHYTHM_LETTERS, None
        else:
            sentence = self.sentences(lambda entry: len(entry["tiles"]) <= (4 if self.support >= 2 else 5))
            pieces = list(sentence["tiles"])
            return self.base(
                "rhythm", S.say(S.RHYTHM_SENTENCE, S.sentence(sentence)),
                S.say(S.HINT_AGAIN, S.sentence(sentence)),
                pieces=pieces, spoken_pieces=[S.tile(piece) for piece in pieces], answer=len(pieces),
                picture=sentence["image"], display=sentence_text(sentence), sentence=sentence,
            )
        if hint_head:
            hint = S.say(hint_head, S.word(item), S.HINT_ARE, *spoken_pieces)
        elif world == 3:
            hint = S.say(S.HINT_SYLLABLES_ARE, *spoken_pieces)
        else:
            hint = S.say(S.HINT_SPELL, *spoken_pieces)
        return self.base(
            "rhythm", S.say(ask, S.word(item)), hint,
            pieces=pieces, spoken_pieces=spoken_pieces, answer=len(pieces), picture=item["icon"], display=item["upper"],
        )

    # ================================================================ 8 — trem (ordenar)
    def train(self, index: int = 0) -> dict:
        world = self.world
        if world in (1, 2):
            letters = list(VOWELS) if world == 1 else list(CONSONANTS)
            size = 3 if self.support >= 3 else (4 if self.support >= 1 or world == 2 else 5)
            picked = sorted(self.rng.sample(letters, size), key=letters.index)
            tiles = _shuffled(self.rng, picked, picked)
            ask = S.ORDER_VOWELS if world == 1 else S.ORDER_CONSONANTS
            return self.base(
                "sequence", ask, S.say(S.HINT_ORDER, *[S.letter(char) for char in picked]),
                tiles=tiles, answer=picked, picture=None, display=None,
            )
        if world == 3:
            pool = [item for item in SIMPLE_SYLLABLE_WORDS if 2 <= len(item["syllables"]) <= (2 if self.support >= 3 else 3)]
            item = self.words(pool, 2)
            parts = [piece.upper() for piece in item["syllables"]]
            extras = [] if self.support >= 4 else _sample(
                self.rng,
                [piece for piece in CV_SYLLABLES if not any(same_head(piece, part) for part in parts)],
                1 if self.support >= 2 else 2,
            )
            return self.base(
                "sequence", S.ORDER_SYLLABLES, S.say(S.HINT_WORD_IS, S.word(item)),
                tiles=_shuffled(self.rng, parts + extras, parts), answer=parts, picture=item["icon"], display=None,
            )
        if world == 4:
            pool = [item for item in SPELL_WORDS if 3 <= len(item["upper"]) <= (4 if self.support >= 2 else 5)]
            item = self.words(pool, 2)
            letters = list(item["upper"])
            extras = [] if self.support >= 2 else _sample(self.rng, [char for char in CONSONANTS if char not in letters], 1)
            return self.base(
                "sequence", S.ORDER_LETTERS, S.say(S.HINT_WORD_IS, S.word(item), S.HINT_SPELL, *[S.letter(char) for char in letters]),
                tiles=_shuffled(self.rng, letters + extras, letters), answer=letters, picture=item["icon"], display=None,
            )
        sentence = self.sentences()
        tiles = list(sentence["tiles"])
        return self.base(
            "sequence", S.ORDER_SENTENCE, S.say(S.HINT_RIGHT_SENTENCE, S.sentence(sentence)),
            tiles=_shuffled(self.rng, tiles, tiles), answer=tiles, picture=sentence["image"], display=None, sentence=sentence,
        )

    # ================================================================ 9 — feira
    def market(self, index: int = 0) -> dict:
        world = self.world
        count = self.count()
        if world in (1, 2):
            letters = list(VOWELS) if world == 1 else list(CONSONANTS)
            letter = self.fresh(letters)
            to_lower = self.rng.random() < 0.6
            near = [char for char in LOOKALIKE.get(letter, "") if char in letters]
            rest = [char for char in letters if char != letter and char not in near]
            self.rng.shuffle(rest)
            options = self.place(letter, near + rest, count)
            if world == 1:
                ask = S.CASE_LOWER_VOWEL if to_lower else S.CASE_UPPER_VOWEL
                hint_head = S.HINT_THIS_VOWEL
            else:
                ask = S.CASE_LOWER_LETTER if to_lower else S.CASE_UPPER_LETTER
                hint_head = S.HINT_THIS_LETTER
            shown = letter if to_lower else letter.lower()
            cards = [self.text_card(char, char.lower() if to_lower else char) for char in options]
            return self.base(
                "pick", S.say(ask, S.letter(letter)), S.say(hint_head, S.letter(letter)),
                sign={"text": shown, "icon": None}, cards=cards, answer=letter,
            )
        if world == 3:
            if index % 3 == 2:
                item = self.words(SIMPLE_SYLLABLE_WORDS, 2)
                head = item["syllables"][0].upper()
                options = self.place(head, self._near_syllables(head, count + 1), count)
                return self.base(
                    "pick", S.PICTURE_FIRST_SYLLABLE,
                    S.say(S.HINT_PICTURE_IS, S.word(item), S.HINT_STARTS_WITH, S.syllable(head)),
                    sign={"text": None, "icon": item["icon"]}, cards=[self.text_card(piece) for piece in options], answer=head,
                )
            target = self.fresh(CV_SYLLABLES)
            options = self.place(target, self._near_syllables(target, count + 1), count)
            return self.base(
                "pick", S.say(S.DICTATION_SYLLABLE, S.syllable(target)), S.say(S.HINT_LISTEN, S.syllable(target)),
                sign={"text": None, "icon": None, "listen": True}, cards=[self.text_card(piece) for piece in options], answer=target,
            )
        if world == 4:
            if index % 4 == 2:
                left, right = self.fresh(list(RHYME_PAIRS), key=lambda pair: pair[0])
                if self.rng.random() < 0.5:
                    left, right = right, left
                cue, answer = WORD_BY_ID[left], WORD_BY_ID[right]
                distractors = [item for item in WORDS if item["rhyme"] != cue["rhyme"] and item["level"] <= 2]
                cards = self.place(answer, distractors, count)
                return self.base(
                    "pick", S.say(S.RHYME_ASK, S.word(cue)), S.say(S.HINT_LISTEN, S.word(cue), S.word(answer)),
                    sign={"text": cue["upper"], "icon": cue["icon"]}, cards=[self.word_card(item) for item in cards], answer=answer["id"],
                )
            answer = self.words(WORDS, 2)
            distractors = [item for item in WORDS if item["id"] != answer["id"] and item["level"] <= 2]
            distractors.sort(key=lambda item: (item["initial"] != answer["initial"], self.rng.random()))
            cards = self.place(answer, distractors[: count + 2], count)
            if self.rng.random() < 0.65:
                return self.base(
                    "pick", S.MARKET_WRITE, S.say(S.HINT_WORD_IS, S.word(answer)),
                    sign={"text": None, "icon": answer["icon"]}, cards=[self.text_card(item["id"], item["upper"]) for item in cards],
                    answer=answer["id"],
                )
            return self.base(
                "pick", S.MARKET_READ, S.say(S.HINT_SIGN_SAYS, S.word(answer)),
                sign={"text": answer["upper"], "icon": None}, cards=[self.word_card(item, False) for item in cards],
                answer=answer["id"],
            )
        sentence = self.sentences()
        image = sentence["image"]
        others = [item for item in SENTENCES if item["image"] != image and not in_sentence(WORD_BY_ID[image], item)]
        options = self.place(sentence, others, min(3, count))
        return self.base(
            "pick", S.MARKET_SENTENCE, S.say(S.HINT_RIGHT_SENTENCE, S.sentence(sentence)),
            sign={"text": None, "icon": image}, cards=[self.text_card(item["id"], sentence_text(item)) for item in options],
            answer=sentence["id"], wide=True,
        )

    # ================================================================ 10 — portal (revisão do mundo)
    def portal_plan(self, rounds: int) -> list[str]:
        kinds = {
            1: ["listen", "initial", "rhythm", "order"],
            2: ["listen", "initial", "rhythm", "order"],
            3: ["listen", "initial", "rhythm", "order"],
            4: ["write", "rhyme", "spell", "rhythm"],
            5: ["lacuna", "ordem", "sentido", "lacuna"],
        }[self.world]
        plan = list(kinds)
        self.rng.shuffle(plan)
        return plan[:rounds]

    def portal(self, index: int = 0, kind: str | None = None) -> dict:
        world = self.world
        kind = kind or self.portal_plan(4)[index % 4]
        count = self.count()
        if kind == "rhythm":
            return self.rhythm(index)
        if kind in ("order", "spell", "ordem"):
            return self.train(index)
        if kind == "listen":
            if world == 3:
                return self.market(0)
            letters = list(VOWELS) if world == 1 else list(CONSONANTS)
            letter = self.fresh(letters)
            options = self.place(letter, [char for char in letters if char != letter], count)
            ask = S.LISTEN_VOWEL if world == 1 else S.LISTEN_LETTER
            return self.base(
                "pick", S.say(ask, S.letter(letter)), S.say(S.HINT_LISTEN, S.letter(letter)),
                sign={"text": None, "icon": None, "listen": True}, cards=[self.text_card(char) for char in options], answer=letter,
            )
        if kind == "initial":
            if world == 3:
                return self.market(2)
            if world == 1:
                letter = self.rng.choice(VOWELS)
                item = self.words(vowel_words(letter), 3)
                letters, ask, hint_tail = list(VOWELS), S.ASK_FIRST_VOWEL, S.HINT_STARTS_VOWEL
            else:
                item = self.words([entry for entry in WORDS if entry["initial"] in CONSONANTS], 2)
                letter = item["initial"]
                letters, ask, hint_tail = list(CONSONANTS), S.ASK_FIRST_LETTER, S.HINT_STARTS_LETTER
            avoid = confusable_letters(item["upper"])
            options = self.place(letter, [char for char in letters if char != letter and char not in avoid], count)
            return self.base(
                "pick", S.say(ask, S.word(item)), S.say(S.HINT_WORD, S.word(item), hint_tail, S.letter(letter)),
                sign={"text": None, "icon": item["icon"]}, cards=[self.text_card(char) for char in options], answer=letter,
            )
        if kind == "write":
            return self.market(0)
        if kind == "rhyme":
            return self.market(2)
        if kind == "sentido":
            heard = self.bubbles(index)
            return heard | {
                "kind": "pick",
                "spoken": S.say(S.LISTEN_SENTENCE_PICK, S.sentence(heard["sentence"])),
                "sign": {"text": None, "icon": None, "listen": True},
            }
        sentence = self.sentences()
        blank = sentence["blank"]
        options = self.place(blank, list(sentence["distractors"]), 2 if self.support >= 4 else min(4, count))
        return self.base(
            "pick", S.CLOZE_SENTENCE, S.say(S.HINT_SENTENCE, S.sentence(sentence)),
            sign={"text": sentence_text(sentence, blank), "icon": sentence["image"]},
            cards=[self.text_card(option) for option in options], answer=blank,
        )


def _glyph(char: str) -> dict:
    return {"char": char, "strokes": [list(map(tuple, stroke)) for stroke in LETTER_PATHS[char]]}


def _template(upper: str, blank) -> list:
    template, position = [], 0
    for char in upper:
        if blank(char):
            template.append(position)
            position += 1
        else:
            template.append(char)
    return template


def _sample(rng: random.Random, items: list, amount: int) -> list:
    items = list(items)
    rng.shuffle(items)
    return items[:amount]


def _shuffled(rng: random.Random, tiles: list, avoid: list | None = None) -> list:
    tiles = list(tiles)
    for _ in range(6):
        rng.shuffle(tiles)
        if avoid is None or tiles[: len(avoid)] != list(avoid):
            break
    if avoid is not None and tiles[: len(avoid)] == list(avoid) and len(tiles) > 1:
        tiles[0], tiles[1] = tiles[1], tiles[0]
    return tiles
