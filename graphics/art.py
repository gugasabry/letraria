"""Artes pintadas do Letraria (fundos, mapas, história e o Doutor Papaletras).

As imagens ficam em assets/art. O cache guarda poucas superfícies (LRU),
porque a TV Box tem 1 GB de RAM. Sem a arte, cada cena desenha um degradê.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from pathlib import Path

import pygame

from config import HEIGHT, WIDTH, is_constrained

ROOT = Path(__file__).resolve().parents[1]
ART_DIR = ROOT / "assets" / "art"
CACHE_LIMIT = 7
PAN_SCALE = 1.06
_CACHE: OrderedDict[tuple, pygame.Surface] = OrderedDict()
_VEIL: dict[tuple, pygame.Surface] = {}


def _path(name: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = ART_DIR / f"{name}{ext}"
        if candidate.exists():
            return candidate
    return None


def available(name: str) -> bool:
    return _path(name) is not None


def load(name: str, size: tuple[int, int] | None = None) -> pygame.Surface | None:
    key = (name, size)
    cached = _CACHE.get(key)
    if cached is not None:
        _CACHE.move_to_end(key)
        return cached
    path = _path(name)
    if path is None:
        return None
    try:
        image = pygame.image.load(str(path))
    except pygame.error:
        return None
    if size and image.get_size() != size:
        # smoothscale em JPG grande trava a TV Box no quadro da troca de mundo.
        scaler = pygame.transform.scale if is_constrained() else pygame.transform.smoothscale
        image = scaler(image, size)
    try:
        image = image.convert_alpha() if path.suffix == ".png" else image.convert()
    except pygame.error:
        pass
    while len(_CACHE) >= CACHE_LIMIT:
        _CACHE.popitem(last=False)
    _CACHE[key] = image
    return image


def title_card() -> pygame.Surface | None:
    return load("keyart", (WIDTH, HEIGHT))


def vale_card() -> pygame.Surface | None:
    return load("map_1", (WIDTH, HEIGHT))


def veil(color: tuple) -> pygame.Surface:
    sheet = _VEIL.get(color)
    if sheet is None:
        sheet = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        sheet.fill(color)
        _VEIL[color] = sheet
    return sheet


def blit_card(surface: pygame.Surface, image: pygame.Surface | None, fade: int = 0) -> bool:
    if image is None:
        return False
    surface.blit(image, (0, 0))
    if fade:
        surface.blit(veil((18, 28, 42, fade)), (0, 0))
    return True


def fallback(surface: pygame.Surface, top=(20, 40, 80), bottom=(90, 60, 140)) -> None:
    key = ("gradient", top, bottom)
    sheet = _CACHE.get(key)
    if sheet is None:
        column = pygame.Surface((1, HEIGHT))
        for y in range(HEIGHT):
            t = y / (HEIGHT - 1)
            column.set_at((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
        sheet = pygame.transform.scale(column, (WIDTH, HEIGHT)).convert()
        _CACHE[key] = sheet
    surface.blit(sheet, (0, 0))


def draw_papaletras(surface: pygame.Surface, center_x: float, bottom: float, height: int, tick: float,
                    flip: bool = False, walk: float | None = None, shadow: bool = False,
                    sparks: bool = True, fonts=None, **kwargs) -> pygame.Rect | None:
    """Encaminha para a marionete animada em graphics.papaletras."""
    from graphics.papaletras import draw_papaletras as _draw

    return _draw(surface, center_x, bottom, height, tick, flip=flip, walk=walk, shadow=shadow,
                 sparks=sparks, fonts=fonts, **kwargs)


class Backdrop:
    """Fundo pintado com panorâmica lenta e troca suave entre imagens."""

    def __init__(self, name: str | None = None, darken: int = 0, pan: bool = True):
        self.darken = darken
        self.pan = pan and not is_constrained()
        self.name = None
        self.previous = None
        self.blend = 1.0
        self.time = 0.0
        if name:
            self.set(name, instant=True)

    def _image(self, name: str | None) -> pygame.Surface | None:
        if not name:
            return None
        if self.pan:
            return load(name, (int(WIDTH * PAN_SCALE), int(HEIGHT * PAN_SCALE)))
        return load(name, (WIDTH, HEIGHT))

    def set(self, name: str, instant: bool = False) -> None:
        if name == self.name:
            return
        self.previous = None if instant or is_constrained() else self.name
        self.name = name
        self.blend = 1.0 if self.previous is None else 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        if self.blend < 1.0:
            self.blend = min(1.0, self.blend + dt / 0.7)
            if self.blend >= 1.0:
                self.previous = None

    def _offset(self, image: pygame.Surface) -> tuple[int, int]:
        spare_x = image.get_width() - WIDTH
        spare_y = image.get_height() - HEIGHT
        if spare_x <= 0 and spare_y <= 0:
            return 0, 0
        x = (math.sin(self.time * 0.07) * 0.5 + 0.5) * spare_x
        y = (math.sin(self.time * 0.05 + 1.3) * 0.5 + 0.5) * spare_y
        return -int(x), -int(y)

    def draw(self, surface: pygame.Surface) -> None:
        current = self._image(self.name)
        if current is None:
            fallback(surface)
        elif self.previous and self.blend < 1.0:
            older = self._image(self.previous)
            if older is not None:
                surface.blit(older, self._offset(older))
            current.set_alpha(int(255 * self.blend))
            surface.blit(current, self._offset(current))
            current.set_alpha(None)
        else:
            surface.blit(current, self._offset(current))
        if self.darken:
            surface.blit(veil((8, 12, 24, self.darken)), (0, 0))
