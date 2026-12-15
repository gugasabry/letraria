"""Celebração depois de cada fase, com as estrelas do mundo e a meta."""

from __future__ import annotations

import math

import pygame

from data import speech as S
from data.worlds import WORLDS
from graphics.art import Backdrop
from graphics.look import GOLD, INK, WHITE, draw_button, draw_hero, round_box, text


def draw_star(surface, x, y, color, outer=28, inner=12):
    points = []
    for step in range(10):
        angle = -math.pi / 2 + step * math.pi / 5
        radius = outer if step % 2 == 0 else inner
        points.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
    pygame.draw.polygon(surface, color, points)


class ResultsScene:
    def __init__(self, app):
        self.app = app
        self.index = 0
        result = app.last_result
        self.phase = result["phase"]
        self.backdrop = Backdrop(self.phase["background"], darken=70)

    def on_enter(self):
        self.app.audio.play_music("victory")
        self.app.reload_profile()
        stars = max(0, min(3, int(self.app.last_result["stars"])))
        self.app.speak(S.RESULT_STARS[stars])

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        if inp.left or inp.right or inp.up or inp.down:
            self.index = 1 - self.index
            self.app.audio.play_sfx("navigate")
            return
        if inp.click:
            for index, rect in enumerate(self._buttons()):
                if rect.collidepoint(inp.mouse):
                    self.index = index
                    self._pick()
            return
        if inp.confirm:
            self._pick()
        elif inp.back:
            self.app.after_results()

    def _pick(self):
        self.app.audio.play_sfx("select")
        if self.index == 0:
            self.app.after_results()
        else:
            self.app.goto("phase", phase_id=self.phase["id"])

    def _buttons(self):
        return [pygame.Rect(390, 470 + index * 80, 500, 64) for index in range(2)]

    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        result = self.app.last_result
        world = self.phase["world"]
        card = pygame.Rect(280, 60, 720, 620)
        round_box(surface, card, (15, 23, 42), WORLDS[world]["color"], 28, 5)
        text(surface, fonts, self.phase["title"], 40, (card.centerx, 100), WHITE, None, "midtop")
        for index in range(3):
            color = GOLD if index < result["stars"] else (71, 85, 105)
            draw_star(surface, 530 + index * 110, 230, color, 40, 17)
        stars = self.app.save.world_stars(self.app.profile, world)
        goal = self.app.save.star_goal(self.app.profile)
        bar = pygame.Rect(380, 330, 520, 26)
        pygame.draw.rect(surface, (30, 41, 59), bar, border_radius=13)
        pygame.draw.rect(surface, GOLD, (bar.x, bar.y, int(bar.w * min(1.0, stars / 30)), bar.h), border_radius=13)
        mark = bar.x + int(bar.w * goal / 30)
        pygame.draw.line(surface, WHITE, (mark, bar.y - 6), (mark, bar.bottom + 6), 3)
        pygame.draw.rect(surface, WHITE, bar, 2, border_radius=13)
        text(surface, fonts, f"★ {stars} / 30", 26, (card.centerx, 372), (254, 240, 138), None, "midtop")
        labels = ["Continuar", "Jogar de novo"]
        fills = [(22, 163, 74), (37, 99, 235)]
        for index, (rect, label) in enumerate(zip(self._buttons(), labels)):
            draw_button(surface, fonts, rect, label, fills[index], WHITE, index == self.index)
        draw_hero(surface, 170, 600, self.app.tick, scale=1.4, facing=1, moving=False, support=True, world=world)
