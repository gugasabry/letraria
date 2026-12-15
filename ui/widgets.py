"""Menus e cartões jogáveis por teclado, mouse ou controle."""

from __future__ import annotations

import math

import pygame

from graphics.kit import panel


MENU_ICONS = {
    "jogar": "play", "progresso": "chart", "ajustes": "gear", "sobre": "info", "sair": "power",
    "continuar": "play", "ouvir": "voice", "ajuda": "star", "menu": "home",
}


class Menu:
    def __init__(self, options: list[tuple[str, str]], icons: dict[str, str] | None = None,
                 row_height: int = 60):
        self.options = options
        self.icons = {**MENU_ICONS, **(icons or {})}
        self.row_height = row_height
        self.index = 0

    def handle(self, inp, bounds: pygame.Rect):
        count = len(self.options)
        if count == 0:
            return None
        if inp.up:
            self.index = (self.index - 1) % count
            return "__nav__"
        if inp.down:
            self.index = (self.index + 1) % count
            return "__nav__"
        if inp.click:
            for index, rect in enumerate(self.layout(bounds)):
                if rect.collidepoint(inp.mouse):
                    self.index = index
                    return self.options[index][0]
        if inp.confirm:
            return self.options[self.index][0]
        return None

    def layout(self, bounds: pygame.Rect) -> list[pygame.Rect]:
        rects = []
        count = max(1, len(self.options))
        gap = 10
        height = min(self.row_height, max(44, (bounds.h - gap * (count - 1)) // count))
        y = bounds.y
        for _ in self.options:
            rects.append(pygame.Rect(bounds.x, y, bounds.w, height))
            y += height + gap
        return rects

    def draw(self, surface, fonts, palette, bounds, tick=0.0):
        from ui.theme import menu_row

        rects = self.layout(bounds)
        for index, ((key, label), rect) in enumerate(zip(self.options, rects)):
            menu_row(surface, fonts, rect, label, index == self.index, self.icons.get(key), tick=tick)
        return rects


class CardPicker:
    def __init__(self):
        self.focus = 0
        self.rects: list[pygame.Rect] = []

    def set_count(self, count: int) -> None:
        self.focus = self.focus % max(1, count)

    def update(self, inp, count: int):
        if count <= 0:
            return None
        self.focus %= count
        moved = False
        if inp.left or inp.up:
            self.focus = (self.focus - 1) % count
            moved = True
        elif inp.right or inp.down:
            self.focus = (self.focus + 1) % count
            moved = True
        if inp.click:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(inp.mouse):
                    self.focus = index
                    return index
        if inp.confirm:
            return self.focus
        return "__nav__" if moved else None

    def draw_frame(self, surface, rects, palette, tick, hint_index=None, arrow=False):
        self.rects = rects
        for index, rect in enumerate(rects):
            selected = index == self.focus
            width = 6 if selected else 3
            pygame.draw.rect(surface, (255, 255, 255), rect, border_radius=22)
            pygame.draw.rect(surface, (37, 99, 235) if selected else (203, 213, 225), rect, width=width, border_radius=22)
            if hint_index == index:
                pulse = 3 + int((math.sin(tick * 6) + 1) * 2)
                pygame.draw.rect(surface, (250, 204, 21), rect.inflate(pulse * 2, pulse * 2), width=4, border_radius=24)
                if arrow:
                    from graphics.look import draw_golden_arrow

                    draw_golden_arrow(surface, rect.centerx, rect.y + 8, tick)
        return rects


def layout_cards(count: int, y: int, width=240, height=250, gap=24) -> list[pygame.Rect]:
    total = count * width + (count - 1) * gap
    x = (1280 - total) // 2
    return [pygame.Rect(x + index * (width + gap), y, width, height) for index in range(count)]


def draw_speech(surface, fonts, palette, text, rect):
    panel(surface, rect, palette["panel"], palette["gold"], 18, 3)
    lines = fonts.wrap(text, 28, rect.w - 28)
    y = rect.y + 14
    for line in lines[:3]:
        face = fonts.render(line, 28, palette["ink"])
        surface.blit(face, (rect.x + 16, y))
        y += 32
