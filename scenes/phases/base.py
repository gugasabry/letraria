"""Cena de fase: rodadas, dicas por dificuldade, pausa, estrelas e vitória.

A mecânica de cada rodada vem de scenes/phases/mechanics.py, escolhida pelo
tipo do desafio. Assim a mesma fase serve a todos os mundos.
"""

from __future__ import annotations

import math
import random

import pygame

from config import is_constrained
from data import speech as S
from data.worlds import WORLDS, WorldGenerator, phase_info
from graphics.art import Backdrop
from graphics.kit import Floaters, Particles
from graphics.look import (
    GOLD,
    INK,
    LISTEN_BUTTON,
    MAP_BUTTON,
    WHITE,
    draw_button,
    draw_mouth_widget,
    glass,
    overlay,
    round_box,
    text,
)
from ui.widgets import Menu

CELEBRATE = 1.2


class PhaseScene:
    def __init__(self, app, pid: int):
        self.app = app
        self.info = phase_info(pid)
        self.phase_id = pid
        self.world = self.info["world"]
        self.slot = self.info["slot"]
        self.backdrop = Backdrop(self.info["background"], darken=40)
        self.challenges: list[dict] = []
        self.index = 0
        self.challenge: dict = {}
        self.mechanic = None
        self.correct = 0
        self.attempts = 0
        self.hints = 0
        self.round_hints = 0
        self.round_misses = 0
        self.time_in_round = 0.0
        self.arm = 0.0
        self.celebrate = 0.0
        self.paused = False
        self.victory = False
        self.victory_time = 0.0
        self.message = ""
        self.message_time = 0.0
        self.mouth_time = 0.0
        self.particles = Particles(16)
        self.floaters = Floaters()
        self.rng = random.Random()
        self.pause_menu = Menu([])

    # ------------------------------------------------------------ início
    def on_enter(self) -> None:
        seed = self.app.seed_for(self.phase_id)
        self.app.active_seed = seed
        self.rng = random.Random(seed)
        support = self.app.adaptive.support
        generator = WorldGenerator(self.world, seed, support)
        self.generator = generator
        rounds = 3 if support >= 3 else 4
        if self.slot == 10:
            plan = generator.portal_plan(rounds)
            self.challenges = [generator.portal(index, kind) for index, kind in enumerate(plan)]
        else:
            self.challenges = [generator.make(self.slot, index) for index in range(rounds)]
        light = is_constrained() or self.app.settings.get("comfort") or self.app.settings.get("reduce_motion")
        self.particles = Particles(12 if light else 42)
        options = [("continuar", "Continuar"), ("ouvir", "Ouvir de novo")]
        if self.app.difficulty != "dificil":
            options.append(("ajuda", "Pedir dica"))
        options.append(("sair", "Voltar ao mapa"))
        self.pause_menu = Menu(options, icons={"sair": "map"})
        self.index = 0
        self.app.audio.play_music(self.info["music"])
        self.begin_round()

    def begin_round(self) -> None:
        from scenes.phases.mechanics import MECHANICS

        self.challenge = self.challenges[self.index]
        self.time_in_round = 0.0
        self.round_hints = 0
        self.round_misses = 0
        self.arm = 0.35
        self.message = ""
        self.mouth_time = 2.2
        self.mechanic = MECHANICS[self.challenge["kind"]](self)
        self.say_prompt()

    def say_prompt(self) -> None:
        self.app.speak(self.challenge["spoken"])
        self.mouth_time = 2.2

    def explain_goal(self) -> None:
        goal = S.PHASE_GOALS[(self.world - 1) * 10 + self.slot - 1]
        self.app.speak(S.say(self.info["title"] + ".", goal))
        self._toast(goal, 5.0)

    # ------------------------------------------------------------ dificuldade
    @property
    def difficulty(self) -> str:
        return self.app.difficulty

    def show_answer_hint(self) -> bool:
        if self.difficulty == "dificil":
            return False
        if self.difficulty == "intermediario":
            return self.round_misses >= 2 or self.round_hints > 0
        return self.round_misses > 0 or self.round_hints > 0

    def show_hint_arrow(self) -> bool:
        if self.difficulty != "facil":
            return False
        return self.show_answer_hint() and (self.app.adaptive.support >= 2 or self.round_misses >= 2)

    def labels_help(self) -> bool:
        """Mostra a escrita junto das figuras (só no fácil com bastante apoio)."""
        return self.difficulty == "facil" and self.app.adaptive.support >= 3

    def tolerance(self, easy: float, normal: float, hard: float) -> float:
        if self.difficulty == "dificil":
            return hard
        if self.difficulty == "intermediario":
            return normal
        return easy

    # ------------------------------------------------------------ laço
    def update(self, dt: float, inp) -> None:
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        self.particles.update(dt)
        self.floaters.update(dt)
        self.message_time = max(0.0, self.message_time - dt)
        self.mouth_time = max(0.0, self.mouth_time - dt)
        if self.victory:
            self.victory_time += dt
            if (inp.confirm or inp.click) and self.victory_time > 0.6:
                self.app.show_results(self._payload())
            return
        if self.paused:
            self._paused(inp)
            return
        if inp.click and MAP_BUTTON.collidepoint(inp.mouse):
            self.app.goto("map", world=self.world, slot=self.slot)
            return
        if inp.listen or (inp.click and LISTEN_BUTTON.collidepoint(inp.mouse)):
            self.say_prompt()
            return
        if inp.pause:
            self.paused = True
            self.app.audio.play_sfx("pause")
            return
        if inp.explain:
            self.explain_goal()
        if inp.emote:
            self.mechanic.wave()
        if self.celebrate > 0:
            self.celebrate -= dt
            self.mechanic.ambient(dt, inp)
            if self.celebrate <= 0:
                self._advance()
            return
        if inp.hint or (inp.tip and not self.mechanic.modal):
            self.give_hint()
            return
        self.time_in_round += dt
        if self.arm > 0:
            self.arm -= dt
            self.mechanic.ambient(dt, inp)
            return
        self.mechanic.play(dt, inp)

    def _paused(self, inp) -> None:
        choice = self.pause_menu.handle(inp, pygame.Rect(420, 220, 440, 330))
        if choice == "__nav__":
            self.app.audio.play_sfx("navigate")
        elif choice == "continuar" or inp.back:
            self.paused = False
        elif choice == "ouvir":
            self.paused = False
            self.say_prompt()
        elif choice == "ajuda":
            self.paused = False
            self.give_hint()
        elif choice == "sair":
            self.app.goto("map", world=self.world, slot=self.slot)

    # ------------------------------------------------------------ dicas, acertos e erros
    def give_hint(self) -> None:
        if self.difficulty == "dificil":
            self.app.speak(S.NO_HINTS)
            self._toast(S.NO_HINTS, 2.4)
            return
        if self.round_hints >= self.app.adaptive.hints_per_round():
            self.app.speak(S.ONE_HINT)
            self._toast(S.ONE_HINT, 2.4)
            return
        self.hints += 1
        self.round_hints += 1
        self.app.adaptive.note_help(self.challenge["skill"])
        self.app.audio.play_sfx("hint")
        self.app.speak(self.challenge.get("hint_spoken") or self.challenge["spoken"])
        self._toast("Olhe a pista brilhando!", 2.4)
        self.mouth_time = 2.4
        self.app.save_adaptive()

    def _toast(self, message: str, seconds: float) -> None:
        self.message = message
        self.message_time = seconds

    def succeed(self) -> None:
        if self.celebrate > 0 or self.victory:
            return
        self.attempts += 1
        self.correct += 1
        self._record(True)
        self.app.audio.play_sfx("correct", streak=self.correct)
        burst = 6 if (self.app.settings.get("comfort") or is_constrained()) else 22
        self.particles.burst(640, 300, (250, 204, 21), burst)
        self.particles.burst(640, 320, (255, 255, 255), max(4, burst // 2), speed=90)
        praise = self.rng.choice(S.PRAISE)
        self.floaters.add(praise, 640, 320, (250, 204, 21))
        self.app.speak(praise)
        self.celebrate = CELEBRATE

    def _advance(self) -> None:
        self.index += 1
        if self.index >= len(self.challenges):
            self.victory = True
            self.victory_time = 0.0
            self.app.audio.play_sfx("fanfare")
            self._finish_phase()
        else:
            self.begin_round()

    def miss(self, note: str | None = None) -> None:
        self.attempts += 1
        self.round_misses += 1
        self._record(False)
        self.app.audio.play_sfx("wrong")
        self.floaters.add("Quase", 640, 300, (251, 146, 60))
        if self.difficulty == "facil":
            self._toast(note or S.MISS_SOFT, 2.0)
            self.app.speak(S.say(S.MISS_SOFT, self.challenge.get("hint_spoken") or ""))
        elif self.difficulty == "intermediario":
            self._toast(S.MISS_SOFT, 1.8)
            self.app.speak(S.MISS_SOFT)
        else:
            self._toast(S.MISS_TRY, 1.8)
            self.app.speak(S.MISS_TRY)
        self.mouth_time = 2.0

    def _record(self, correct: bool) -> None:
        skill = self.challenge.get("skill", self.info["skill"])
        support = self.app.adaptive.record(
            skill, correct, response_time=self.time_in_round, hints=self.round_hints, phase_id=self.phase_id,
        )
        if self.app.profile:
            self.app.save.record_event(self.app.profile["id"], {
                "phase_id": self.phase_id,
                "skill": skill,
                "correct": correct,
                "response_time": self.time_in_round,
                "hints": self.round_hints,
                "support": support,
                "mode": self.app.adaptive.mode,
            })
        self.time_in_round = 0.0

    def _finish_phase(self) -> None:
        self.app.audio.play_music("victory")
        if not self.app.profile:
            return
        self.app.save.complete_phase(self.app.profile["id"], self.phase_id, self.stars(), self.accuracy())
        self.app.save_adaptive()
        self.app.reload_profile()

    def stars(self) -> int:
        misses = self.attempts - self.correct
        allowance = 1 if self.difficulty == "facil" else 0
        if misses <= allowance:
            return 3
        if misses <= allowance + 2:
            return 2
        return 1

    def accuracy(self) -> float:
        return self.correct / max(1, self.attempts)

    def _payload(self) -> dict:
        return {
            "phase": self.info,
            "stars": self.stars(),
            "accuracy": self.accuracy(),
            "correct": self.correct,
            "attempts": self.attempts,
            "hints": self.hints,
        }

    # ------------------------------------------------------------ desenho
    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface)
        self.mechanic.draw(surface)
        self.particles.draw(surface)
        self.floaters.draw(surface, self.app.fonts)
        self._hud(surface)
        mouth = self.challenge.get("mouth")
        kind = self.challenge["kind"]
        if (mouth and self.mouth_time > 0 and kind != "bubbles"
                and (kind == "trace" or self.show_answer_hint())):
            draw_mouth_widget(surface, self.app.fonts, 1200, 150, mouth, self.challenge.get("caption") or self.challenge.get("answer", ""),
                              self.app.tick, talking=True, scale=0.55)
        if self.message_time > 0 and self.message:
            lines = self.app.fonts.wrap(self.message, 22, 640)[:3]
            toast = pygame.Rect(300, 92, 680, 22 + 28 * len(lines))
            glass(surface, toast, (15, 23, 42, 230), GOLD, 16, 3)
            for row, line in enumerate(lines):
                text(surface, self.app.fonts, line, 22, (toast.centerx, toast.y + 25 + 28 * row), WHITE, None, "center")
        if self.paused:
            self._pause(surface)
        if self.victory:
            self._victory(surface)

    def _hud(self, surface) -> None:
        fonts = self.app.fonts
        color = WORLDS[self.world]["color"]
        draw_button(surface, fonts, MAP_BUTTON, "MAPA", (51, 65, 85), (148, 163, 184), False)
        pygame.draw.rect(surface, (245, 158, 11), LISTEN_BUTTON, border_radius=12)
        _speaker(surface, LISTEN_BUTTON.center, 14)
        bar = pygame.Rect(238, 14, 720, 58)
        pygame.draw.rect(surface, (15, 23, 42), bar, border_radius=18)
        pygame.draw.rect(surface, color, bar, 3, border_radius=18)
        text(surface, fonts, self.info["title"], 26, (bar.x + 22, bar.centery), WHITE, None, "midleft")
        stars = self.app.save.world_stars(self.app.profile, self.world) if self.app.profile else 0
        box = pygame.Rect(972, 14, 168, 58)
        pygame.draw.rect(surface, (15, 23, 42), box, border_radius=16)
        pygame.draw.rect(surface, GOLD, box, 3, border_radius=16)
        text(surface, fonts, f"★ {stars} / 30", 22, (box.centerx, box.y + 6), GOLD, None, "midtop")
        for step in range(len(self.challenges)):
            if step < self.index or (step == self.index and self.celebrate > 0):
                tone = GOLD
            elif step == self.index and not self.victory:
                tone = (56, 189, 248)
            else:
                tone = (71, 85, 105)
            pygame.draw.circle(surface, tone, (box.centerx - (len(self.challenges) - 1) * 11 + step * 22, box.y + 44), 6)

    def _pause(self, surface) -> None:
        from ui.theme import footer, modal

        modal(surface, self.app.fonts, pygame.Rect(380, 110, 520, 410), "Pausa", subtitle=self.info["title"])
        self.pause_menu.draw(surface, self.app.fonts, self.app.palette, pygame.Rect(420, 220, 440, 330), self.app.tick)
        footer(surface, self.app.fonts, self.app.input.device, [("nav", "Escolher"), ("confirm", "Confirmar"),
                                                                ("back", "Continuar")])

    def _victory(self, surface) -> None:
        from scenes.results_scene import draw_star

        surface.blit(overlay(surface.get_size(), (15, 23, 42, 110)), (0, 0))
        card = pygame.Rect(300, 150, 680, 400)
        round_box(surface, card, (15, 23, 42), GOLD, 28, 6)
        text(surface, self.app.fonts, self.info["title"], 38, (card.centerx, 185), WHITE, None, "midtop")
        stars = self.stars()
        for index in range(3):
            grow = min(1.0, max(0.0, (self.victory_time - index * 0.25) / 0.3))
            color = GOLD if index < stars else (71, 85, 105)
            draw_star(surface, 520 + index * 120, 300, color, int(36 * grow) + 1, int(15 * grow) + 1)
        draw_button(surface, self.app.fonts, pygame.Rect(430, 420, 420, 64), "CONTINUAR", (22, 163, 74), (254, 240, 138), True)

    # ------------------------------------------------------------ autoteste
    def debug_solve(self) -> None:
        """Caminho real de acerto, usado pelo autoteste."""
        self.arm = 0
        if self.celebrate > 0:
            self.celebrate = 0
            self._advance()
            return
        self.mechanic.solve()


def _speaker(surface, center, size):
    x, y = center
    pygame.draw.rect(surface, WHITE, (x - size, y - size // 2, size // 2 + 2, size))
    pygame.draw.polygon(surface, WHITE, [(x - size // 2, y - size // 2), (x + 2, y - size), (x + 2, y + size), (x - size // 2, y + size // 2)])
    for radius in (6, 11):
        pygame.draw.arc(surface, WHITE, pygame.Rect(x - radius + 4, y - radius, radius * 2, radius * 2), -0.9, 0.9, 2)


def draw_speaker(surface, center, size=14):
    _speaker(surface, center, size)
