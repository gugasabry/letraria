"""Primitivas de desenho, fontes, partículas e painéis reutilizáveis."""

from __future__ import annotations

import math
import random
from collections import OrderedDict

import pygame

_RNG = random.Random()

from config import HEIGHT, WIDTH


class FontBook:
    def __init__(self):
        if not pygame.font.get_init():
            pygame.font.init()
        self.path = None
        self._fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self._text: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    def get(self, size: int, bold: bool = True) -> pygame.font.Font:
        key = (size, bold)
        if key not in self._fonts:
            font = pygame.font.SysFont("dejavusans,arial,segoeui,verdana,sans-serif", size, bold=bold)
            if font is None:
                font = pygame.font.Font(None, size)
                font.set_bold(bold)
            self._fonts[key] = font
        return self._fonts[key]

    def render(self, text: str, size: int, color: tuple, bold_shadow: tuple | None = None,
               bold: bool = True) -> pygame.Surface:
        key = (text, size, color, bold_shadow, bold)
        cached = self._text.get(key)
        if cached is not None:
            self._text.move_to_end(key)
            return cached
        font = self.get(size, bold)
        face = font.render(text, True, color)
        if bold_shadow is None:
            self._store(key, face)
            return face
        shadow = font.render(text, True, bold_shadow)
        sheet = pygame.Surface((face.get_width() + 2, face.get_height() + 2), pygame.SRCALPHA)
        sheet.blit(shadow, (2, 2))
        sheet.blit(face, (0, 0))
        self._store(key, sheet)
        return sheet

    def _store(self, key, surface: pygame.Surface) -> None:
        try:
            surface = surface.convert_alpha()
        except pygame.error:
            pass
        while len(self._text) >= 180:
            self._text.popitem(last=False)
        self._text[key] = surface

    def wrap(self, text: str, size: int, width: int, bold: bool = True) -> list[str]:
        words = text.split()
        if not words:
            return [""]
        lines: list[str] = []
        current = words[0]
        font = self.get(size, bold)
        for word in words[1:]:
            trial = f"{current} {word}"
            if font.size(trial)[0] <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines


class Pen:
    """Desenha em coordenadas 0–100 dentro de um retângulo."""

    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.bounds = pygame.Rect(rect)

    def at(self, x: float, y: float) -> tuple[int, int]:
        return (
            int(self.bounds.x + x / 100 * self.bounds.w),
            int(self.bounds.y + y / 100 * self.bounds.h),
        )

    def _span(self, value: float, horizontal: bool) -> int:
        base = self.bounds.w if horizontal else self.bounds.h
        return max(1, int(value / 100 * base))

    def circle(self, x, y, radius, color, width=0):
        rad = max(1, int(radius / 100 * min(self.bounds.w, self.bounds.h)))
        pygame.draw.circle(self.surface, color, self.at(x, y), rad, width)

    def ellipse(self, x, y, w, h, color):
        box = pygame.Rect(self.at(x, y), (self._span(w, True), self._span(h, False)))
        pygame.draw.ellipse(self.surface, color, box)

    def polygon(self, points, color):
        if len(points) >= 3:
            pygame.draw.polygon(self.surface, color, [self.at(*point) for point in points])

    def line(self, a, b, color, width=3):
        pygame.draw.line(self.surface, color, self.at(*a), self.at(*b), max(1, width))

    def rect(self, x, y, w, h, color, radius=8):
        box = pygame.Rect(self.at(x, y), (self._span(w, True), self._span(h, False)))
        if box.w < 2 or box.h < 2:
            return
        radius = max(0, min(int(radius), box.w // 2, box.h // 2))
        pygame.draw.rect(self.surface, color, box, border_radius=radius)

    def arc(self, x, y, w, h, color, start, end, width=3):
        box = pygame.Rect(self.at(x, y), (self._span(w, True), self._span(h, False)))
        pygame.draw.arc(self.surface, color, box, start, end, width)


class Particles:
    def __init__(self, limit: int = 42):
        self.limit = limit
        self.items: list[dict] = []

    def clear(self) -> None:
        self.items.clear()

    def burst(self, x: float, y: float, color: tuple, count: int = 12, speed: float = 120):
        count = max(0, min(count, self.limit))
        while len(self.items) + count > self.limit and self.items:
            self.items.pop(0)
        for _ in range(count):
            angle = _RNG.random() * 6.28318
            vel = speed * (0.4 + _RNG.random())
            self.items.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * vel,
                "vy": math.sin(angle) * vel - 30,
                "life": 0.55 + _RNG.random() * 0.35,
                "age": 0.0,
                "color": color,
                "r": _RNG.randint(2, 5),
            })

    def update(self, dt: float) -> None:
        alive = []
        for item in self.items:
            item["age"] += dt
            if item["age"] >= item["life"]:
                continue
            item["x"] += item["vx"] * dt
            item["y"] += item["vy"] * dt
            item["vy"] += 90 * dt
            alive.append(item)
        self.items = alive

    def draw(self, surface: pygame.Surface) -> None:
        for item in self.items:
            fade = 1 - item["age"] / item["life"]
            color = tuple(min(255, int(channel * fade + 40 * fade)) for channel in item["color"])
            pygame.draw.circle(surface, color, (int(item["x"]), int(item["y"])), max(1, item["r"]))
            if fade > 0.4:
                pygame.draw.circle(surface, (255, 255, 255), (int(item["x"]), int(item["y"])), max(1, item["r"] // 2))


class Floaters:
    def __init__(self):
        self.items: list[dict] = []

    def add(self, text: str, x: float, y: float, color: tuple) -> None:
        self.items.append({"text": text, "x": x, "y": y, "color": color, "age": 0.0})

    def update(self, dt: float) -> None:
        for item in self.items:
            item["age"] += dt
            item["y"] -= 28 * dt
        self.items = [item for item in self.items if item["age"] < 1.1]

    def draw(self, surface: pygame.Surface, fonts: FontBook) -> None:
        for item in self.items:
            face = fonts.render(item["text"], 32, item["color"], (20, 24, 32))
            surface.blit(face, (int(item["x"] - face.get_width() / 2), int(item["y"])))


def panel(surface, rect, fill, border, radius=22, width=3):
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, border, rect, width=width, border_radius=radius)


def blit_center(surface, image, center):
    surface.blit(image, (int(center[0] - image.get_width() / 2), int(center[1] - image.get_height() / 2)))


def screen_rect():
    return pygame.Rect(0, 0, WIDTH, HEIGHT)
