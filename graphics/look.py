"""Mundo vivo do Letraria: céu, vale, herói e HUD com profundidade.

O cenário é cacheado. Pássaros, flores e o brilho do Léo mudam a cada quadro
sem redesenhar o degradê. Sem imagens externas.
"""

from __future__ import annotations

import math
import random

import pygame

from config import HEIGHT, WIDTH, is_constrained

INK = (15, 23, 42)
WHITE = (255, 255, 255)
GOLD = (250, 204, 21)
GOLD_DEEP = (180, 83, 9)
BLUE = (37, 99, 235)
CREAM = (254, 243, 199)
BEIGE = (242, 223, 186)
AMBER = (245, 158, 11)

MAP_BUTTON = pygame.Rect(20, 16, 148, 50)
LISTEN_BUTTON = pygame.Rect(180, 21, 46, 46)

VIBRANT = {
    "sky_top": (8, 90, 168),
    "sky_mid": (56, 189, 248),
    "sky_bot": (224, 242, 254),
    "hill_far": (125, 211, 252),
    "hill_mid": (74, 222, 128),
    "hill_near": (34, 197, 94),
    "ground": (22, 163, 74),
    "ground_dark": (21, 128, 61),
    "gold": (250, 204, 21),
    "sun": (253, 224, 71),
    "sun_in": (254, 249, 195),
}

SENSORY = {
    "sky_top": (71, 85, 105),
    "sky_mid": (148, 163, 184),
    "sky_bot": (226, 232, 240),
    "hill_far": (148, 163, 184),
    "hill_mid": (100, 116, 139),
    "hill_near": (71, 85, 105),
    "ground": (51, 65, 85),
    "ground_dark": (30, 41, 59),
    "gold": (217, 119, 6),
    "sun": (253, 230, 138),
    "sun_in": (254, 243, 199),
}

_CACHE: dict = {}
_VEIL: dict = {}
_PATH: dict = {}
_CLOUDS = [
    {"x": 80.0, "y": 78.0, "s": 1.05, "v": 16.0},
    {"x": 420.0, "y": 118.0, "s": 0.72, "v": 11.0},
    {"x": 760.0, "y": 64.0, "s": 1.2, "v": 19.0},
    {"x": 1080.0, "y": 132.0, "s": 0.8, "v": 13.0},
]
_BIRDS = [
    {"x": 200.0, "y": 160.0, "v": 38.0, "amp": 10.0},
    {"x": 700.0, "y": 110.0, "v": 28.0, "amp": 14.0},
    {"x": 1100.0, "y": 190.0, "v": 32.0, "amp": 8.0},
]
_LAST_TICK = 0.0
_TEXT: dict = {}


def _frames(tick: float) -> float:
    return tick * 60.0


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def palette(comfort: bool) -> dict:
    return SENSORY if comfort else VIBRANT


def overlay(size, color) -> pygame.Surface:
    key = (size, color)
    sheet = _VEIL.get(key)
    if sheet is None:
        sheet = pygame.Surface(size, pygame.SRCALPHA)
        sheet.fill(color)
        _VEIL[key] = sheet
    return sheet


def glass(surface, rect, fill, border=None, radius=22, width=3):
    if is_constrained() or len(fill) < 4:
        round_box(surface, rect, fill[:3], border, radius, width)
        return
    key = (rect.w, rect.h, fill, border, radius, width)
    plate = _CACHE.get(("glass", key))
    if plate is None:
        plate = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(plate, fill, plate.get_rect(), border_radius=radius)
        if border and width:
            pygame.draw.rect(plate, border, plate.get_rect(), width=width, border_radius=radius)
        _CACHE[("glass", key)] = plate
    surface.blit(plate, rect.topleft)


def round_box(surface, rect, fill, border=None, radius=20, width=3):
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    if border and width:
        pygame.draw.rect(surface, border, rect, width=width, border_radius=radius)


def text(surface, fonts, content, size, pos, color, outline=None, align="topleft"):
    key = (content, size, color, outline)
    sheet = _TEXT.get(key)
    if sheet is None:
        face = fonts.render(content, size, color)
        if outline is None:
            sheet = face
        else:
            edge = fonts.render(content, size, outline)
            sheet = pygame.Surface((face.get_width() + 4, face.get_height() + 4), pygame.SRCALPHA)
            for dx, dy in ((0, 0), (2, 0), (4, 0), (0, 2), (4, 2), (0, 4), (2, 4), (4, 4)):
                sheet.blit(edge, (dx, dy))
            sheet.blit(face, (2, 2))
        if len(_TEXT) > 320:
            _TEXT.pop(next(iter(_TEXT)))
        _TEXT[key] = sheet
    x, y = pos
    if align == "center":
        x -= sheet.get_width() / 2
        y -= sheet.get_height() / 2
    elif align == "midtop":
        x -= sheet.get_width() / 2
    elif align == "midleft":
        y -= sheet.get_height() / 2
    surface.blit(sheet, (x, y))
    return sheet


def draw_button(surface, fonts, rect, label, fill, border, focused=False):
    lift = -5 if focused else 0
    pygame.draw.rect(surface, (8, 18, 28), rect.move(0, 8), border_radius=22)
    body = rect.move(0, lift)
    deep = mix(fill, INK, 0.28)
    pygame.draw.rect(surface, deep, body.move(0, 4), border_radius=22)
    pygame.draw.rect(surface, fill, body, border_radius=22)
    if not is_constrained():
        shine = pygame.Surface((body.w, max(12, body.h // 2)), pygame.SRCALPHA)
        pygame.draw.rect(shine, (255, 255, 255, 70 if focused else 38), shine.get_rect(), border_radius=20)
        surface.blit(shine, body.topleft)
    edge = GOLD if focused else mix(fill, WHITE, 0.45)
    pygame.draw.rect(surface, edge, body, width=4 if focused else 2, border_radius=22)
    if focused:
        pygame.draw.rect(surface, (254, 249, 195), body.inflate(-8, -8), width=2, border_radius=18)
    text(surface, fonts, label, 24, (body.centerx, body.centery + 1), INK, None, "center")
    text(surface, fonts, label, 24, body.center, WHITE, None, "center")


def _sky_sheet(pal):
    key = ("sky", pal["sky_top"], pal["sky_mid"], pal["sky_bot"])
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    column = pygame.Surface((1, HEIGHT))
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        if t < 0.45:
            color = mix(pal["sky_top"], pal["sky_mid"], t / 0.45)
        else:
            color = mix(pal["sky_mid"], pal["sky_bot"], (t - 0.45) / 0.55)
        column.set_at((0, y), color)
    sheet = pygame.transform.scale(column, (WIDTH, HEIGHT))
    try:
        sheet = sheet.convert()
    except pygame.error:
        pass
    _CACHE[key] = sheet
    return sheet


def _tree(sheet, x, y, scale, rng):
    trunk = pygame.Rect(int(x - 8 * scale), int(y - 18 * scale), int(16 * scale), int(46 * scale))
    pygame.draw.rect(sheet, (120, 63, 28), trunk, border_radius=6)
    pygame.draw.rect(sheet, (88, 42, 18), trunk.move(6, 0).inflate(-8, -8), border_radius=4)
    crowns = (
        (0, -52, 36, (21, 128, 61)),
        (-22, -30, 24, (22, 163, 74)),
        (22, -28, 22, (74, 222, 128)),
        (4, -38, 18, (34, 197, 94)),
        (-8, -22, 12, (190, 242, 160)),
    )
    for dx, dy, rad, color in crowns:
        pygame.draw.circle(sheet, mix(color, (15, 40, 20), 0.18), (int(x + dx * scale + 3), int(y + dy * scale + 4)), int(rad * scale))
        pygame.draw.circle(sheet, color, (int(x + dx * scale), int(y + dy * scale)), int(rad * scale))
    if rng.random() > 0.4:
        pygame.draw.circle(sheet, (251, 146, 160), (int(x + 10 * scale), int(y - 36 * scale)), max(2, int(4 * scale)))


def _flower(sheet, x, y, color, rng):
    pygame.draw.line(sheet, (21, 128, 61), (x, y + 8), (x, y + 16), 2)
    for angle in range(0, 360, 60):
        rad = math.radians(angle + rng.randint(-8, 8))
        pygame.draw.circle(sheet, color, (int(x + math.cos(rad) * 5), int(y + math.sin(rad) * 4)), 4)
    pygame.draw.circle(sheet, GOLD, (x, y), 3)
    pygame.draw.circle(sheet, WHITE, (x - 1, y - 1), 1)


def _garden_sheet(pal, ground_y):
    key = ("garden3", pal["ground"], pal["hill_near"], ground_y)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    sheet = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    rng = random.Random(21)
    far = mix(pal["hill_far"], (186, 230, 253), 0.25)
    pygame.draw.ellipse(sheet, far, pygame.Rect(-80, ground_y - 210, 520, 360))
    pygame.draw.ellipse(sheet, mix(far, WHITE, 0.12), pygame.Rect(760, ground_y - 230, 640, 380))
    pygame.draw.ellipse(sheet, pal["hill_mid"], pygame.Rect(220, ground_y - 140, 760, 320))
    pygame.draw.ellipse(sheet, mix(pal["hill_mid"], WHITE, 0.16), pygame.Rect(280, ground_y - 150, 280, 90))
    pygame.draw.ellipse(sheet, pal["hill_near"], pygame.Rect(-140, ground_y - 70, 520, 280))
    pygame.draw.ellipse(sheet, pal["hill_near"], pygame.Rect(900, ground_y - 80, 540, 300))
    pygame.draw.rect(sheet, pal["ground"], (0, ground_y, WIDTH, HEIGHT - ground_y))
    haze = pygame.Surface((WIDTH, 36), pygame.SRCALPHA)
    haze.fill((*pal["hill_mid"], 70))
    sheet.blit(haze, (0, ground_y - 18))
    pygame.draw.rect(sheet, mix(pal["ground"], GOLD, 0.18), (0, ground_y, WIDTH, 8))
    for _ in range(70):
        x = rng.randint(8, WIDTH - 8)
        h = rng.randint(8, 26)
        shade = mix(pal["ground_dark"], pal["hill_mid"], rng.random() * 0.6)
        pygame.draw.line(sheet, shade, (x, ground_y + 10), (x + rng.randint(-5, 5), ground_y + 10 - h), 2)
    flowers = ((250, 204, 21), (251, 113, 133), (248, 113, 113), (196, 181, 253), (255, 255, 255), (253, 186, 116))
    for _ in range(42):
        _flower(sheet, rng.randint(18, WIDTH - 18), rng.randint(ground_y + 16, HEIGHT - 14), flowers[rng.randint(0, len(flowers) - 1)], rng)
    for tx, ty, s in ((88, ground_y - 6, 1.15), (240, ground_y + 8, 0.72), (1040, ground_y - 2, 0.9), (1208, ground_y + 6, 1.05)):
        _tree(sheet, tx, ty, s, rng)
    _CACHE[key] = sheet
    return sheet


def _advance(tick):
    global _LAST_TICK
    dt = tick - _LAST_TICK
    if dt < 0 or dt > 0.12:
        dt = 0.016
    _LAST_TICK = tick
    return dt


def _paint_cloud(surface, x, y, scale):
    shade = (214, 224, 236)
    pygame.draw.circle(surface, shade, (int(x + 10), int(y + 10)), int(36 * scale))
    pygame.draw.circle(surface, WHITE, (int(x), int(y)), int(32 * scale))
    pygame.draw.circle(surface, WHITE, (int(x + 30 * scale), int(y - 12 * scale)), int(40 * scale))
    pygame.draw.circle(surface, WHITE, (int(x + 62 * scale), int(y + 2 * scale)), int(30 * scale))
    pygame.draw.circle(surface, (254, 249, 240), (int(x + 18 * scale), int(y - 8 * scale)), int(14 * scale))


def _paint_bird(surface, x, y, flap):
    wing = 10 + flap
    pygame.draw.arc(surface, INK, pygame.Rect(int(x - 14), int(y - 6), 16, 12), 0.1, 3.0, 2)
    pygame.draw.arc(surface, INK, pygame.Rect(int(x - 2), int(y - 6), 16, 12 + wing * 0.15), 0.2, 3.1, 2)


def draw_sky(surface, tick, biome="trail", comfort=False, ground_y=625, cave=False):
    pal = palette(comfort)
    if cave:
        surface.fill((22, 28, 45))
        for index in range(6):
            px = 120 + index * 210
            pygame.draw.polygon(surface, (38, 48, 72), [(px - 70, 80), (px + 70, 80), (px, 210)])
        pygame.draw.rect(surface, (30, 41, 59), (0, ground_y, WIDTH, HEIGHT - ground_y))
        return
    from graphics.art import vale_card

    painted = vale_card()
    if painted is not None:
        surface.blit(painted, (0, 0))
        if comfort:
            surface.blit(overlay((WIDTH, HEIGHT), (71, 85, 105, 70)), (0, 0))
        if is_constrained():
            return
        dt = _advance(tick)
        frames = _frames(tick)
        speed = 0.22 if comfort else 0.7
        for cloud in _CLOUDS:
            cloud["x"] += cloud["v"] * dt * speed
            if cloud["x"] > WIDTH + 130:
                cloud["x"] = -130
            _paint_cloud(surface, cloud["x"], cloud["y"], cloud["s"] * 0.85)
        if not comfort:
            flap = abs(math.sin(frames * 0.2)) * 6
            for bird in _BIRDS:
                bird["x"] += bird["v"] * dt
                if bird["x"] > WIDTH + 40:
                    bird["x"] = -40
                by = bird["y"] + math.sin(frames * 0.04 + bird["x"] * 0.01) * bird["amp"]
                _paint_bird(surface, bird["x"], by, flap)
        return
    surface.blit(_sky_sheet(pal), (0, 0))
    dt = _advance(tick)
    frames = _frames(tick)
    sun = (1148, 96)
    light = is_constrained()
    if not comfort and not light:
        for step in range(8):
            ang = frames * 0.01 + step * math.pi / 4
            pygame.draw.line(
                surface,
                pal["sun_in"],
                (sun[0] + math.cos(ang) * 40, sun[1] + math.sin(ang) * 40),
                (sun[0] + math.cos(ang) * 68, sun[1] + math.sin(ang) * 68),
                3,
            )
    pulse = 0 if comfort else int(math.sin(frames * 0.04) * 3)
    pygame.draw.circle(surface, pal["sun"], sun, 46 + pulse)
    pygame.draw.circle(surface, pal["sun_in"], sun, 34)
    pygame.draw.circle(surface, INK, (sun[0] - 10, sun[1] - 4), 3)
    pygame.draw.circle(surface, INK, (sun[0] + 10, sun[1] - 4), 3)
    pygame.draw.arc(surface, GOLD_DEEP, pygame.Rect(sun[0] - 12, sun[1] - 2, 24, 16), math.pi * 1.15, math.pi * 1.85, 2)
    speed = 0.28 if comfort else 1.0
    for cloud in _CLOUDS:
        cloud["x"] += cloud["v"] * dt * speed
        if cloud["x"] > WIDTH + 130:
            cloud["x"] = -130
        if not light:
            _paint_cloud(surface, cloud["x"], cloud["y"], cloud["s"])
    if not comfort and not light:
        flap = abs(math.sin(frames * 0.2)) * 6
        for bird in _BIRDS:
            bird["x"] += bird["v"] * dt
            if bird["x"] > WIDTH + 40:
                bird["x"] = -40
            by = bird["y"] + math.sin(frames * 0.04 + bird["x"] * 0.01) * bird["amp"]
            _paint_bird(surface, bird["x"], by, flap)
    surface.blit(_garden_sheet(pal, ground_y), (0, 0))


def draw_ocean(surface, tick, comfort=False):
    draw_sky(surface, tick, "trail", comfort, ground_y=625)


def draw_leo_plain(surface, x, feet, height, angle=0.0, shadow=True) -> None:
    """Léo sem roupa de mundo (só o lenço), como na arte da capa. Gira em torno dos pés."""
    from graphics.art import load

    height = max(8, int(height))
    step = 2 if is_constrained() else 1
    angle = round(angle / step) * step
    key = ("leo_plain", height, angle)
    sprite = _CACHE.get(key)
    if sprite is None:
        base = _CACHE.get(("leo_plain", height, None))
        if base is None:
            source = load("leo_normal")
            if source is None:
                draw_hero(surface, x, feet - 40 * height / 118, 0.0, scale=height / 118, world=1, shadow=shadow)
                return
            base = pygame.transform.smoothscale(source, (round(source.get_width() * height / source.get_height()), height))
            _CACHE[("leo_plain", height, None)] = base
        sprite = pygame.transform.rotozoom(base, angle, 1.0) if angle else base
        _CACHE[key] = sprite
    if shadow:
        width = int(height * 0.62)
        plate = _CACHE.get(("leo_plain_shadow", width))
        if plate is None:
            plate = pygame.Surface((width, max(6, width // 5)), pygame.SRCALPHA)
            pygame.draw.ellipse(plate, (0, 0, 0, 70), plate.get_rect())
            _CACHE[("leo_plain_shadow", width)] = plate
        surface.blit(plate, plate.get_rect(center=(int(x), int(feet))))
    # pivô nos pés: depois de girar, o centro anda junto com o ângulo
    lift = height / 2
    rad = math.radians(angle)
    cx, cy = x - math.sin(rad) * lift, feet - math.cos(rad) * lift
    surface.blit(sprite, sprite.get_rect(center=(int(cx), int(cy))))


def draw_hero(surface, x, y, tick, scale=1.0, facing=1, moving=False, support=False, world=1, shadow=True,
              pose=None, rig=None, running=False):
    """Léo pintado (graphics/leo_rig.py). Com `rig`, a animação segue o movimento real;
    sem ele, o passo vem do relógio. Sem os PNG, cai no desenho vetorial."""
    from graphics import leo_rig

    s = max(0.45, scale)
    world = world if world in (1, 2, 3, 4, 5) else 1
    if leo_rig.has_sprites(world):
        if rig is not None:
            rig.draw(surface, x, y, tick, s, facing=facing, running=running, support=support, shadow=shadow,
                     world=world)
            return
        frame, lift, sx, sy, legs = leo_rig.static_frame(tick, moving, world, pose)
        if leo_rig.render(surface, world, frame, x, y, s, facing >= 0, sx, sy, 0.0, lift, 0.0, 0.0,
                          shadow, support, tick, legs):
            return
    _draw_hero_vector(surface, x, y, tick, s, facing, moving, support, world, shadow)


def _draw_hero_vector(surface, x, y, tick, s, facing, moving, support, world, shadow):
    frames = _frames(tick)
    bounce = math.sin(frames * 0.14) * 3 * s
    if moving and world not in (2, 5):
        bounce = -abs(math.sin(frames * 0.34)) * 8 * s
    if world == 5:
        bounce = math.sin(frames * 0.05) * 7 * s
    elif world == 2:
        bounce = math.sin(frames * 0.07) * 5 * s
    hx = int(x)
    hy = int(y + bounce)
    r = int(32 * s)
    look = int(4 * s) * (1 if facing >= 0 else -1)
    if shadow and world != 5:
        pygame.draw.ellipse(surface, (15, 23, 42), (hx - int(r * 0.9), int(y + 28 * s), int(r * 1.8), max(8, int(14 * s))))
    swing = int(math.sin(frames * 0.36) * 8 * s) if moving and world not in (3, 5) else 0
    if world == 5:
        swing = int(math.sin(frames * 0.06) * 5 * s)
    elif world == 2:
        swing = int(math.sin(frames * 0.16) * 6 * s)
    navy = (30, 64, 175)
    thick = max(5, int(7 * s))
    feet = ((hx - int(11 * s) + swing, hy + int(36 * s)), (hx + int(11 * s) - swing, hy + int(36 * s)))
    if world == 1:
        _backpack(surface, hx, hy, r, s, facing)
    pygame.draw.line(surface, navy, (hx - int(11 * s), hy + int(18 * s)), (feet[0][0], hy + int(34 * s)), thick)
    pygame.draw.line(surface, navy, (hx + int(11 * s), hy + int(18 * s)), (feet[1][0], hy + int(34 * s)), thick)
    pygame.draw.circle(surface, (30, 41, 59), feet[0], max(3, int(4 * s)))
    pygame.draw.circle(surface, (30, 41, 59), feet[1], max(3, int(4 * s)))
    if world == 2:
        for side, foot in enumerate(feet):
            _flipper(surface, foot, s, -1 if side == 0 else 1, frames + side * 9)
    hands = ((hx - int(34 * s), hy + int(14 * s) - swing * 0.4), (hx + int(34 * s), hy + int(14 * s) + swing * 0.4))
    pygame.draw.line(surface, navy, (hx - int(24 * s), hy + int(4 * s)), hands[0], max(4, int(6 * s)))
    pygame.draw.line(surface, navy, (hx + int(24 * s), hy + int(4 * s)), hands[1], max(4, int(6 * s)))
    if world == 2:
        _life_ring(surface, hx, hy, r, s, back=True)
    body = pygame.Rect(hx - r, hy - r, r * 2, int(r * 1.82))
    radius = max(14, int(22 * s))
    pygame.draw.rect(surface, (29, 78, 216), body.move(0, 4), border_radius=radius)
    pygame.draw.rect(surface, (37, 99, 235), body, border_radius=radius)
    pygame.draw.rect(surface, (96, 165, 250), body.inflate(-8, -10).move(0, -4), border_radius=max(10, int(16 * s)))
    if world == 3:
        _knitted_scarf(surface, hx, hy, r, s, frames, facing, moving)
    else:
        scarf = pygame.Rect(hx - int(r * 0.78), hy + int(8 * s), int(r * 1.56), int(10 * s))
        pygame.draw.rect(surface, (249, 115, 22), scarf, border_radius=6)
        pygame.draw.polygon(surface, (234, 88, 12), [(hx + int(8 * s), hy + int(16 * s)), (hx + int(22 * s), hy + int(28 * s)), (hx + int(4 * s), hy + int(18 * s))])
    visor = pygame.Rect(hx - int(r * 0.72), hy - int(r * 0.58), int(r * 1.44), int(r * 0.92))
    pygame.draw.rect(surface, (186, 230, 253), visor, border_radius=max(10, int(16 * s)))
    pygame.draw.rect(surface, (240, 249, 255), visor.inflate(-6, -8).move(0, -2), border_radius=max(8, int(13 * s)))
    blink = (int(frames) % 180) < 6
    if blink:
        pygame.draw.line(surface, INK, (hx - int(12 * s) + look, hy - int(6 * s)), (hx - int(4 * s) + look, hy - int(6 * s)), max(2, int(3 * s)))
        pygame.draw.line(surface, INK, (hx + int(4 * s) + look, hy - int(6 * s)), (hx + int(12 * s) + look, hy - int(6 * s)), max(2, int(3 * s)))
    else:
        eye = max(3, int(4.8 * s))
        pygame.draw.circle(surface, INK, (hx - int(9 * s) + look, hy - int(6 * s)), eye)
        pygame.draw.circle(surface, INK, (hx + int(9 * s) + look, hy - int(6 * s)), eye)
        shine = max(1, int(2 * s))
        pygame.draw.circle(surface, WHITE, (hx - int(10 * s) + look, hy - int(8 * s)), shine)
        pygame.draw.circle(surface, WHITE, (hx + int(8 * s) + look, hy - int(8 * s)), shine)
    pygame.draw.circle(surface, (251, 146, 160), (hx - int(18 * s) + look, hy + int(4 * s)), max(2, int(3.6 * s)))
    pygame.draw.circle(surface, (251, 146, 160), (hx + int(18 * s) + look, hy + int(4 * s)), max(2, int(3.6 * s)))
    smile = pygame.Rect(hx - int(10 * s) + look, hy - int(2 * s), int(20 * s), int(13 * s))
    pygame.draw.arc(surface, INK, smile, math.pi * 1.12, math.pi * 1.88, max(2, int(2.8 * s)))
    if world == 1:
        _pack_straps(surface, hx, hy, r, s)
    base = hy - r
    if world == 4:
        base = _sombrero(surface, hx, hy, r, s)
    elif world == 3:
        base = _beanie(surface, hx, hy, r, s, frames, facing, moving)
    pygame.draw.line(surface, (253, 224, 71), (hx, base), (hx, base - int(16 * s)), max(3, int(4 * s)))
    glow = GOLD if support else (250, 204, 21)
    glow_r = max(6, int(8 * s + (2 if support else 0) + math.sin(frames * 0.12) * 1.6))
    light = (hx, base - int(18 * s))
    pygame.draw.circle(surface, (253, 224, 71), light, glow_r + 3)
    pygame.draw.circle(surface, glow, light, glow_r)
    pygame.draw.circle(surface, WHITE, (light[0] - 2, light[1] - 2), max(1, int(2 * s)))
    if world == 1:
        for side, hand in enumerate(hands):
            _trekking_pole(surface, hand, y + 40 * s, s, -1 if side == 0 else 1)
    elif world == 2:
        _life_ring(surface, hx, hy, r, s, back=False)
        _bubbles(surface, light, s, frames)
    elif world == 5:
        _helmet(surface, hx, hy, r, s)


KHAKI, KHAKI_DARK, BEDROLL = (176, 140, 84), (122, 92, 52), (77, 124, 64)


def _backpack(surface, hx, hy, r, s, facing):
    """Mochila de explorador nas costas, aparecendo do lado de trás e por cima do ombro."""
    back = -1 if facing >= 0 else 1
    pack = pygame.Rect(0, 0, int(r * 1.45), int(r * 1.55))
    pack.midtop = (hx + back * int(r * 0.62), hy - int(r * 0.62))
    roll = pygame.Rect(0, 0, int(r * 1.55), max(8, int(r * 0.46)))
    roll.midbottom = (pack.centerx, pack.top + int(r * 0.12))
    pygame.draw.rect(surface, KHAKI_DARK, pack.move(0, 3), border_radius=max(6, int(12 * s)))
    pygame.draw.rect(surface, KHAKI, pack, border_radius=max(6, int(12 * s)))
    flap = pygame.Rect(pack.x, pack.y, pack.w, int(pack.h * 0.38))
    pygame.draw.rect(surface, KHAKI_DARK, flap, border_radius=max(6, int(12 * s)))
    pocket = pygame.Rect(0, 0, int(pack.w * 0.56), int(pack.h * 0.3))
    pocket.midbottom = (pack.centerx + back * int(pack.w * 0.12), pack.bottom - int(6 * s))
    pygame.draw.rect(surface, KHAKI_DARK, pocket, max(2, int(2 * s)), border_radius=max(4, int(6 * s)))
    pygame.draw.rect(surface, GOLD, (pack.centerx - int(3 * s), flap.bottom - int(4 * s), max(4, int(6 * s)), max(5, int(8 * s))), border_radius=2)
    pygame.draw.rect(surface, BEDROLL, roll, border_radius=roll.h // 2)
    pygame.draw.ellipse(surface, mix(BEDROLL, WHITE, 0.25), (roll.right - roll.h, roll.y, roll.h, roll.h))
    for band in (0.3, 0.7):
        bx = roll.x + int(roll.w * band)
        pygame.draw.line(surface, KHAKI_DARK, (bx, roll.y), (bx, roll.bottom), max(2, int(3 * s)))


def _pack_straps(surface, hx, hy, r, s):
    width = max(3, int(6 * s))
    for side in (-1, 1):
        top = (hx + side * int(r * 0.78), hy + int(r * 0.36))
        low = (hx + side * int(r * 0.6), hy + int(r * 0.8))
        pygame.draw.line(surface, KHAKI_DARK, top, low, width)
        pygame.draw.rect(surface, GOLD, (low[0] - int(3 * s), low[1] - int(9 * s), max(4, int(6 * s)), max(4, int(6 * s))), border_radius=2)


def _trekking_pole(surface, hand, ground, s, side):
    """Bastão de caminhada preso na mão, com a ponta no chão um pouco para fora."""
    hx, hy = hand
    top = (hx, hy - int(10 * s))
    tip = (hx + side * int(10 * s), int(ground))
    pygame.draw.line(surface, (71, 85, 105), top, tip, max(4, int(5 * s)))
    pygame.draw.line(surface, (226, 232, 240), (top[0] - 1, top[1]), (tip[0] - 1, tip[1]), max(1, int(2 * s)))
    grip_end = (hx + side * int(2 * s), hy + int(6 * s))
    pygame.draw.line(surface, (30, 41, 59), top, grip_end, max(5, int(7 * s)))
    pygame.draw.circle(surface, (30, 64, 175), hand, max(3, int(4.5 * s)))
    basket = (int(top[0] + (tip[0] - top[0]) * 0.86), int(top[1] + (tip[1] - top[1]) * 0.86))
    pygame.draw.ellipse(surface, (30, 41, 59), (basket[0] - int(6 * s), basket[1] - int(2 * s), max(6, int(12 * s)), max(3, int(4 * s))))


def _flipper(surface, foot, s, side, frames):
    """Pé de pato amarelo visto de frente, abrindo para fora e batendo devagar como quem nada."""
    fx, fy = foot
    flap = math.sin(frames * 0.16) * 3 * s
    heel_w, toe_w, length = 5 * s, 13 * s, 16 * s
    dx = side * 7 * s
    points = [
        (fx - heel_w, fy - 2 * s),
        (fx + heel_w, fy - 2 * s),
        (fx + dx + toe_w, fy + length + flap),
        (fx + dx + toe_w * 0.35, fy + length + 3 * s + flap),
        (fx + dx - toe_w * 0.35, fy + length + 3 * s + flap),
        (fx + dx - toe_w, fy + length + flap),
    ]
    pygame.draw.polygon(surface, (161, 98, 7), [(px, py + 2 * s) for px, py in points])
    pygame.draw.polygon(surface, (250, 204, 21), points)
    for rib in (-0.55, 0.0, 0.55):
        pygame.draw.line(surface, (234, 179, 8), (fx + rib * heel_w, fy + 2 * s),
                         (fx + dx + rib * toe_w * 0.8, fy + length + flap), max(1, int(2 * s)))
    pygame.draw.circle(surface, (30, 41, 59), (int(fx), int(fy)), max(3, int(4 * s)))


def _ring_points(cx, cy, rx, ry, start, end, steps):
    return [(cx + math.cos(start + (end - start) * i / steps) * rx, cy + math.sin(start + (end - start) * i / steps) * ry) for i in range(steps + 1)]


def _life_ring(surface, hx, hy, r, s, back: bool):
    """Boia salva-vidas na cintura; a metade de trás vem antes do corpo, a da frente depois."""
    cx, cy = hx, hy + int(r * 0.42)
    outer_x, outer_y = r * 1.3, r * 0.46
    inner_x, inner_y = r * 0.9, r * 0.22
    span = (math.pi, 2 * math.pi) if back else (0.0, math.pi)
    segments = 8
    for index in range(segments // 2):
        a0 = span[0] + (span[1] - span[0]) * index / (segments // 2)
        a1 = span[0] + (span[1] - span[0]) * (index + 1) / (segments // 2)
        outer = _ring_points(cx, cy, outer_x, outer_y, a0, a1, 5)
        inner = _ring_points(cx, cy, inner_x, inner_y, a1, a0, 5)
        tone = (220, 38, 38) if (index + (0 if back else 1)) % 2 else (248, 250, 252)
        if back:
            tone = mix(tone, INK, 0.25)
        pygame.draw.polygon(surface, tone, outer + inner)
    if not back:
        shine = _ring_points(cx, cy - 2 * s, (outer_x + inner_x) / 2, (outer_y + inner_y) / 2, 0.35 * math.pi, 0.7 * math.pi, 6)
        pygame.draw.lines(surface, WHITE, False, shine, max(2, int(2 * s)))
        pygame.draw.arc(surface, (148, 27, 27), pygame.Rect(cx - outer_x, cy - outer_y, outer_x * 2, outer_y * 2), math.pi, 2 * math.pi, max(1, int(2 * s)))


def _beanie(surface, hx, hy, r, s, frames, facing, moving) -> int:
    """Gorro de tricô vermelho e branco, igual ao cachecol, com a ponta caída e um pompom."""
    red, white, deep = (220, 38, 38), (254, 242, 242), (185, 28, 28)
    crown = pygame.Rect(0, 0, int(r * 1.9), int(r * 1.3))
    crown.midtop = (hx, hy - int(r * 1.32))
    cuff_top = hy - int(r * 0.8)
    previous = surface.get_clip()
    surface.set_clip(pygame.Rect(crown.x - 2, crown.y - 2, crown.w + 4, cuff_top - crown.y + 4).clip(previous))
    pygame.draw.ellipse(surface, red, crown)
    band = pygame.Rect(crown.x, crown.y + int(crown.h * 0.28), crown.w, max(4, int(crown.h * 0.13)))
    pygame.draw.rect(surface, white, band)
    surface.set_clip(previous)
    back = -1 if facing >= 0 else 1
    wind = 1.5 if moving else 0.6
    wave = math.sin(frames * 0.12 * wind) * 3 * s
    root = (hx + back * int(r * 0.35), crown.y + int(r * 0.1))
    tip = (hx + back * int(r * 1.15), crown.y + int(r * 0.42) + wave)
    pygame.draw.polygon(surface, red, [(root[0] - back * int(r * 0.32), root[1] + int(r * 0.08)), (root[0] + back * int(r * 0.2), root[1] - int(r * 0.08)), tip])
    pygame.draw.circle(surface, white, (int(tip[0]), int(tip[1])), max(4, int(r * 0.22)))
    for bump in range(5):
        angle = bump * math.tau / 5 + frames * 0.01
        pygame.draw.circle(surface, (241, 245, 249), (int(tip[0] + math.cos(angle) * r * 0.13), int(tip[1] + math.sin(angle) * r * 0.13)), max(2, int(r * 0.1)))
    cuff = pygame.Rect(0, 0, int(r * 2.04), max(6, int(r * 0.3)))
    cuff.midtop = (hx, cuff_top - 2)
    pygame.draw.rect(surface, deep, cuff.move(0, 2), border_radius=cuff.h // 2)
    pygame.draw.rect(surface, red, cuff, border_radius=cuff.h // 2)
    for rib in range(cuff.x + int(6 * s), cuff.right - int(4 * s), max(5, int(8 * s))):
        pygame.draw.line(surface, white, (rib, cuff.y + 3), (rib, cuff.bottom - 3), max(1, int(2 * s)))
    return crown.y + int(r * 0.06)


def _knitted_scarf(surface, hx, hy, r, s, frames, facing, moving):
    red, white = (220, 38, 38), (254, 242, 242)
    band = pygame.Rect(hx - int(r * 0.84), hy + int(6 * s), int(r * 1.68), int(13 * s))
    pygame.draw.rect(surface, red, band, border_radius=7)
    stripe = max(4, int(7 * s))
    for index, sx in enumerate(range(band.x + 4, band.right - 4, stripe * 2)):
        pygame.draw.rect(surface, white, (sx, band.y + 2, stripe, band.h - 4), border_radius=2)
    wind = 1.6 if moving else 0.6
    back = -1 if facing >= 0 else 1
    root = (hx + back * int(r * 0.55), hy + int(14 * s))
    for tail in range(2):
        points = []
        for step in range(6):
            t = step / 5
            wave = math.sin(frames * 0.22 * wind + step * 0.9 + tail * 1.4) * 5 * s * t
            px = root[0] + back * t * (18 + 10 * wind) * s
            py = root[1] + t * (14 + tail * 6) * s + wave
            points.append((px, py))
        width = max(4, int(8 * s))
        pygame.draw.lines(surface, red, False, points, width)
        for index, point in enumerate(points[1::2]):
            pygame.draw.circle(surface, white, (int(point[0]), int(point[1])), max(2, int(2.6 * s)))
        end = points[-1]
        for fringe in (-3, 0, 3):
            pygame.draw.line(surface, white, end, (end[0] + back * 4 * s, end[1] + fringe * s + 5 * s), 2)


def _sombrero(surface, hx, hy, r, s) -> int:
    straw, dark, band = (234, 179, 8), (161, 98, 7), (220, 38, 38)
    brim = pygame.Rect(0, 0, int(r * 3.1), max(10, int(r * 0.55)))
    brim.center = (hx, hy - r + int(4 * s))
    crown = pygame.Rect(0, 0, int(r * 1.15), int(r * 0.95))
    crown.midbottom = (hx, brim.centery + int(3 * s))
    pygame.draw.ellipse(surface, dark, brim.move(0, 3))
    pygame.draw.ellipse(surface, straw, brim)
    pygame.draw.ellipse(surface, dark, brim, 2)
    pygame.draw.rect(surface, straw, crown, border_top_left_radius=int(crown.w * 0.45), border_top_right_radius=int(crown.w * 0.45))
    pygame.draw.rect(surface, dark, crown, 2, border_top_left_radius=int(crown.w * 0.45), border_top_right_radius=int(crown.w * 0.45))
    strip = pygame.Rect(crown.x + 2, crown.bottom - int(10 * s), crown.w - 4, max(4, int(6 * s)))
    pygame.draw.rect(surface, band, strip)
    for index in range(3):
        cx = strip.x + strip.w * (index + 1) // 4
        pygame.draw.circle(surface, (34, 197, 94), (cx, strip.centery), max(2, int(2 * s)))
    for edge in range(brim.x + 8, brim.right - 6, max(8, int(12 * s))):
        pygame.draw.circle(surface, band, (edge, brim.bottom - 2), max(2, int(2 * s)))
    return crown.top


def _bubbles(surface, light, s, frames):
    for index in range(3):
        phase = (frames * 0.012 + index / 3) % 1.0
        bx = light[0] + math.sin(frames * 0.05 + index * 2) * 8 * s + index * 4
        by = light[1] - phase * 70 * s
        radius = max(2, int((3 + index * 1.5) * s * (0.6 + phase * 0.6)))
        pygame.draw.circle(surface, (224, 242, 254), (int(bx), int(by)), radius, 2)


def _helmet(surface, hx, hy, r, s):
    radius = int(r * 1.62)
    center = (hx, hy - int(r * 0.32))
    if not is_constrained():
        key = ("helmet", radius)
        dome = _CACHE.get(key)
        if dome is None:
            dome = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(dome, (186, 230, 253, 58), (radius + 2, radius + 2), radius)
            pygame.draw.arc(dome, (255, 255, 255, 170), pygame.Rect(radius * 0.35, radius * 0.3, radius * 0.9, radius * 0.9), 1.7, 2.9, max(3, int(5 * s)))
            _CACHE[key] = dome
        surface.blit(dome, (center[0] - radius - 2, center[1] - radius - 2))
    pygame.draw.circle(surface, (226, 232, 240), center, radius, max(2, int(3 * s)))
    ring = pygame.Rect(0, 0, int(r * 2.3), max(8, int(12 * s)))
    ring.center = (hx, hy + int(r * 0.98))
    pygame.draw.rect(surface, (148, 163, 184), ring, border_radius=6)
    pygame.draw.rect(surface, (71, 85, 105), ring, 2, border_radius=6)


# Física do Léo em cada mundo: aceleração, amortecimento e velocidade máxima.
MOTION = {
    1: (1800.0, 6.2, 900.0),
    2: (1300.0, 3.2, 520.0),
    3: (1700.0, 2.4, 700.0),
    4: (1800.0, 6.2, 900.0),
    5: (1000.0, 1.2, 420.0),
}
RUN_BOOST = 1.75  # Quadrado segurado: acelera e anda mais rápido, como no Mario


class HeroMotion:
    """Move o Léo com a física do mundo: firme, na água, no gelo ou flutuando."""

    def __init__(self, world: int, x: float, y: float, bounds: pygame.Rect):
        self.world = world
        self.accel, self.damp, self.limit = MOTION.get(world, MOTION[1])
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.bounds = pygame.Rect(bounds)
        self.facing = 1
        self.time = 0.0

    def update(self, dt: float, inp, follow_click: bool = True, run: bool = False) -> None:
        self.time += dt
        boost = RUN_BOOST if run else 1.0
        self.vx += inp.held_x * self.accel * boost * dt
        self.vy += inp.held_y * self.accel * boost * dt
        if follow_click and inp.click:
            tx, ty = inp.mouse
            if self.world in (2, 3, 5):
                self.vx += (tx - self.x) * 2.2
                self.vy += (ty - self.y) * 2.2
            else:
                self.x, self.y = float(tx), float(ty)
                self.vx = self.vy = 0.0
        if self.world == 2:
            self.vx += math.sin(self.time * 1.3) * 18 * dt
            self.vy += math.sin(self.time * 0.9) * 14 * dt
        elif self.world == 5:
            self.vy += math.sin(self.time * 0.8) * 22 * dt
        keep = max(0.0, 1.0 - self.damp * dt)
        self.vx *= keep
        self.vy *= keep
        speed = math.hypot(self.vx, self.vy)
        limit = self.limit * boost
        if speed > limit:
            self.vx *= limit / speed
            self.vy *= limit / speed
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < self.bounds.left or self.x > self.bounds.right:
            self.x = min(self.bounds.right, max(self.bounds.left, self.x))
            self.vx *= -0.3 if self.world in (3, 5) else 0.0
        if self.y < self.bounds.top or self.y > self.bounds.bottom:
            self.y = min(self.bounds.bottom, max(self.bounds.top, self.y))
            self.vy *= -0.3 if self.world in (3, 5) else 0.0
        if abs(self.vx) > 20:
            self.facing = 1 if self.vx > 0 else -1

    def place(self, x: float, y: float) -> None:
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0

    @property
    def moving(self) -> bool:
        return math.hypot(self.vx, self.vy) > 30


def draw_token(surface, fonts, x, y, label, highlighted, tick, radius=38, world=1):
    """Ficha de letra (bolinha) ou de sílaba/palavra (pílula), conforme o tamanho."""
    label = str(label)
    if len(label) <= 2:
        draw_letter_orb(surface, fonts, x, y, label, highlighted, tick, radius if len(label) == 1 else radius + 6)
        return pygame.Rect(int(x - radius), int(y - radius), radius * 2, radius * 2)
    hover = math.sin(_frames(tick) * 0.1 + x * 0.01) * 4
    size = 30 if len(label) <= 8 else 24
    face = fonts.render(label, size, INK)
    rect = pygame.Rect(0, 0, max(radius * 2, face.get_width() + 34), max(56, face.get_height() + 20))
    rect.center = (int(x), int(y + hover))
    tone = {1: (74, 222, 128), 2: (56, 189, 248), 3: (165, 180, 252), 4: (251, 191, 36), 5: (216, 180, 254)}.get(world, (147, 197, 253))
    pygame.draw.rect(surface, (15, 23, 42), rect.move(0, 5), border_radius=rect.h // 2)
    pygame.draw.rect(surface, mix(tone, WHITE, 0.55 if highlighted else 0.78), rect, border_radius=rect.h // 2)
    pygame.draw.rect(surface, GOLD if highlighted else tone, rect, 5 if highlighted else 3, border_radius=rect.h // 2)
    surface.blit(face, face.get_rect(center=rect.center))
    return rect


def draw_mouth_widget(surface, fonts, cx, cy, mouth, caption, tick, talking=False, scale=1.0):
    s = scale
    frames = _frames(tick)
    radius = int(68 * s)
    pygame.draw.circle(surface, (252, 211, 77), (int(cx), int(cy + 3)), radius)
    pygame.draw.circle(surface, CREAM, (int(cx), int(cy)), radius)
    pygame.draw.circle(surface, AMBER, (int(cx), int(cy)), radius, max(3, int(5 * s)))
    wave = abs(math.sin(frames * 0.25)) if talking else 0.35
    kind = (mouth or "SMILE_MID").upper()
    if kind in ("OPEN_WIDE", "A"):
        ox, oy = int((36 + wave * 6) * s), int((14 + wave * 20) * s)
    elif kind in ("ROUND_LIPS", "O", "U"):
        ox, oy = int((20 + wave * 6) * s), int((18 + wave * 12) * s)
    elif kind in ("BILABIAL", "M", "B", "P"):
        ox, oy = int(34 * s), int((3 if wave < 0.45 else wave * 18) * s)
    elif kind in ("LABIODENTAL", "F", "V"):
        ox, oy = int(34 * s), int((8 + wave * 12) * s)
    elif kind in ("VELAR", "K", "G"):
        ox, oy = int((30 + wave * 4) * s), int((12 + wave * 10) * s)
    else:
        ox, oy = int((34 + wave * 5) * s), int((10 + wave * 15) * s)
    mouth_rect = pygame.Rect(cx - ox, cy - 6 * s - oy, ox * 2, max(6, oy * 2))
    pygame.draw.ellipse(surface, (127, 29, 29), mouth_rect)
    if oy > 7 * s:
        tongue = pygame.Rect(cx - int(ox * 0.5), cy - 4 * s, ox, int(oy * 0.8))
        pygame.draw.ellipse(surface, (251, 113, 133), tongue)
        teeth = pygame.Rect(cx - int(ox * 0.6), cy - 5 * s - oy, int(ox * 1.2), max(4, int(6 * s)))
        pygame.draw.rect(surface, WHITE, teeth, border_radius=2)
    pygame.draw.ellipse(surface, (225, 29, 72), mouth_rect, max(2, int(5 * s)))
    badge = pygame.Rect(cx - 58 * s, cy + 44 * s, 116 * s, 28 * s)
    pygame.draw.rect(surface, BLUE, badge, border_radius=max(8, int(10 * s)))
    label = f"Som: {caption}" if caption else "Som"
    text(surface, fonts, label, max(13, int(16 * s)), badge.center, WHITE, None, "center")


def draw_golden_arrow(surface, x, y, tick):
    shift = int(math.sin(_frames(tick) * 0.18) * 9)
    ay = int(y - 62 + shift)
    ax = int(x)
    pygame.draw.circle(surface, (254, 240, 138), (ax, ay + 18), 22)
    pts = [
        (ax - 16, ay - 16),
        (ax + 16, ay - 16),
        (ax + 16, ay + 2),
        (ax + 28, ay + 2),
        (ax, ay + 28),
        (ax - 28, ay + 2),
        (ax - 16, ay + 2),
    ]
    pygame.draw.polygon(surface, GOLD, pts)
    pygame.draw.polygon(surface, GOLD_DEEP, pts, 3)


def draw_letter_orb(surface, fonts, x, y, letter, highlighted, tick, radius=38):
    hover = math.sin(_frames(tick) * 0.1 + x * 0.01) * 5
    cy = int(y + hover)
    cx = int(x)
    tones = {"A": (248, 113, 113), "E": (251, 146, 60), "I": (250, 204, 21), "O": (74, 222, 128), "U": (96, 165, 250)}
    jewel = tones.get(str(letter).upper()[:1], (147, 197, 253))
    pygame.draw.ellipse(surface, (15, 23, 42), pygame.Rect(cx - radius + 6, cy + radius - 8, radius * 2 - 12, 12))
    pygame.draw.circle(surface, mix(jewel, INK, 0.35), (cx, cy + 4), radius)
    fill = mix(jewel, WHITE, 0.72 if highlighted else 0.88)
    pygame.draw.circle(surface, fill, (cx, cy), radius)
    pygame.draw.circle(surface, jewel if highlighted else mix(jewel, WHITE, 0.2), (cx, cy), radius, 5 if highlighted else 3)
    if not is_constrained():
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*jewel, 50 if highlighted else 28), (radius, radius), radius - 2)
        surface.blit(glow, (cx - radius, cy - radius))
    pygame.draw.circle(surface, WHITE, (cx - int(radius * 0.35), cy - int(radius * 0.38)), max(5, radius // 5))
    pygame.draw.circle(surface, (255, 255, 255, ), (cx + int(radius * 0.28), cy - int(radius * 0.12)), max(2, radius // 9))
    text(surface, fonts, letter, max(28, int(radius * 0.95)), (cx, cy), INK, None, "center")


def draw_bubble(surface, fonts, center, radius, icon_drawer, word, highlighted):
    x, y = int(center[0]), int(center[1])
    pygame.draw.ellipse(surface, (15, 23, 42), pygame.Rect(x - radius + 8, y + radius - 10, radius * 2 - 16, 14))
    fill = (254, 240, 138) if highlighted else (224, 242, 254)
    edge = AMBER if highlighted else (14, 165, 233)
    pygame.draw.circle(surface, mix(edge, WHITE, 0.35), (x, y + 5), radius)
    pygame.draw.circle(surface, fill, (x, y), radius)
    pygame.draw.circle(surface, edge, (x, y), radius, 5 if highlighted else 3)
    pygame.draw.circle(surface, WHITE, (x - int(radius * 0.32), y - int(radius * 0.34)), 12)
    pygame.draw.circle(surface, WHITE, (x + int(radius * 0.22), y - int(radius * 0.12)), 6)
    if icon_drawer:
        icon_drawer(surface, pygame.Rect(x - 36, y - 46, 72, 68))
    if word:
        text(surface, fonts, word, 20, (x, y + 32), INK, None, "center")


def draw_map_node(surface, fonts, x, y, number, name, stars, selected, unlocked, tick):
    frames = _frames(tick)
    pulse = int(math.sin(frames * 0.16) * 4) if selected else 0
    rad = (42 if selected else 32) + pulse
    if unlocked:
        fill = (16, 185, 129) if stars > 0 else (37, 99, 235)
    else:
        fill = (100, 116, 139)
    pygame.draw.ellipse(surface, (21, 128, 61), pygame.Rect(x - rad - 14, y + rad - 16, (rad + 14) * 2, 28))
    pygame.draw.ellipse(surface, (74, 222, 128), pygame.Rect(x - rad - 6, y + rad - 22, (rad + 6) * 2, 20))
    pygame.draw.circle(surface, (120, 53, 15), (int(x), int(y + 8)), rad + 4)
    pygame.draw.circle(surface, fill, (int(x), int(y)), rad)
    pygame.draw.circle(surface, mix(fill, WHITE, 0.35), (int(x - 6), int(y - 8)), max(8, rad // 3))
    pygame.draw.circle(surface, GOLD if selected else WHITE, (int(x), int(y)), rad, 5 if selected else 3)
    text(surface, fonts, str(number), 26, (x, y - 2), WHITE, None, "center")
    plate = pygame.Rect(x - 62, y + rad + 10, 124, 36)
    pygame.draw.rect(surface, (15, 23, 42), plate.move(0, 3), border_radius=14)
    pygame.draw.rect(surface, INK, plate, border_radius=14)
    if selected:
        pygame.draw.rect(surface, GOLD, plate, 2, border_radius=14)
    text(surface, fonts, name, 15, (x, plate.y + 8), WHITE, None, "midtop")
    for index in range(3):
        color = GOLD if index < stars else (51, 65, 85)
        pygame.draw.circle(surface, color, (x - 16 + index * 16, plate.y + 27), 4)


def draw_island(surface, fonts, x, y, color, letter, name, stars, selected, locked, tick):
    draw_map_node(surface, fonts, x, y, letter, name, stars, selected, not locked, tick)


def draw_title_card(surface, comfort=False):
    from graphics.art import blit_card, title_card

    fade = 70 if comfort else 0
    if blit_card(surface, title_card(), fade):
        surface.blit(overlay((460, HEIGHT), (12, 22, 36, 110)), (820, 0))
        return True
    return False


def draw_vale_card(surface, comfort=False):
    from graphics.art import blit_card, vale_card

    return blit_card(surface, vale_card(), 55 if comfort else 8)


def draw_speech_bubble(surface, fonts, rect, lines, tail=(180, 420)):
    pygame.draw.rect(surface, (15, 23, 42), rect.move(0, 6), border_radius=26)
    pygame.draw.rect(surface, WHITE, rect, border_radius=26)
    pygame.draw.rect(surface, BLUE, rect, 4, border_radius=26)
    tip_x = max(rect.left + 28, min(rect.right - 28, tail[0]))
    tip = [(tip_x - 16, rect.bottom - 2), (tip_x + 16, rect.bottom - 2), (tip_x, min(HEIGHT - 8, tail[1]))]
    pygame.draw.polygon(surface, (15, 23, 42), [(p[0], p[1] + 4) for p in tip])
    pygame.draw.polygon(surface, WHITE, tip)
    pygame.draw.lines(surface, BLUE, False, [tip[0], tip[2], tip[1]], 4)
    top = rect.y + 20
    gap = 36 if len(lines) < 3 else 28
    for index, line in enumerate(lines):
        size = 24 if index == 0 else 20
        text(surface, fonts, line, size, (rect.centerx, top + index * gap), (30, 41, 59), None, "midtop")


def curve_points(nodes, steps=14):
    points = []
    for index, start in enumerate(nodes[:-1]):
        end = nodes[index + 1]
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.hypot(dx, dy) or 1
        side = -1 if index % 2 == 0 else 1
        bulge = 118 * side
        ctrl = (mx - dy / length * bulge, my + dx / length * bulge)
        for step in range(steps + (1 if index == len(nodes) - 2 else 0)):
            t = step / steps
            u = 1 - t
            points.append((
                u * u * start[0] + 2 * u * t * ctrl[0] + t * t * end[0],
                u * u * start[1] + 2 * u * t * ctrl[1] + t * t * end[1],
            ))
    return points


def draw_curved_path(surface, nodes):
    key = tuple((int(x), int(y)) for x, y in nodes)
    points = _PATH.get(key)
    if points is None:
        points = curve_points(nodes)
        _PATH[key] = points
    if len(points) < 2:
        return
    pygame.draw.lines(surface, (88, 42, 18), False, [(x, y + 9) for x, y in points], 26)
    pygame.draw.lines(surface, (180, 83, 9), False, [(x, y + 5) for x, y in points], 20)
    pygame.draw.lines(surface, (251, 191, 36), False, points, 14)
    pygame.draw.lines(surface, (254, 243, 199), False, points, 5)


def dashed_line(surface, color, start, end, width=6, dash=16, gap=12):
    ax, ay = start
    bx, by = end
    length = math.hypot(bx - ax, by - ay)
    if length < 1:
        return
    dx = (bx - ax) / length
    dy = (by - ay) / length
    traveled = 0
    while traveled < length:
        stop = min(length, traveled + dash)
        pygame.draw.line(
            surface,
            color,
            (ax + dx * traveled, ay + dy * traveled),
            (ax + dx * stop, ay + dy * stop),
            width,
        )
        traveled += dash + gap
