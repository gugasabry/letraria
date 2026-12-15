"""Portais entre os mundos: fuga do Papaletras, viagem temática e chegada.

Cada viagem combina com o mundo de destino:
1 → 2  redemoinho de água (vórtice) que engole a floresta e vira um túnel submarino;
2 → 3  bolhas sobem, o mar congela, nevasca com aurora e o gelo se estilhaça no destino;
3 → 4  trenós na avalanche, a neve vira areia num tornado e a cortina de areia voa;
4 → 5  contagem regressiva, foguete, hiperespaço e saída de dobra no espaço.

No meio da viagem o Léo troca de roupa (a do mundo novo) com um estouro de estrelas.

Feito para a TV Box: partículas calculadas a partir do tempo (sem estado), poucas
superfícies com transparência, sprites com escala e giro em degraus guardados em cache
e menos partículas quando `is_constrained()`.
"""

from __future__ import annotations

import math
import random
from collections import OrderedDict

import pygame

from config import HEIGHT, WIDTH, is_constrained
from data.worlds import WORLDS
from graphics.art import Backdrop, fallback, load
from graphics.look import INK, WHITE, draw_hero, mix, text

ESCAPE = 3.2
TRAVEL = 1.9
REVEAL = ESCAPE + TRAVEL
LENGTH = REVEAL + 3.9
SWAP = 0.95  # troca de roupa, no meio da viagem
FEET = 604
LEO_SCALE = 1.6
CENTER = (WIDTH // 2, HEIGHT // 2)


# ------------------------------------------------------------------ utilidades
def clamp(t: float) -> float:
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def smooth(t: float) -> float:
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t: float) -> float:
    t = clamp(t)
    return t * t * t


def back_out(t: float) -> float:
    t = clamp(t)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


_WASH: dict[tuple, pygame.Surface] = {}
_GLOW: dict[tuple, pygame.Surface] = {}


def wash(surface: pygame.Surface, color: tuple, alpha: float) -> None:
    """Tela inteira de uma cor com transparência por superfície (barato, sem alfa por pixel)."""
    alpha = int(alpha)
    if alpha <= 0:
        return
    sheet = _WASH.get(color)
    if sheet is None:
        sheet = pygame.Surface((WIDTH, HEIGHT)).convert()
        sheet.fill(color)
        _WASH[color] = sheet
    sheet.set_alpha(min(255, alpha))
    surface.blit(sheet, (0, 0))


def glow(surface: pygame.Surface, center, radius: float, color: tuple, strength: float = 1.0) -> None:
    """Brilho somado (BLEND_ADD) com raio em degraus de 16 px."""
    if strength <= 0.02 or radius < 8:
        return
    radius = min(radius, 128 if is_constrained() else 256)
    radius = max(16, int(radius / 16) * 16)
    level = max(1, min(8, round(strength * 8)))
    key = (radius, color, level)
    sheet = _GLOW.get(key)
    if sheet is None:
        sheet = pygame.Surface((radius * 2, radius * 2)).convert()
        sheet.fill((0, 0, 0))
        rings = 10
        for ring in range(rings, 0, -1):
            k = ring / rings
            power = (1 - k) ** 1.6 * level / 8
            pygame.draw.circle(sheet, tuple(int(c * power) for c in color), (radius, radius), int(radius * k))
        if len(_GLOW) > 40:
            _GLOW.clear()
        _GLOW[key] = sheet
    surface.blit(sheet, (int(center[0] - radius), int(center[1] - radius)), special_flags=pygame.BLEND_ADD)


def star_points(cx: float, cy: float, size: float, spin: float = 0.0) -> list[tuple[float, float]]:
    """Estrela de quatro pontas (brilho de desenho animado)."""
    points = []
    for index in range(8):
        angle = spin + index * math.pi / 4
        reach = size if index % 2 == 0 else size * 0.32
        points.append((cx + math.cos(angle) * reach, cy + math.sin(angle) * reach))
    return points


class Sprites:
    """Quadros prontos do Léo e do Papaletras. Altura em degraus e giro em degraus,
    a partir de uma cópia-mestra pequena: redimensionar fica barato na TV Box."""

    MASTER = 280

    def __init__(self, light: bool):
        self.light = light
        self.cache: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self.masters: dict[tuple, pygame.Surface | None] = {}

    def _master(self, name: str, flip: bool) -> pygame.Surface | None:
        key = (name, flip)
        if key not in self.masters:
            source = load(name)
            if source is None:
                self.masters[key] = None
            else:
                width = max(1, round(source.get_width() * self.MASTER / source.get_height()))
                master = pygame.transform.smoothscale(source, (width, self.MASTER))
                self.masters[key] = pygame.transform.flip(master, True, False) if flip else master
        return self.masters[key]

    def get(self, name: str, height: float, angle: float = 0.0, flip: bool = False) -> pygame.Surface | None:
        step_h = 12 if self.light else 6
        step_a = 15 if self.light else 5
        height = max(step_h, int(round(height / step_h)) * step_h)
        angle = int(round(angle / step_a)) * step_a % 360
        key = (name, height, angle, flip)
        sprite = self.cache.get(key)
        if sprite is not None:
            self.cache.move_to_end(key)
            return sprite
        plain = self.cache.get((name, height, 0, flip))
        if plain is None:
            master = self._master(name, flip)
            if master is None:
                return None
            width = max(1, round(master.get_width() * height / master.get_height()))
            scaler = pygame.transform.smoothscale if height <= self.MASTER else pygame.transform.scale
            plain = scaler(master, (width, height))
            self._put((name, height, 0, flip), plain)
        sprite = pygame.transform.rotate(plain, angle) if angle else plain
        self._put(key, sprite)
        return sprite

    def _put(self, key, sprite) -> None:
        self.cache[key] = sprite
        while len(self.cache) > (70 if self.light else 140):
            self.cache.popitem(last=False)

    def blit(self, surface, name, x, y, height, angle=0.0, flip=False) -> None:
        sprite = self.get(name, height, angle, flip)
        if sprite is not None:
            surface.blit(sprite, sprite.get_rect(center=(int(x), int(y))))


# ------------------------------------------------------------------ viagem base
class Journey:
    """Uma viagem. `escape` desenha sobre o fundo do mundo de origem, `travel` pinta a
    tela inteira e `reveal` desenha por cima do mapa do mundo de destino."""

    sounds: tuple[tuple[float, str], ...] = ()
    land_after = 0.8
    land_time = 0.9
    puff = (255, 255, 255)

    def __init__(self, scene):
        self.scene = scene
        self.app = scene.app
        self.light = scene.light
        self.sprites = scene.sprites
        self.origin = scene.origin
        self.target = scene.target
        self.rng = random.Random(scene.origin * 97 + 13)
        self.many = 0.45 if self.light else 1.0

    def count(self, full: int) -> int:
        return max(3, int(full * self.many))

    # --- Léo
    def leo(self, surface, x, y, height, angle=0.0, world=None, frame="jump") -> None:
        world = world or self.origin
        self.sprites.blit(surface, f"leo_w{world}_{frame}", x, y, height, angle)

    def traveler(self, surface, t, x, y, height, angle) -> None:
        """Léo na viagem; em SWAP troca para a roupa do mundo novo com estouro de estrelas."""
        world = self.origin if t < SWAP else self.target
        self.leo(surface, x, y, height, angle, world)
        burst = t - SWAP
        if 0 <= burst < 0.6:
            self.poof(surface, x, y, burst)

    def poof(self, surface, x, y, age) -> None:
        grow = ease_out(age / 0.6)
        if age < 0.18:
            pygame.draw.circle(surface, WHITE, (int(x), int(y)), int(40 + age * 500))
        pygame.draw.circle(surface, (254, 240, 138), (int(x), int(y)), int(60 + grow * 170), max(2, int(10 * (1 - grow))))
        for index in range(10 if not self.light else 6):
            angle = index * math.tau / (10 if not self.light else 6) + 0.3
            reach = 40 + grow * 190
            size = 18 * (1 - grow) + 4
            color = (254, 240, 138) if index % 2 else WHITE
            pygame.draw.polygon(surface, color, star_points(x + math.cos(angle) * reach, y + math.sin(angle) * reach,
                                                            size, age * 6))

    def land(self, surface, t) -> None:
        """Chegada: o Léo (roupa nova) desce e acena; nuvem de pó do tema ao tocar o chão."""
        p = (t - self.land_after) / self.land_time
        if p < 0:
            return
        x = WIDTH // 2
        if p < 1:
            fall = back_out(p) if self.land_time < 1.2 else smooth(p)
            feet = lerp(-80, FEET, fall)
            sway = math.sin(p * math.pi * 2) * 8
            self.leo(surface, x, feet - 95, 190, sway, self.target, self.land_frame())
            return
        draw_hero(surface, x, FEET - 40 * LEO_SCALE, self.app.tick, scale=LEO_SCALE, facing=1,
                  world=self.target, pose="wave")
        age = t - self.land_after - self.land_time
        if age < 0.6:
            spread = ease_out(age / 0.6)
            for side in (-1, 1):
                for k in range(3):
                    px = x + side * (40 + spread * (60 + k * 40))
                    py = FEET - 6 - k * 6 - spread * 16
                    pygame.draw.circle(surface, mix(self.puff, WHITE, 0.3), (int(px), int(py)),
                                       max(2, int((16 - k * 3) * (1 - spread * 0.7))))

    def land_frame(self) -> str:
        return "jump"

    # --- ganchos
    def escape(self, surface, t) -> None:
        pass

    def travel(self, surface, t) -> None:
        fallback(surface)
        self.traveler(surface, t, CENTER[0], CENTER[1], 170, 0)

    def reveal(self, surface, t) -> None:
        pass

    def papa(self, surface, x, y, height, angle=0.0, frame="papa_laugh", flip=False) -> None:
        self.sprites.blit(surface, frame, x, y, height, angle, flip)


# ------------------------------------------------------------------ 1 → 2: vórtice
class Vortex(Journey):
    """Floresta → Mar: um redemoinho de água abre no meio da floresta e engole tudo."""

    sounds = ((0.3, "whoosh"), (2.05, "pop"), (2.3, "jump"), (2.6, "whoosh"))
    land_time = 1.5
    puff = (125, 211, 252)
    EYE = (800, 330)
    OUTER = (45, 212, 191)
    INNER = (8, 30, 60)

    def __init__(self, scene):
        super().__init__(scene)
        rng = self.rng
        self.debris = [
            {"a": rng.uniform(0, math.tau), "r": rng.uniform(520, 900), "start": rng.uniform(0.35, 2.3),
             "life": rng.uniform(0.9, 1.4), "leaf": rng.random() < 0.65, "size": rng.uniform(7, 13),
             "tone": rng.choice(((34, 197, 94), (74, 222, 128), (21, 128, 61), (190, 242, 100)))}
            for _ in range(self.count(30))
        ]
        self.bubbles = [(rng.uniform(0, math.tau), rng.random(), rng.uniform(0.7, 1.3)) for _ in range(self.count(34))]
        self.rising = [(rng.uniform(40, WIDTH - 40), rng.random(), rng.uniform(70, 150), rng.uniform(3, 9))
                       for _ in range(self.count(16))]
        self.wall: pygame.Surface | None = None

    def vortex(self, surface, eye, radius, spin, inner_hole=0.0) -> None:
        """Redemoinho: camadas que escurecem para o centro e braços de espuma em espiral."""
        layers = 6 if self.light else 9
        cx, cy = eye
        if inner_hole <= 0:
            for k in range(layers):
                f = k / (layers - 1)
                r = radius * (1 - f * 0.93)
                off = radius * 0.07 * f
                ox = cx + math.cos(spin * 0.8 + f * 3) * off
                oy = cy + math.sin(spin * 0.8 + f * 3) * off
                pygame.draw.circle(surface, mix(self.OUTER, self.INNER, f ** 0.8), (int(ox), int(oy)), max(2, int(r)))
        arms = 4 if self.light else 7
        steps = 10 if self.light else 18
        for arm in range(arms):
            base = spin + arm * math.tau / arms
            points = []
            for i in range(steps):
                f = i / (steps - 1)
                r = lerp(radius * 0.98, max(inner_hole, radius * 0.08), f)
                angle = base + f * 3.6
                points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
            width = max(2, int(radius * (0.035 if arm % 2 else 0.02)))
            color = (224, 255, 255) if arm % 2 else (153, 246, 228)
            pygame.draw.lines(surface, color, False, points, width)
        if inner_hole <= 0 and radius < 700:
            pygame.draw.circle(surface, (204, 251, 241), (int(cx), int(cy)), int(radius), max(3, int(radius / 26)))
            glow(surface, eye, min(160, radius * 0.35), (90, 200, 255), 0.7)

    def escape(self, surface, t) -> None:
        eye = self.EYE
        opening = back_out((t - 0.3) / 1.0)
        radius = 30 + opening * 200 + math.sin(t * 5) * 4
        radius += smooth((t - 2.55) / 0.65) * 1100
        spin = t * 2.2 + t * t * 0.7
        if t > 0.25:
            self.vortex(surface, eye, radius, spin)
            if radius < 700:
                drops = 8 if self.light else 16
                for index in range(drops):
                    angle = spin * 1.3 + index * math.tau / drops
                    reach = radius + 12 + math.sin(t * 7 + index * 2) * 7
                    pygame.draw.circle(surface, (204, 251, 241), (int(eye[0] + math.cos(angle) * reach),
                                                                  int(eye[1] + math.sin(angle) * reach)), 5 + index % 3)
        # folhas e gotas puxadas em espiral
        for item in self.debris:
            p = (t - item["start"]) / item["life"]
            if not 0 <= p < 1:
                continue
            r = item["r"] * (1 - p) ** 1.5 + 10
            angle = item["a"] + p * 5.5
            x = eye[0] + math.cos(angle) * r
            y = eye[1] + math.sin(angle) * r * 0.85
            size = item["size"] * (1 - p * 0.7)
            if item["leaf"]:
                spin_leaf = angle * 2
                dx, dy = math.cos(spin_leaf) * size, math.sin(spin_leaf) * size
                pygame.draw.polygon(surface, item["tone"], [(x - dx, y - dy), (x - dy * 0.45, y + dx * 0.45),
                                                            (x + dx, y + dy), (x + dy * 0.45, y - dx * 0.45)])
            else:
                pygame.draw.circle(surface, (186, 230, 253), (int(x), int(y)), max(2, int(size * 0.5)))
        # Papaletras ri, depois é sugado girando
        if t < 0.9:
            bob = math.sin(t * 8) * 4
            self.papa(surface, 1060, 470 + bob, 250)
        else:
            p = ease_in((t - 0.9) / 1.15)
            if p < 1:
                sx, sy = 1060 - eye[0], 470 - eye[1]
                r0, a0 = math.hypot(sx, sy), math.atan2(sy, sx)
                r = r0 * (1 - p)
                angle = a0 + p * 4.5
                self.papa(surface, eye[0] + math.cos(angle) * r, eye[1] + math.sin(angle) * r,
                          250 * (1 - p * 0.9), p * 620, frame="papa_taunt")
        # estalo quando o Papaletras some
        if 2.05 <= t < 2.6:
            age = (t - 2.05) / 0.55
            pygame.draw.circle(surface, WHITE, eye, int(30 + age * 260), max(2, int(8 * (1 - age))))
        # Léo corre e pula atrás
        if 1.1 <= t < 2.3:
            run = ease_out((t - 1.1) / 1.2)
            draw_hero(surface, lerp(-90, 400, run), FEET - 40 * 1.5, self.app.tick, scale=1.5, facing=1,
                      moving=run < 0.98, world=self.origin, running=True)
        elif 2.3 <= t < 3.1:
            p = (t - 2.3) / 0.8
            x = lerp(400, eye[0], ease_in(p))
            y = lerp(FEET - 95, eye[1], ease_in(p)) - math.sin(p * math.pi) * 170
            self.leo(surface, x, y, 190 * (1 - p * 0.85), p * 400)

    def travel(self, surface, t) -> None:
        cx = CENTER[0] + math.sin(t * 2.3) * 30
        cy = CENTER[1] + math.cos(t * 1.9) * 20
        surface.fill(self.INNER)
        rings = 7 if self.light else 12
        bands = sorted(((t * 0.85 + i / rings) % 1.0 for i in range(rings)), reverse=True)
        for phase in bands:
            r = 24 + phase ** 2 * 1000
            pygame.draw.circle(surface, mix((10, 50, 90), (34, 160, 200), phase ** 0.7), (int(cx), int(cy)), int(r))
        self.vortex(surface, (cx, cy), 1000, t * 3.2, inner_hole=60)
        for angle, offset, speed in self.bubbles:
            phase = (t * 0.75 * speed + offset) % 1.0
            r = 30 + phase ** 2 * 850
            a = angle + t * 0.7
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            size = 2 + phase * 16
            pygame.draw.circle(surface, (224, 242, 254), (int(x), int(y)), int(size), max(1, int(size * 0.25)))
            if size > 7:
                pygame.draw.circle(surface, WHITE, (int(x - size * 0.35), int(y - size * 0.35)), max(1, int(size * 0.2)))
        glow(surface, (cx, cy), 160, (60, 180, 255), 0.6)
        float_y = math.sin(t * 5) * 10
        self.traveler(surface, t, CENTER[0], CENTER[1] + float_y, 150 + t * 30, math.sin(t * 3) * 14 + t * 40)

    def reveal(self, surface, t) -> None:
        # o redemoinho recua para as bordas e mostra o fundo do mar
        opening = ease_out(t / 1.2)
        if opening < 1:
            hole = 20 + opening * 900
            outer = 1500
            # parede com furo: cor-chave no círculo (preencher + blit é barato; anel grosso não)
            if self.wall is None:
                self.wall = pygame.Surface((WIDTH, HEIGHT)).convert()
                self.wall.set_colorkey((255, 0, 255))
            self.wall.fill((12, 74, 110))
            pygame.draw.circle(self.wall, (255, 0, 255), CENTER, int(hole))
            surface.blit(self.wall, (0, 0))
            self.vortex(surface, CENTER, outer, -t * 3, inner_hole=hole)
            pygame.draw.circle(surface, WHITE, CENTER, int(hole), max(3, int(12 * (1 - opening) + 3)))
            for index in range(18 if not self.light else 9):
                angle = index * math.tau / (18 if not self.light else 9) + t * 4
                r = hole + 14 + math.sin(t * 9 + index) * 8
                pygame.draw.circle(surface, (224, 242, 254), (int(CENTER[0] + math.cos(angle) * r),
                                                              int(CENTER[1] + math.sin(angle) * r)), 6)
        for x, offset, speed, size in self.rising:
            y = HEIGHT + 30 - ((t * speed + offset * 900) % (HEIGHT + 80))
            wobble = math.sin(t * 3 + offset * 9) * 8
            pygame.draw.circle(surface, (224, 242, 254), (int(x + wobble), int(y)), int(size), 2)
        self.land(surface, t)


# ------------------------------------------------------------------ 2 → 3: gelo
class Ice(Journey):
    """Mar → Montanhas: bolhas sobem, o mar congela, nevasca com aurora e o gelo estilhaça."""

    sounds = ((0.4, "whoosh"), (2.2, "fuse"), (ESCAPE - 0.2, "whoosh"), (REVEAL + 0.35, "shatter"))
    puff = (224, 242, 254)

    def __init__(self, scene):
        super().__init__(scene)
        rng = self.rng
        self.bubbles = [(rng.uniform(0, WIDTH), rng.random(), rng.uniform(90, 200), rng.uniform(3, 10))
                        for _ in range(self.count(30))]
        self.frost = []
        seeds = 6 if self.light else 12
        for index in range(seeds):
            edge = index % 4
            along = (index // 4 + 0.5) / max(1, math.ceil(seeds / 4)) + rng.uniform(-0.08, 0.08)
            if edge == 0:
                start, angle = (along * WIDTH, -4), math.pi / 2
            elif edge == 1:
                start, angle = (WIDTH + 4, along * HEIGHT), math.pi
            elif edge == 2:
                start, angle = (along * WIDTH, HEIGHT + 4), -math.pi / 2
            else:
                start, angle = (-4, along * HEIGHT), 0.0
            self._branch(start, angle + rng.uniform(-0.3, 0.3), rng.uniform(150, 230), 0, rng.uniform(0, 0.25),
                         2 if self.light else 3)
        self.flakes = [(rng.uniform(0, math.tau), rng.random(), rng.uniform(0.7, 1.4)) for _ in range(self.count(80))]
        self.snow = [(rng.uniform(0, WIDTH), rng.random(), rng.uniform(40, 90), rng.uniform(2, 5))
                     for _ in range(self.count(36))]
        self.shards = self._shards(rng)
        self.ray: pygame.Surface | None = None

    def _branch(self, start, angle, length, depth, birth, max_depth) -> None:
        end = (start[0] + math.cos(angle) * length, start[1] + math.sin(angle) * length)
        self.frost.append((start, end, depth, birth))
        if depth >= max_depth:
            return
        grow = birth + 0.22
        for turn in (-0.7, 0.0, 0.7) if depth < 1 else (-0.75, 0.75):
            mid = (lerp(start[0], end[0], 0.55 if turn else 1.0), lerp(start[1], end[1], 0.55 if turn else 1.0))
            self._branch(mid, angle + turn + self.rng.uniform(-0.15, 0.15), length * (0.55 if turn else 0.7),
                         depth + 1, grow, max_depth)

    def _shards(self, rng):
        cols, rows = (5, 3) if self.light else (8, 5)
        grid = []
        for row in range(rows + 1):
            line = []
            for col in range(cols + 1):
                x = col * WIDTH / cols
                y = row * HEIGHT / rows
                if 0 < col < cols:
                    x += rng.uniform(-0.3, 0.3) * WIDTH / cols
                if 0 < row < rows:
                    y += rng.uniform(-0.3, 0.3) * HEIGHT / rows
                line.append((x, y))
            grid.append(line)
        shards = []
        for row in range(rows):
            for col in range(cols):
                a, b = grid[row][col], grid[row][col + 1]
                c, d = grid[row + 1][col + 1], grid[row + 1][col]
                for tri in ((a, b, c), (a, c, d)) if (row + col) % 2 else ((a, b, d), (b, c, d)):
                    cx = sum(p[0] for p in tri) / 3
                    cy = sum(p[1] for p in tri) / 3
                    away = math.atan2(cy - CENTER[1], cx - CENTER[0])
                    dist = math.hypot(cx - CENTER[0], cy - CENTER[1]) / 740
                    shards.append({
                        "pts": [(p[0] - cx, p[1] - cy) for p in tri], "c": (cx, cy), "delay": dist * 0.45,
                        "v": (math.cos(away) * rng.uniform(160, 420), math.sin(away) * rng.uniform(100, 300) - 160),
                        "spin": rng.uniform(-5, 5),
                        "fill": mix((186, 230, 253), WHITE, rng.uniform(0.2, 0.7)),
                    })
        return shards

    def bubble(self, surface, x, y, radius, t) -> None:
        wob = math.sin(t * 7) * 0.06
        rect = pygame.Rect(0, 0, int(radius * 2 * (1 + wob)), int(radius * 2 * (1 - wob)))
        rect.center = (int(x), int(y))
        pygame.draw.ellipse(surface, (186, 230, 253), rect, 5)
        pygame.draw.ellipse(surface, WHITE, rect.inflate(-10, -10), 2)
        pygame.draw.arc(surface, WHITE, rect.inflate(-radius * 0.5, -radius * 0.5), 1.9, 2.9, 6)
        pygame.draw.circle(surface, WHITE, (int(x + radius * 0.45), int(y - radius * 0.5)), max(3, int(radius * 0.08)))

    def shafts(self, surface, t) -> None:
        """Raios de sol entrando na água (um desenho só, reaproveitado)."""
        if self.ray is None:
            self.ray = pygame.Surface((200, HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(self.ray, (224, 242, 254, 46), [(0, 0), (80, 0), (200, HEIGHT), (70, HEIGHT)])
        for index in range(2 if self.light else 4):
            x = 120 + index * 290 + math.sin(t * 0.8 + index) * 40
            surface.blit(self.ray, (int(x), 0))

    def escape(self, surface, t) -> None:
        self.shafts(surface, t)
        for x, offset, speed, size in self.bubbles:
            y = HEIGHT + 20 - ((t * speed + offset * 800) % (HEIGHT + 60))
            pygame.draw.circle(surface, (224, 242, 254), (int(x + math.sin(t * 2 + offset * 7) * 6), int(y)), int(size), 2)
        # Papaletras sobe numa bolha gigante
        rise = ease_in((t - 0.3) / 2.1)
        py = lerp(560, -260, rise)
        px = 900 + math.sin(t * 2) * 30
        if py > -240:
            self.papa(surface, px, py + 10, 220, math.sin(t * 3) * 8, frame="papa_taunt")
            self.bubble(surface, px, py, 160, t)
        # Léo vai atrás na bolha dele
        chase = ease_in((t - 1.0) / 1.9)
        ly = lerp(820, -200, chase)
        lx = 420 + math.sin(t * 2.4) * 26
        if t > 0.9 and ly > -180:
            self.leo(surface, lx, ly, 150, math.sin(t * 3.4) * 10)
            self.bubble(surface, lx, ly, 112, t + 1)
        # o mar congela: cristais crescem das bordas
        freeze = (t - 2.0) / 1.0
        if freeze > 0:
            for start, end, depth, birth in self.frost:
                grow = clamp((freeze - birth) / 0.35)
                if grow <= 0:
                    continue
                tip = (lerp(start[0], end[0], grow), lerp(start[1], end[1], grow))
                width = max(1, 5 - depth)
                pygame.draw.line(surface, (224, 242, 254), start, tip, width + 2)
                pygame.draw.line(surface, WHITE, start, tip, width)
            wash(surface, (224, 242, 254), smooth(freeze) * 240)

    def travel(self, surface, t) -> None:
        fallback(surface, (8, 14, 40), (30, 58, 110))
        step = 128 if self.light else 64
        for band, color in enumerate(((74, 222, 128), (45, 212, 191), (167, 139, 250))):
            points = [(x, 120 + band * 46 + math.sin(x * 0.006 + t * 1.8 + band * 1.7) * 46)
                      for x in range(-step, WIDTH + step, step)]
            pygame.draw.lines(surface, mix(color, (8, 14, 40), 0.45), False, points, 26 if not self.light else 16)
            pygame.draw.lines(surface, color, False, points, 6)
        for angle, offset, speed in self.flakes:
            z = (t * 0.85 * speed + offset) % 1.0
            r = 30 + z ** 2.2 * 900
            length = z * z * 46
            dx, dy = math.cos(angle), math.sin(angle)
            x, y = CENTER[0] + dx * r, CENTER[1] + dy * r
            width = max(1, int(1 + z * 5))
            pygame.draw.line(surface, WHITE, (x - dx * length, y - dy * length), (x, y), width)
            if z > 0.7 and not self.light:
                pygame.draw.circle(surface, WHITE, (int(x), int(y)), width + 1)
        glow(surface, CENTER, 150, (120, 200, 255), 0.5)
        self.traveler(surface, t, CENTER[0] + math.sin(t * 2) * 40, CENTER[1] + math.sin(t * 4) * 14,
                      150 + t * 30, math.sin(t * 2.6) * 12)

    def reveal(self, surface, t) -> None:
        crack = clamp(t / 0.35)
        for shard in self.shards:
            local = t - 0.35 - shard["delay"]
            cx, cy = shard["c"]
            angle = 0.0
            if local > 0:
                cx += shard["v"][0] * local
                cy += shard["v"][1] * local + 1300 * local * local
                angle = shard["spin"] * local
                if cy > HEIGHT + 200 or cx < -200 or cx > WIDTH + 200:
                    continue
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            points = [(cx + x * cos_a - y * sin_a, cy + x * sin_a + y * cos_a) for x, y in shard["pts"]]
            pygame.draw.polygon(surface, shard["fill"], points)
            if local > 0 or shard["delay"] < crack * 0.5:
                pygame.draw.polygon(surface, WHITE, points, 2)
        if t < 0.5:
            glow(surface, CENTER, 220, (200, 240, 255), 1 - t / 0.5)
        for x, offset, speed, size in self.snow:
            y = (t * speed + offset * HEIGHT) % (HEIGHT + 20) - 10
            pygame.draw.circle(surface, WHITE, (int(x + math.sin(t + offset * 6) * 14), int(y)), int(size))
        self.land(surface, t)


# ------------------------------------------------------------------ 3 → 4: areia
class Sand(Journey):
    """Montanhas → Deserto: trenós na avalanche, a neve vira areia num tornado e a cortina voa."""

    sounds = ((0.1, "whoosh"), (1.7, "rumble"), (ESCAPE + 0.2, "whoosh"))
    puff = (250, 204, 21)

    def __init__(self, scene):
        super().__init__(scene)
        rng = self.rng
        self.puffs = [(rng.uniform(-0.2, 1.0), rng.uniform(0, HEIGHT), rng.uniform(70, 140), rng.uniform(0.85, 1.0))
                      for _ in range(self.count(26))]
        self.grains = [(rng.uniform(0, HEIGHT), rng.random(), rng.uniform(500, 1100), rng.uniform(14, 60))
                       for _ in range(self.count(70))]
        self.debris = [(rng.uniform(0, math.tau), rng.uniform(0.1, 0.95), rng.uniform(2, 5)) for _ in range(self.count(26))]
        self.dust = [(rng.uniform(0, HEIGHT), rng.random(), rng.uniform(2, 5)) for _ in range(self.count(40))]

    @staticmethod
    def slope(x: float) -> float:
        return 430 + x / WIDTH * 200

    def sled(self, surface, x, rider, height, t, leo=False) -> None:
        y = self.slope(x)
        tilt = -math.degrees(math.atan2(200, WIDTH))
        for k in range(9 if not self.light else 5):
            back = x - 40 - k * 34
            puff = max(3, 26 - k * 2.6)
            pygame.draw.circle(surface, (241, 245, 249), (int(back), int(self.slope(back) - 18 - k * 5 - math.sin(t * 20 + k) * 4)),
                               int(puff))
        if leo:
            self.leo(surface, x, y - height * 0.45, height, tilt)
        else:
            self.papa(surface, x, y - height * 0.42, height, tilt)
        def on_slope(u, h):
            return (x + u, self.slope(x + u) - h)

        body = [on_slope(-80, 12), on_slope(70, 12), on_slope(96, 32), on_slope(84, -4), on_slope(-80, -4)]
        pygame.draw.polygon(surface, (185, 28, 28), body)
        pygame.draw.polygon(surface, (69, 26, 3), body, 3)
        pygame.draw.lines(surface, (69, 26, 3), False, [on_slope(-88, -12), on_slope(90, -12), on_slope(108, 12)], 5)

    def escape(self, surface, t) -> None:
        pygame.draw.polygon(surface, (241, 245, 249), [(0, self.slope(0)), (WIDTH, self.slope(WIDTH)), (WIDTH, HEIGHT), (0, HEIGHT)])
        pygame.draw.line(surface, (186, 230, 253), (0, self.slope(0)), (WIDTH, self.slope(WIDTH)), 6)
        ride = smooth(t / 1.7)
        if ride < 1:
            self.sled(surface, lerp(-160, WIDTH + 200, ride), None, 210, t)
        chase = smooth((t - 0.8) / 1.8)
        if 0 < chase < 1:
            self.sled(surface, lerp(-160, WIDTH + 200, chase), None, 160, t, leo=True)
        # a avalanche vem e vira tempestade de areia
        wave = (t - 1.6) / 1.6
        if wave > 0:
            front = lerp(-500, WIDTH + 400, ease_in(wave) * 0.6 + wave * 0.4)
            heat = smooth((t - 2.4) / 0.8)
            for offset, y, radius, shade in self.puffs:
                x = front - offset * 700 + math.sin(t * 3 + y) * 20
                color = mix(tuple(int(c * shade) for c in (248, 250, 252)), (234, 179, 8), heat * 0.8)
                pygame.draw.circle(surface, color, (int(x), int(y)), int(radius))
            for y, offset, speed, length in self.grains[: len(self.grains) // 2]:
                x = (offset * WIDTH + t * speed) % (WIDTH + 100) - 50
                pygame.draw.line(surface, mix(WHITE, (217, 119, 6), heat), (x, y), (x + length, y + 4), 2)
            wash(surface, mix((248, 250, 252), (251, 191, 36), heat), smooth((t - 2.6) / 0.6) * 255)

    def funnel(self, t):
        rings = 9 if self.light else 16
        out = []
        for k in range(rings):
            f = k / (rings - 1)
            y = lerp(650, 70, f)
            width = lerp(70, 560, f ** 1.3)
            x = CENTER[0] + math.sin(t * 3.2 + f * 4) * 46 * f
            out.append((x, y, width, f))
        return out

    def travel(self, surface, t) -> None:
        fallback(surface, (194, 65, 12), (253, 224, 71))
        sand = clamp(t / 0.6)
        for y, offset, speed, length in self.grains:
            x = (offset * WIDTH + t * speed) % (WIDTH + 100) - 50
            pygame.draw.line(surface, mix(WHITE, (180, 83, 9), sand), (x, y), (x + length, y + 3), 2)
        rings = self.funnel(t)
        angle = t * 3.1
        lx = CENTER[0] + math.cos(angle) * 330
        ly = 420 - t * 70 + math.sin(angle) * 50
        behind = math.sin(angle) < 0
        size = 150 * (1 + math.sin(angle) * 0.15)
        if behind:
            self.traveler(surface, t, lx, ly, size * 0.9, math.degrees(angle) * 0.4)
        for x, y, width, f in reversed(rings):
            rect = pygame.Rect(0, 0, int(width), int(max(width * 0.26, 640 / len(rings) * 1.5)))
            rect.center = (int(x), int(y))
            pygame.draw.ellipse(surface, mix((180, 83, 9), (253, 186, 116), 0.3 + 0.5 * f), rect)
            stripe = rect.inflate(-int(width * 0.2), -int(width * 0.08))
            pygame.draw.arc(surface, (254, 215, 170), stripe, 3.4 + t * 4 % math.tau, 5.2 + t * 4 % math.tau, 3)
        for a, f, size_d in self.debris:
            x, y, width, _ = rings[min(len(rings) - 1, int(f * (len(rings) - 1)))]
            spin = a + t * (5 - f * 2)
            pygame.draw.circle(surface, (120, 53, 15), (int(x + math.cos(spin) * width * 0.55), int(y + math.sin(spin) * 18)),
                               int(size_d))
        if not behind:
            self.traveler(surface, t, lx, ly, size, math.degrees(angle) * 0.4)

    def reveal(self, surface, t) -> None:
        sun = ease_out((t - 0.4) / 1.2)
        if sun > 0:
            sx, sy = 1080, int(150 + (1 - sun) * 140)
            glow(surface, (sx, sy), 240, (255, 170, 40), sun)
            rays = 8 if self.light else 14
            for index in range(rays):
                angle = t * 0.5 + index * math.tau / rays
                half = math.pi / rays * 0.45
                reach = 150 + math.sin(t * 3 + index) * 14
                pygame.draw.polygon(surface, (253, 224, 71), [
                    (sx + math.cos(angle - half) * 70, sy + math.sin(angle - half) * 70),
                    (sx + math.cos(angle) * reach * sun, sy + math.sin(angle) * reach * sun),
                    (sx + math.cos(angle + half) * 70, sy + math.sin(angle + half) * 70)])
            pygame.draw.circle(surface, (253, 186, 116), (sx, sy), int(66 * sun))
            pygame.draw.circle(surface, (254, 249, 195), (sx, sy), int(50 * sun))
        edge = lerp(-120, WIDTH + 200, ease_in(t / 1.4) * 0.5 + clamp(t / 1.4) * 0.5)
        if edge < WIDTH + 150:
            step = 48 if self.light else 24
            points = [(WIDTH + 10, -10)]
            for y in range(-10, HEIGHT + step, step):
                points.append((edge + math.sin(y * 0.025 + t * 7) * 34 + math.sin(y * 0.07) * 14, y))
            points.append((WIDTH + 10, HEIGHT + 10))
            pygame.draw.polygon(surface, (217, 140, 50), points)
            pygame.draw.lines(surface, (253, 224, 71), False, points[1:-1], 4)
        for y, offset, size in self.dust:
            phase = (t * 1.6 + offset) % 1.0
            x = edge - 30 - phase * 300
            if t < 1.8 and -20 < x < WIDTH:
                pygame.draw.circle(surface, (251, 191, 36), (int(x), int(y - phase * 60)), int(size * (1 - phase) + 1))
        self.land(surface, t)


# ------------------------------------------------------------------ 4 → 5: foguete
class Rocket(Journey):
    """Deserto → Espaço: contagem regressiva, decolagem, hiperespaço e saída de dobra."""

    sounds = ((1.55, "jump"), (1.85, "drum"), (2.1, "drum"), (2.35, "drum"), (2.55, "rumble"),
              (ESCAPE + 0.1, "whoosh"), (REVEAL, "fuse"))
    land_time = 1.4
    land_after = 1.0
    puff = (196, 181, 253)
    PAD = (930, 640)

    def __init__(self, scene):
        super().__init__(scene)
        rng = self.rng
        self.smoke = [(rng.choice((-1, 1)) * rng.uniform(0.3, 1.0), rng.uniform(0, 0.4), rng.uniform(40, 95),
                       rng.uniform(0.75, 1.0)) for _ in range(self.count(20))]
        self.stars = [(rng.uniform(0, math.tau), rng.random(), rng.uniform(0.6, 1.4), rng.random())
                      for _ in range(self.count(100))]
        self.twinkle = [(rng.uniform(40, WIDTH - 40), rng.uniform(30, 420), rng.random()) for _ in range(self.count(18))]
        self.body = self._body()

    def _body(self) -> pygame.Surface:
        sheet = pygame.Surface((180, 330), pygame.SRCALPHA)
        cx = 90
        pygame.draw.polygon(sheet, (220, 38, 38), [(cx - 52, 250), (cx - 88, 318), (cx - 40, 300)])
        pygame.draw.polygon(sheet, (220, 38, 38), [(cx + 52, 250), (cx + 88, 318), (cx + 40, 300)])
        pygame.draw.ellipse(sheet, (226, 232, 240), pygame.Rect(cx - 54, 40, 108, 280))
        pygame.draw.ellipse(sheet, (148, 163, 184), pygame.Rect(cx - 54, 40, 108, 280), 4)
        pygame.draw.polygon(sheet, (239, 68, 68), [(cx, 0), (cx - 44, 92), (cx + 44, 92)])
        pygame.draw.ellipse(sheet, (239, 68, 68), pygame.Rect(cx - 46, 70, 92, 40))
        pygame.draw.rect(sheet, (37, 99, 235), pygame.Rect(cx - 54, 232, 108, 18))
        pygame.draw.rect(sheet, (71, 85, 105), pygame.Rect(cx - 30, 300, 60, 26), border_radius=6)
        return sheet

    WINDOW = pygame.Rect(0, 0, 70, 70)

    def rocket(self, surface, x, bottom, t, flame=1.0, leo=True) -> None:
        rect = self.body.get_rect(midbottom=(int(x), int(bottom)))
        if flame > 0:
            reach = (70 + abs(math.sin(t * 31)) * 50) * flame
            base = rect.bottom - 6
            pygame.draw.polygon(surface, (249, 115, 22), [(x - 30, base), (x + 30, base), (x, base + reach)])
            pygame.draw.polygon(surface, (253, 224, 71), [(x - 16, base), (x + 16, base), (x, base + reach * 0.6)])
        surface.blit(self.body, rect)
        window = self.WINDOW.copy()
        window.center = (int(x), rect.y + 160)
        pygame.draw.rect(surface, (30, 64, 175), window, border_radius=20)
        if leo:
            previous = surface.get_clip()
            surface.set_clip(window.inflate(-8, -8))
            self.leo(surface, window.centerx, window.centery + 26, 96, 0, self.origin, "stand")
            surface.set_clip(previous)
        pygame.draw.rect(surface, (203, 213, 225), window, 6, border_radius=20)
        pygame.draw.arc(surface, WHITE, window.inflate(-20, -20), 1.8, 2.8, 3)

    def escape(self, surface, t) -> None:
        # Papaletras foge voando com o propulsor
        fly = ease_in(t / 1.4)
        if fly < 1:
            px, py = 360 - t * 90, lerp(480, -320, fly)
            for k in range(3):
                pygame.draw.circle(surface, (251, 146, 60), (int(px + 40), int(py + 130 + k * 22)),
                                   max(3, int(16 - k * 4 + math.sin(t * 40 + k) * 3)))
            self.papa(surface, px, py, 230, -10 + math.sin(t * 6) * 6)
        shake = 0
        if 2.5 <= t:
            shake = math.sin(t * 70) * 5 * (1 - clamp((t - 2.9) / 0.4))
        lift = ease_in((t - 2.7) / 0.55)
        bottom = self.PAD[1] - lift * 1100
        boarded = t >= 1.8
        # fumaça da decolagem
        if t > 2.5:
            for side, delay, size, shade in self.smoke:
                age = t - 2.5 - delay
                if age <= 0:
                    continue
                grow = ease_out(age / 0.9)
                x = self.PAD[0] + side * grow * 340
                y = self.PAD[1] - 10 - grow * 60 * abs(side) - age * 30
                color = tuple(int(c * shade) for c in (241, 245, 249))
                pygame.draw.circle(surface, color, (int(x + shake), int(y)), int(size * (0.4 + grow)))
        self.rocket(surface, self.PAD[0] + shake, bottom, t, flame=clamp((t - 2.45) / 0.2), leo=boarded)
        # Léo corre e pula para dentro do foguete
        if 0.5 <= t < 1.55:
            run = ease_out((t - 0.5) / 1.05)
            draw_hero(surface, lerp(-80, 760, run), FEET - 40 * 1.5, self.app.tick, scale=1.5, facing=1,
                      moving=run < 0.98, world=self.origin, running=True)
        elif 1.55 <= t < 1.85:
            p = (t - 1.55) / 0.3
            x = lerp(760, self.PAD[0], p)
            y = lerp(FEET - 95, self.PAD[1] - 170, p) - math.sin(p * math.pi) * 140
            self.leo(surface, x, y, 190 * (1 - p * 0.5), p * 300)
        # contagem regressiva
        for start, label in ((1.85, "3"), (2.1, "2"), (2.35, "1")):
            age = t - start
            if 0 <= age < 0.25:
                size = (132, 120, 108, 100)[min(3, int(age / 0.0625))]
                text(surface, self.app.fonts, label, size, (640, 200), (254, 240, 138), INK, "center")
        if 2.6 <= t < 2.9:
            size = 96 if t < 2.75 else 88
            text(surface, self.app.fonts, "DECOLAR!", size, (640, 200), WHITE, INK, "center")
        wash(surface, (6, 6, 24), smooth((t - 2.85) / 0.35) * 255)

    def travel(self, surface, t) -> None:
        surface.fill((6, 6, 24))
        glow(surface, CENTER, 300, (120, 50, 200), 0.6)
        speed = 0.6 + t * 0.9
        for angle, offset, rate, tone in self.stars:
            z = (t * rate * speed * 0.6 + offset) % 1.0
            r = 20 + z ** 2 * 900
            length = z * z * 180 * (0.3 + t * 0.5)
            dx, dy = math.cos(angle), math.sin(angle)
            color = mix(WHITE, (168, 85, 247) if tone < 0.5 else (56, 189, 248), 0.4 * (1 - z))
            pygame.draw.line(surface, color, (CENTER[0] + dx * max(10, r - length), CENTER[1] + dy * max(10, r - length)),
                             (CENTER[0] + dx * r, CENTER[1] + dy * r), max(1, int(z * 4)))
        planet = (t - 1.2) / 0.7
        if planet > 0:
            radius = int(20 + ease_in(planet) * 520)
            pygame.draw.circle(surface, (124, 58, 237), CENTER, radius)
            pygame.draw.circle(surface, (167, 139, 250), (CENTER[0] - radius // 4, CENTER[1] - radius // 4), int(radius * 0.7))
            ring = pygame.Rect(0, 0, radius * 3, radius // 2)
            ring.center = CENTER
            pygame.draw.ellipse(surface, (251, 191, 36), ring, max(2, radius // 18))
        wob = math.sin(t * 7) * 6
        self.rocket(surface, CENTER[0] + wob, CENTER[1] + 170 - t * 40, t + 3, flame=1.0)
        wash(surface, WHITE, smooth((t - 1.72) / 0.18) * 255)

    def reveal(self, surface, t) -> None:
        if t < 1.0:
            ring = ease_out(t / 1.0)
            pygame.draw.circle(surface, (216, 180, 254), CENTER, int(40 + ring * 900), max(2, int(14 * (1 - ring))))
        for x, y, phase in self.twinkle:
            size = 6 + math.sin(t * 5 + phase * 9) * 5
            if size > 2:
                pygame.draw.polygon(surface, (254, 249, 195), star_points(x, y, size, t))
        # o foguete passa e solta o Léo com a roupa espacial
        fly = (t - 0.2) / 1.6
        if 0 < fly < 1:
            x = lerp(-140, WIDTH + 160, fly)
            y = lerp(560, 120, fly) + 330
            self.rocket(surface, x, y, t, flame=1.0, leo=fly < 0.45)
        pop = t - 0.95
        if 0 <= pop < 0.6:
            self.poof(surface, WIDTH // 2, 120, pop)
        wash(surface, WHITE, (1 - clamp(t / 0.4)) * 255)
        self.land(surface, t)

    def land_frame(self) -> str:
        return "stand"


JOURNEYS = {1: Vortex, 2: Ice, 3: Sand, 4: Rocket}


# ------------------------------------------------------------------ cena
class PortalCutscene:
    """Fuga do Papaletras, viagem temática e chegada ao próximo mundo."""

    LENGTH = LENGTH

    def __init__(self, app, origin: int, target: int, on_done):
        self.app = app
        self.origin = origin
        self.target = target
        self.on_done = on_done
        self.time = 0.0
        self.done = False
        self.spoken = False
        self.light = is_constrained()
        self.sprites = Sprites(self.light)
        self.backdrop = Backdrop(f"bg_{origin}_10", darken=20, pan=False)
        self.arrival = Backdrop(f"map_{target}", darken=10, pan=False)
        self.journey = JOURNEYS.get(origin, Vortex)(self)
        self.fired: set[int] = set()
        self.events = sorted(((0.0, "transition"), (ESCAPE + SWAP, "sparkle"), (REVEAL + 0.05, "unlock"),
                              *self.journey.sounds))

    def on_enter(self):
        self.app.audio.play_music("story")
        # decodificar o mapa no quadro da revelação trava a TV Box: carrega agora
        load(f"map_{self.target}", (WIDTH, HEIGHT))
        for world in (self.origin, self.target):
            for frame in ("jump", "stand"):
                self.sprites.get(f"leo_w{world}_{frame}", 190)

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.time += dt
        for index, (when, name) in enumerate(self.events):
            if index not in self.fired and self.time >= when:
                self.fired.add(index)
                if self.time - when < 0.3:
                    self.app.audio.play_sfx(name)
        if self.time > REVEAL + 1.6 and not self.spoken:
            self.spoken = True
            self.app.speak(WORLDS[self.target]["name"] + ".", "narradora")
        if (inp.confirm or inp.click or inp.back) and self.time > 1.0:
            self.time = LENGTH
        if self.time >= LENGTH and not self.done:
            self.done = True
            self.on_done()

    def draw(self, surface):
        t = self.time
        if t < ESCAPE:
            self.backdrop.draw(surface)
            self.journey.escape(surface, t)
        elif t < REVEAL:
            self.journey.travel(surface, t - ESCAPE)
        else:
            self.arrival.draw(surface)
            self.journey.reveal(surface, t - REVEAL)
            self._card(surface, t - REVEAL - 1.6)

    def _card(self, surface, age) -> None:
        if age <= 0:
            return
        info = WORLDS[self.target]
        color = info["color"]
        slide = ease_out(age / 0.55)
        band = pygame.Rect(0, 0, 760, 118)
        band.center = (int(lerp(-420, WIDTH // 2, slide)), 140)
        pygame.draw.rect(surface, mix(color, INK, 0.6), band.move(0, 6), border_radius=30)
        pygame.draw.rect(surface, mix(color, INK, 0.25), band, border_radius=30)
        pygame.draw.rect(surface, WHITE, band, 4, border_radius=30)
        if slide > 0.5:
            text(surface, self.app.fonts, f"MUNDO {self.target}", 22, (band.centerx, band.y + 24), (254, 240, 138),
                 None, "center")
            text(surface, self.app.fonts, info["name"], 46, (band.centerx, band.y + 72), WHITE, INK, "center")
        shine = (age - 0.5) / 0.6
        if 0 < shine < 1:
            x = band.x + shine * band.w
            pygame.draw.line(surface, WHITE, (x, band.y + 6), (x - 30, band.bottom - 6), 6)
