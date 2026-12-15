"""Cenários em camadas, desenhados uma vez e reaproveitados no loop."""

from __future__ import annotations

import random

import pygame

from config import HEIGHT, WIDTH, active_palette


class Scenery:
    def __init__(self):
        self.cache: dict[tuple, dict] = {}

    def get(self, biome: str, theme: str, seed: int, comfort: bool) -> dict:
        key = (biome, theme, seed, comfort)
        if key not in self.cache:
            if len(self.cache) > 6:
                self.cache.clear()
            self.cache[key] = build_scene(biome, theme, seed, comfort)
        return self.cache[key]

    def clear(self) -> None:
        self.cache.clear()


def build_scene(biome: str, theme: str, seed: int, comfort: bool) -> dict:
    palette = active_palette(theme, comfort)
    rng = random.Random(seed + _biome_salt(biome))
    sky = _gradient(palette["sky_top"], palette["sky_bottom"])
    _paint_sky_details(sky, palette, rng, biome, comfort)
    far = _layer()
    _paint_far(far, palette, rng, biome)
    mid = _layer()
    _paint_mid(mid, palette, rng, biome)
    near = _layer()
    _paint_near(near, palette, rng, biome, comfort)
    cloud = _cloud_sprite(palette)

    def _ready(sheet: pygame.Surface) -> pygame.Surface:
        try:
            if sheet.get_flags() & pygame.SRCALPHA:
                return sheet.convert_alpha()
            return sheet.convert()
        except pygame.error:
            return sheet

    return {
        "sky": _ready(sky),
        "far": _ready(far),
        "mid": _ready(mid),
        "near": _ready(near),
        "cloud": _ready(cloud),
        "palette": palette,
        "biome": biome,
    }


def blit_scene(surface: pygame.Surface, scene: dict, camera: float, tick: float, comfort: bool) -> None:
    surface.blit(scene["sky"], (0, 0))
    drift = 0 if comfort else tick * 12
    _blit_wrap(surface, scene["far"], camera * 0.15 + drift * 0.15)
    _blit_wrap(surface, scene["mid"], camera * 0.35 + drift * 0.25)
    _blit_wrap(surface, scene["near"], camera * 0.7 + drift * 0.05)
    if not comfort:
        cloud = scene["cloud"]
        for index, factor in enumerate((0.2, 0.45, 0.7)):
            x = int((index * 420 - tick * (8 + index * 4) - camera * factor) % (WIDTH + 200) - 80)
            y = 70 + index * 36
            surface.blit(cloud, (x, y))


def _layer() -> pygame.Surface:
    return pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)


def _gradient(top, bottom) -> pygame.Surface:
    surface = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        blend = y / HEIGHT
        color = tuple(int(top[i] + (bottom[i] - top[i]) * blend) for i in range(3))
        pygame.draw.line(surface, color, (0, y), (WIDTH, y))
    return surface


def _blit_wrap(surface, layer, offset) -> None:
    width = layer.get_width()
    x = int(-offset) % width
    surface.blit(layer, (x - width, 0))
    surface.blit(layer, (x, 0))


def _cloud_sprite(palette) -> pygame.Surface:
    sprite = pygame.Surface((150, 54), pygame.SRCALPHA)
    color = (*palette["cloud"], 180)
    pygame.draw.ellipse(sprite, color, pygame.Rect(10, 18, 70, 28))
    pygame.draw.ellipse(sprite, color, pygame.Rect(40, 8, 78, 36))
    pygame.draw.ellipse(sprite, color, pygame.Rect(78, 20, 60, 24))
    return sprite


def _paint_sky_details(surface, palette, rng, biome, comfort) -> None:
    if biome == "cave":
        surface.fill((28, 36, 58))
        for _ in range(28):
            pygame.draw.circle(surface, (230, 230, 180), (rng.randint(0, WIDTH), rng.randint(0, 280)), rng.randint(1, 2))
        return
    if biome == "castle":
        return
    count = 6 if comfort else 14
    for _ in range(count):
        x = rng.randint(0, WIDTH)
        y = rng.randint(40, 220)
        pygame.draw.circle(surface, (255, 255, 255), (x, y), rng.randint(1, 2))


def _paint_far(surface, palette, rng, biome) -> None:
    if biome == "cave":
        for index in range(6):
            points = [(0, HEIGHT), (0, 260)]
            x = 0
            while x <= WIDTH:
                points.append((x, 180 + int(math_sin(x * 0.01 + index) * 40) + index * 18))
                x += 40
            points.extend([(WIDTH, 260), (WIDTH, HEIGHT)])
            shade = _shift(palette["mountain"], -index * 8)
            pygame.draw.polygon(surface, shade, points)
        return
    for index in range(5):
        peaks = [(0, HEIGHT)]
        x = 0
        height = 250 + index * 28
        while x <= WIDTH + 40:
            peaks.append((x, height + rng.randint(-30, 24)))
            x += rng.randint(90, 160)
            peaks.append((x, height - rng.randint(40, 110)))
            x += rng.randint(70, 130)
        peaks.extend([(WIDTH, HEIGHT)])
        color = palette["mountain_light"] if index % 2 == 0 else palette["mountain"]
        pygame.draw.polygon(surface, color, peaks)
    if biome == "castle":
        _castle(surface, 860, 250, palette)


def _paint_mid(surface, palette, rng, biome) -> None:
    if biome == "letras":
        pygame.draw.rect(surface, palette["cream"], pygame.Rect(0, 300, WIDTH, 420))
        pygame.draw.rect(surface, palette["earth"], pygame.Rect(80, 360, WIDTH - 160, 280), border_radius=28)
        return
    pygame.draw.ellipse(surface, palette["hill"], pygame.Rect(-80, 360, 700, 280))
    pygame.draw.ellipse(surface, palette["hill_dark"], pygame.Rect(420, 390, 980, 300))
    if biome in {"river", "bridge", "station"}:
        pygame.draw.ellipse(surface, palette["water"], pygame.Rect(-40, 500, WIDTH + 80, 180))
        pygame.draw.ellipse(surface, palette["water_deep"], pygame.Rect(-40, 560, WIDTH + 80, 140))
    if biome == "forge":
        pygame.draw.rect(surface, palette["wood_dark"], pygame.Rect(180, 300, 220, 160), border_radius=12)
        pygame.draw.polygon(surface, palette["berry"], [(170, 310), (290, 230), (410, 310)])
        pygame.draw.circle(surface, palette["gold"], (300, 390), 26)
    if biome == "market":
        for x, color in ((180, palette["berry"]), (420, palette["gold"]), (700, palette["leaf"]), (960, palette["leo"])):
            pygame.draw.rect(surface, palette["wood"], pygame.Rect(x, 360, 150, 120), border_radius=8)
            pygame.draw.polygon(surface, color, [(x - 16, 370), (x + 75, 300), (x + 166, 370)])
    if biome == "atelier":
        pygame.draw.rect(surface, palette["cream"], pygame.Rect(760, 300, 280, 180), border_radius=16)
        pygame.draw.rect(surface, palette["gold"], pygame.Rect(760, 300, 280, 180), width=6, border_radius=16)
    count = 5 if biome == "cave" else 8
    for _ in range(count):
        _tree(surface, rng.randint(20, WIDTH - 20), rng.randint(430, 520), palette, rng.randint(0, 3), small=True)


def _paint_near(surface, palette, rng, biome, comfort) -> None:
    ground = pygame.Rect(0, 560, WIDTH, 160)
    pygame.draw.rect(surface, palette["grass"], ground)
    pygame.draw.rect(surface, palette["earth"], pygame.Rect(0, 640, WIDTH, 80))
    flowers = 4 if comfort else 12
    for _ in range(flowers):
        x = rng.randint(10, WIDTH - 10)
        color = rng.choice((palette["berry"], palette["gold"], palette["cloud"], palette["leo"]))
        pygame.draw.circle(surface, color, (x, rng.randint(575, 625)), 4)
        pygame.draw.line(surface, palette["leaf"], (x, 628), (x, 610), 2)
    if biome == "portal":
        pygame.draw.ellipse(surface, palette["gold"], pygame.Rect(80, 430, 120, 170), 6)
        pygame.draw.ellipse(surface, (*palette["gold"],), pygame.Rect(96, 450, 88, 140))
    if biome == "letras":
        pygame.draw.rect(surface, palette["earth"], pygame.Rect(0, 520, WIDTH, 200))
        pygame.draw.rect(surface, palette["cream"], pygame.Rect(48, 548, WIDTH - 96, 140), border_radius=24)
    if biome == "cave":
        for x in (160, 420, 760, 1040):
            pygame.draw.polygon(surface, palette["crystal"], [(x, 520), (x + 18, 430), (x + 36, 520)])
            pygame.draw.polygon(surface, palette["cloud"], [(x + 8, 500), (x + 18, 450), (x + 28, 500)])


def _tree(surface, x, y, palette, kind, small=False) -> None:
    scale = 0.7 if small else 1
    trunk_h = int(50 * scale)
    pygame.draw.rect(surface, palette["wood_dark"], pygame.Rect(x - 6, y - trunk_h, 12, trunk_h), border_radius=3)
    if kind == 0:
        pygame.draw.circle(surface, palette["leaf"], (x, y - trunk_h - 10), int(28 * scale))
        pygame.draw.circle(surface, palette["hill"], (x - 16, y - trunk_h), int(18 * scale))
    elif kind == 1:
        pygame.draw.polygon(surface, palette["hill_dark"], [(x, y - trunk_h - 70), (x + 28, y - trunk_h + 6), (x - 28, y - trunk_h + 6)])
    else:
        pygame.draw.circle(surface, palette["leaf"], (x, y - trunk_h - 16), int(22 * scale))
        pygame.draw.circle(surface, palette["gold"], (x + 8, y - trunk_h - 8), 4)


def _castle(surface, x, y, palette) -> None:
    pygame.draw.rect(surface, palette["cream"], pygame.Rect(x, y, 220, 180))
    for tower in (x - 20, x + 70, x + 170):
        pygame.draw.rect(surface, palette["mountain_light"], pygame.Rect(tower, y - 70, 54, 120))
        pygame.draw.polygon(surface, palette["berry"], [(tower - 6, y - 70), (tower + 27, y - 110), (tower + 60, y - 70)])
    pygame.draw.rect(surface, palette["wood_dark"], pygame.Rect(x + 86, y + 90, 48, 90))


def _shift(color, amount):
    return tuple(max(0, min(255, channel + amount)) for channel in color)


def _biome_salt(biome: str) -> int:
    return sum(ord(char) for char in biome) * 13


def math_sin(value: float) -> float:
    import math
    return math.sin(value)
