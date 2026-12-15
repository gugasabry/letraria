"""Motor adaptativo: apoio graduado, reversível e independente do relógio.

A dificuldade escolhida pelo jogador limita o apoio:
fácil vai de 1 a 4 (muitas dicas), intermediário de 0 a 1 (poucas dicas)
e difícil fica sempre em 0 (sem dicas).
"""

from __future__ import annotations

import time
from collections import deque

from data.pedagogical_db import load_rules

DIFFICULTIES = ("facil", "intermediario", "dificil")
LEGACY_MODES = {"adaptativo": "facil", "guiado": "facil", "autonomo": "intermediario"}
SUPPORT_RANGE = {"facil": (1, 4), "intermediario": (0, 1), "dificil": (0, 0)}
HINTS_PER_ROUND = {"facil": 99, "intermediario": 1, "dificil": 0}


def normalize_difficulty(value: str | None) -> str:
    value = LEGACY_MODES.get(value or "", value or "")
    return value if value in DIFFICULTIES else "facil"


class AdaptiveEngine:
    def __init__(self, mode: str = "facil", rules: dict | None = None):
        self.rules = rules or load_rules()
        self.mode = normalize_difficulty(mode)
        self.support = min(self._ceiling(), self._floor() + 1)
        self.recent: deque[dict] = deque(maxlen=int(self.rules.get("window", 6)))
        self.skills: dict[str, dict] = {}
        self.events: list[dict] = []
        self._streak_correct = 0
        self._streak_wrong = 0

    @property
    def difficulty(self) -> str:
        return self.mode

    def set_mode(self, mode: str) -> None:
        self.mode = normalize_difficulty(mode)
        self.support = self._clamp(self.support)

    def hints_per_round(self) -> int:
        return HINTS_PER_ROUND[self.mode]

    def _floor(self) -> int:
        return SUPPORT_RANGE[self.mode][0]

    def _ceiling(self) -> int:
        return SUPPORT_RANGE[self.mode][1]

    def _clamp(self, level: int) -> int:
        return max(self._floor(), min(self._ceiling(), int(level)))

    def record(
        self,
        skill: str,
        correct: bool,
        response_time: float = 0.0,
        hints: int = 0,
        phase_id: int = 0,
        repeated: bool = False,
    ) -> int:
        slow_limit = float(self.rules.get("slow_seconds", 12))
        slow = response_time >= slow_limit
        entry = {
            "skill": skill,
            "correct": bool(correct),
            "response_time": float(response_time),
            "hints": int(hints),
            "phase_id": phase_id,
            "repeated": repeated,
            "slow": slow,
            "ts": time.time(),
            "support": self.support,
        }
        self.recent.append(entry)
        self.events.append(entry)
        bucket = self.skills.setdefault(skill, {"correct": 0, "wrong": 0, "hints": 0, "time": 0.0})
        bucket["hints"] += int(hints)
        bucket["time"] += float(response_time)
        if correct:
            bucket["correct"] += 1
            self._streak_correct += 1
            self._streak_wrong = 0
        else:
            bucket["wrong"] += 1
            self._streak_wrong += 1
            self._streak_correct = 0
        self._rebalance(correct, slow, hints)
        entry["support_after"] = self.support
        return self.support

    def note_help(self, skill: str) -> int:
        """Pedir ajuda sobe um degrau de apoio sem contar como erro."""
        bucket = self.skills.setdefault(skill, {"correct": 0, "wrong": 0, "hints": 0, "time": 0.0})
        bucket["hints"] += 1
        self._streak_correct = 0
        self.support = self._clamp(self.support + 1)
        return self.support

    def _rebalance(self, correct: bool, slow: bool, hints: int) -> None:
        errors_needed = int(self.rules.get("errors_to_raise", 2))
        corrects_needed = int(self.rules.get("corrects_to_lower", 4))
        recent_wrong = sum(1 for item in list(self.recent)[-3:] if not item["correct"])
        raise_support = recent_wrong >= errors_needed
        if (not correct) and slow and self.rules.get("slow_only_with_error", True):
            raise_support = True
        if raise_support or (hints and not correct):
            self.support = self._clamp(self.support + 1)
            self._streak_correct = 0
            return
        recent = list(self.recent)[-corrects_needed:]
        if (
            correct
            and self._streak_correct >= corrects_needed
            and len(recent) >= corrects_needed
            and all(item["correct"] and item["hints"] == 0 for item in recent)
        ):
            self.support = self._clamp(self.support - 1)
            self._streak_correct = 0

    def mastery(self, skill: str) -> float:
        bucket = self.skills.get(skill)
        if not bucket:
            return 0.45
        total = bucket["correct"] + bucket["wrong"]
        if total <= 0:
            return 0.45
        ratio = bucket["correct"] / total
        hint_penalty = min(0.25, bucket["hints"] * 0.03)
        return max(0.0, min(1.0, ratio - hint_penalty))

    def mastery_map(self) -> dict[str, float]:
        skills = set(self.skills) | {"vogais", "consoantes", "silabas", "palavras", "frases"}
        return {skill: round(self.mastery(skill), 3) for skill in skills}

    def weak_skills(self, limit: int = 3) -> list[str]:
        ranking = sorted(self.mastery_map().items(), key=lambda item: item[1])
        return [skill for skill, _score in ranking[:limit]]

    def highlight(self) -> bool:
        return self.support >= 1

    def show_arrow(self) -> bool:
        return self.support >= 2

    def simplify(self) -> bool:
        return self.support >= 3

    def snapshot(self) -> dict:
        return {
            "mode": self.mode,
            "support": self.support,
            "skills": self.skills,
            "streak_correct": self._streak_correct,
            "streak_wrong": self._streak_wrong,
        }

    def restore(self, payload: dict | None) -> None:
        if not payload:
            self.support = min(self._ceiling(), self._floor() + 1)
            return
        self.skills = payload.get("skills", {})
        self._streak_correct = int(payload.get("streak_correct", 0))
        self._streak_wrong = int(payload.get("streak_wrong", 0))
        self.support = self._clamp(int(payload.get("support", self._floor())))
