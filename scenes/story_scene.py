"""História dialogada: prólogo, chegadas, fugas e final.

Um toque completa o texto; outro toque passa para a próxima fala.
Não há avanço automático. VOLTAR pula a história.
"""

from __future__ import annotations

import math

import pygame

from config import HEIGHT, WIDTH
from data.worlds import WORLDS
from graphics.art import Backdrop, draw_papaletras
from graphics.look import GOLD, INK, WHITE, draw_hero, mix, text

BOX = pygame.Rect(50, 486, 1180, 214)
BORDER = 4
PORTRAIT_W = 220
LEO_PORTRAIT_SCALE = 1.26  # 118 * 1.26 ≈ 149 px contra 240 px do Papaletras
CHARS_PER_SECOND = 40
SPEAKER_STYLE = {
    "narradora": ((13, 148, 136), "NARRADORA"),
    "leo": ((37, 99, 235), "LÉO"),
    "papaletras": ((147, 51, 234), "DR. PAPALETRAS"),
}
PORTRAIT = {"leo", "papaletras"}


def out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def reading_time(content: str) -> float:
    """Tempo de leitura quando não há voz (narração desligada ou sem áudio)."""
    return 1.6 + len(content) / 16


class StoryScene:
    def __init__(self, app, panels: list[dict], on_done, world: int = 1, card: str | None = None):
        self.app = app
        self.panels = [panel for panel in panels if panel.get("text")]
        self.on_done = on_done
        self.world = world
        self.card = card
        self.card_time = 2.1 if card else 0.0
        self.index = -1
        self.visible = 0.0
        self.lines: list[str] = []
        self.total = 0
        self.size = 30
        self.entered = 0.0
        self.portrait_age = 0.0
        self.box_age = 0.0
        self.finished = False
        first = self.panels[0]["image"] if self.panels else "keyart"
        self.backdrop = Backdrop(first, darken=0)

    def on_enter(self):
        self.app.audio.play_music("story")
        if not self.panels:
            self._finish()
            return
        if not self.card_time:
            self._show(0)

    # ----- painel
    def _panel(self) -> dict:
        return self.panels[self.index]

    def _who(self, index: int | None = None) -> str:
        index = self.index if index is None else index
        return self.panels[index].get("who", "narradora")

    def _text_left(self, who: str) -> int:
        # Mesma faixa de retrato do Léo; Papaletras só ganha um pouco mais pela arma.
        if who == "papaletras":
            return BOX.x + PORTRAIT_W + 36
        if who == "leo":
            return BOX.x + PORTRAIT_W + 24
        return BOX.x + 48

    def _show(self, index: int) -> None:
        previous = self._who() if self.index >= 0 else None
        self.index = index
        panel = self._panel()
        who = self._who()
        self.backdrop.set(panel.get("image") or self.backdrop.name)
        width = BOX.right - 48 - self._text_left(who)
        self.size = 30
        self.lines = self.app.fonts.wrap(panel["text"], 30, width)
        if len(self.lines) > 3:
            self.size = 26
            self.lines = self.app.fonts.wrap(panel["text"], 26, width)
        self.total = sum(len(line) for line in self.lines)
        self.visible = 0.0
        self.entered = 0.0
        if who != previous:
            self.portrait_age = 0.0
        if previous is None:
            self.box_age = 0.0
        self.app.speak(panel["text"], who)

    def _complete(self) -> bool:
        return self.visible >= self.total

    def _next(self) -> None:
        if self.index + 1 >= len(self.panels):
            self._finish()
        else:
            self._show(self.index + 1)

    def _finish(self) -> None:
        if self.finished:
            return
        self.finished = True
        self.app.audio.stop_voice()
        self.on_done()

    # ----- laço
    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        if self.finished:
            return
        if self.card_time > 0:
            self.card_time -= dt
            if self.card_time <= 0 or ((inp.confirm or inp.click) and self.card_time < 1.6):
                self.card_time = 0
                self._show(0)
            return
        if inp.back:
            self._finish()
            return
        self.entered += dt
        self.portrait_age += dt
        self.box_age += dt
        self.visible = min(self.total, self.visible + CHARS_PER_SECOND * dt)
        if inp.confirm or inp.click:
            if not self._complete():
                self.visible = self.total
            else:
                self._next()

    # ----- desenho
    def draw(self, surface):
        self.backdrop.draw(surface)
        surface.blit(_bottom_fade(), (0, HEIGHT - 300))
        if self.card_time > 0:
            _world_card(surface, self.app.fonts, self.card, 2.1 - self.card_time, self.world)
            return
        if self.index < 0 or self.finished:
            return
        who = self._who()
        color, label = SPEAKER_STYLE.get(who, SPEAKER_STYLE["narradora"])
        rise = int((1 - out_back(self.box_age / 0.4)) * 60)
        box = BOX.move(0, rise)
        pygame.draw.rect(surface, (8, 12, 24), box.move(0, 6), border_radius=26)
        pygame.draw.rect(surface, (15, 23, 42), box, border_radius=26)
        pygame.draw.rect(surface, color, box, BORDER, border_radius=26)
        if who in PORTRAIT:
            self._portrait(surface, box, who)
            # Só a borda de baixo volta por cima do corpo; a cabeça fica na frente.
            pygame.draw.line(surface, color, (box.x + 20, box.bottom - 2), (box.right - 20, box.bottom - 2), BORDER)
        left = self._text_left(who)
        label_width = self.app.fonts.get(22).size(label)[0]
        pill = pygame.Rect(left - 8, box.y - 22, max(150, label_width + 44), 44)
        pygame.draw.rect(surface, color, pill, border_radius=22)
        pygame.draw.rect(surface, WHITE, pill, 3, border_radius=22)
        text(surface, self.app.fonts, label, 22, (pill.x + 20, pill.centery), WHITE, None, "midleft")
        if self.app.audio.speaking:
            for bar in range(4):
                height = 8 + abs(math.sin(self.app.tick * 9 + bar * 1.3)) * 18
                pygame.draw.rect(surface, WHITE, (pill.right + 14 + bar * 10, pill.centery - height / 2, 6, height), border_radius=3)
        shown = int(self.visible)
        line_gap = self.size + 10
        y = box.y + 40 + max(0, (3 - len(self.lines)) * line_gap // 2) - 10
        for line in self.lines:
            if shown <= 0:
                break
            part = line[:shown]
            shown -= len(line)
            text(surface, self.app.fonts, part, self.size, (left, y), WHITE, None, "topleft")
            y += line_gap
        for index in range(len(self.panels)):
            dot = (WIDTH - 40 - (len(self.panels) - 1 - index) * 22, 34)
            pygame.draw.circle(surface, GOLD if index == self.index else (148, 163, 184), dot, 7 if index == self.index else 5)

    def _portrait(self, surface, box: pygame.Rect, who: str) -> None:
        """Personagem dentro da caixa: a cabeça passa à frente da borda de cima e o corpo some atrás da de baixo."""
        emerge = int((1 - out_back(min(1.0, self.portrait_age / 0.55))) * 90)
        float_y = math.sin(self.app.tick * 2.2) * 7
        # Clip só corta a base; o topo fica livre para a cabeça atravessar a borda.
        # Papaletras usa o mesmo centro do Léo (um pouco maior) — arma cabe à esquerda do clip.
        width = PORTRAIT_W + (40 if who == "papaletras" else 0)
        left = max(0, box.x - 50) if who == "papaletras" else box.x + BORDER
        clip = pygame.Rect(left, 0, width + (60 if who == "papaletras" else -BORDER), box.bottom - BORDER)
        previous = surface.get_clip()
        surface.set_clip(clip.clip(previous) if previous else clip)
        glow = pygame.Rect(0, 0, PORTRAIT_W - 40, 120)
        glow.midbottom = (box.x + PORTRAIT_W // 2, box.bottom - 8)
        pygame.draw.ellipse(surface, mix(SPEAKER_STYLE[who][0], (15, 23, 42), 0.5), glow)
        center_x = box.x + PORTRAIT_W // 2
        if who == "leo":
            # Léo é menor que o Papaletras (≈62% da altura dele, como no mapa), pés na mesma linha.
            scale = LEO_PORTRAIT_SCALE
            draw_hero(surface, center_x, box.bottom - 22 - 40 * scale + emerge * 0.55 + float_y, self.app.tick,
                      scale=scale, facing=1, moving=False, support=True, world=self.world, shadow=False)
        else:
            # +20% vs 200, 30px mais alto, centralizado na faixa do retrato.
            draw_papaletras(
                surface, center_x, box.bottom - 22 + emerge * 0.55 + float_y, 240, self.app.tick,
                fonts=self.app.fonts, shadow=False, walk=None, mood="idle",
            )
        surface.set_clip(previous)


_FADE = {}


def _bottom_fade() -> pygame.Surface:
    sheet = _FADE.get("bottom")
    if sheet is None:
        sheet = pygame.Surface((WIDTH, 300), pygame.SRCALPHA)
        for y in range(300):
            alpha = int(210 * (y / 299) ** 1.4)
            pygame.draw.line(sheet, (8, 12, 24, alpha), (0, y), (WIDTH, y))
        _FADE["bottom"] = sheet
    return sheet


def _world_card(surface, fonts, label, age, world):
    color = WORLDS.get(world, WORLDS[1])["color"]
    slide = out_cubic(age / 0.5)
    band = pygame.Rect(0, 280, WIDTH, 160)
    band.x = int(-WIDTH + slide * WIDTH)
    pygame.draw.rect(surface, mix(color, INK, 0.55), band)
    pygame.draw.rect(surface, color, band.inflate(0, -16), 0)
    pygame.draw.line(surface, WHITE, (band.x, band.y + 8), (band.right, band.y + 8), 3)
    pygame.draw.line(surface, WHITE, (band.x, band.bottom - 9), (band.right, band.bottom - 9), 3)
    if slide > 0.6:
        text(surface, fonts, label or "", 52, (WIDTH // 2, band.centery), WHITE, INK, "center")
