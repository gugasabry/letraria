"""Mecânicas das fases, iguais nos cinco mundos.

Cada mecânica recebe o desafio já sorteado (data/worlds.py) e só cuida de
jogo e desenho. O Léo anda com a física do mundo (HeroMotion).
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import pygame

from config import is_constrained
from data import speech as S
from data.pedagogical_db import WORD_BY_ID
from data.worlds import WORLDS
from graphics.art import load
from graphics.icons import blit_icon
from graphics.leo_rig import LeoRig
from graphics.look import (
    GOLD,
    INK,
    WHITE,
    HeroMotion,
    dashed_line,
    draw_bubble,
    draw_golden_arrow,
    draw_hero,
    draw_mouth_widget,
    draw_token,
    mix,
    overlay,
    round_box,
    text,
)
from scenes.phases.base import draw_speaker
from ui.widgets import CardPicker

FIELD = pygame.Rect(70, 170, 1140, 430)
TINT = {1: (22, 101, 52), 2: (12, 74, 110), 3: (30, 58, 138), 4: (146, 64, 14), 5: (76, 29, 149)}
_TRAIN_SPRITES: dict[str, pygame.Surface | None] = {}
_STILL = SimpleNamespace(held_x=0.0, held_y=0.0, click=False, mouse=(0, 0))


def _train_sprite(name: str, size: tuple[int, int]) -> pygame.Surface | None:
    """Encaixa o desenho na caixa sem distorcer. Fica em cache, então o
    smoothscale (sem serrilhado na TV grande) só custa uma vez, mesmo na TV Box."""
    key = f"{name}:{size[0]}x{size[1]}"
    if key not in _TRAIN_SPRITES:
        source = load(name)
        if source is None:
            _TRAIN_SPRITES[key] = None
        else:
            source = source.subsurface(source.get_bounding_rect(min_alpha=24))
            factor = min(size[0] / source.get_width(), size[1] / source.get_height())
            fitted = (max(1, round(source.get_width() * factor)), max(1, round(source.get_height() * factor)))
            _TRAIN_SPRITES[key] = pygame.transform.smoothscale(source, fitted)
    return _TRAIN_SPRITES[key]


def fit_size(fonts, label: str, width: int, start: int, minimum: int = 16) -> int:
    size = start
    while size > minimum and fonts.get(size).size(label)[0] > width:
        size -= 2
    return size


class Mechanic:
    def __init__(self, scene):
        self.scene = scene
        self.app = scene.app
        self.c = scene.challenge
        self.world = scene.world
        self.color = WORLDS[self.world]["color"]
        self.rig = LeoRig(self.world)
        self.running = False

    # roleta ou janela aberta: a Bola fecha em vez de pedir dica
    modal = False

    @property
    def tick(self) -> float:
        return self.app.tick

    def wave(self) -> None:
        """Gracinha do Léo (coração, risadinha, pirueta...)."""
        name = self.rig.emote()
        if name in ("cambalhota", "mortal", "rodopio"):
            self.app.audio.play_sfx("jump")
        elif name in ("beijo", "coracao"):
            self.app.audio.play_sfx("pop")

    def drive(self, dt, inp) -> None:
        """Andar livre: Quadrado (Z ou Shift) corre, X também faz gracinha. No ar, o Léo não anda."""
        self.running = bool(inp.run)
        if inp.confirm:
            self.wave()
        self.motion.update(dt, _STILL if self.rig.busy else inp, run=self.running)
        shift = self.rig.take_shift()
        if shift:
            bounds = self.motion.bounds
            self.motion.place(min(bounds.right, max(bounds.left, self.motion.x + shift)), self.motion.y)

    def unit_speech(self, key: str) -> str:
        if self.world == 5:
            return S.tile(key)
        if key in WORD_BY_ID:
            return S.word(WORD_BY_ID[key])
        if len(key) == 1:
            return S.letter(key)
        return S.syllable(key)

    def panel(self, surface, rect, border=None, radius=22):
        round_box(surface, rect, (255, 255, 255), border or self.color, radius, 4)

    def picture_card(self, surface, icon, rect):
        if not icon:
            return
        self.panel(surface, rect)
        blit_icon(surface, icon, rect.inflate(-24, -24))

    def hero(self, surface, x, y, scale=1.1, facing=1, moving=False):
        draw_hero(surface, x, y, self.tick, scale=scale, facing=facing, moving=moving,
                  support=self.scene.show_answer_hint(), world=self.world, rig=self.rig, running=self.running)

    def ambient(self, dt, inp):
        pass

    def play(self, dt, inp):
        raise NotImplementedError

    def draw(self, surface):
        raise NotImplementedError

    def solve(self):
        self.scene.succeed()


# =================================================================== 1 — cestas
class CarryMechanic(Mechanic):
    def __init__(self, scene):
        super().__init__(scene)
        self.motion = HeroMotion(self.world, 640, 470, pygame.Rect(60, 170, 1160, 420))
        self.carry = None
        self.baskets = self._baskets()
        orbs = self.c["orbs"]
        span = 900 / max(1, len(orbs) - 1)
        self.orbs = []
        for index, orb in enumerate(orbs):
            self.orbs.append({
                "key": orb["key"], "label": orb["label"],
                "home": (190 + index * span if len(orbs) > 1 else 640, 300 + (index % 2) * 40),
                "shift": index * 1.3,
            })
        for orb in self.orbs:
            orb["x"], orb["base"] = orb["home"]

    def _baskets(self):
        items = self.c["baskets"]
        if len(items) == 1:
            return [(items[0], pygame.Rect(200, 578, 880, 120))]
        width = min(220, (1160 - 20 * (len(items) - 1)) // len(items))
        total = len(items) * width + (len(items) - 1) * 20
        x = (1280 - total) // 2
        return [(item, pygame.Rect(x + index * (width + 20), 590, width, 110)) for index, item in enumerate(items)]

    def _y(self, orb):
        return orb["base"] + math.sin(self.tick * 2 + orb["shift"]) * 14

    def ambient(self, dt, inp):
        self.drive(dt, inp)

    def play(self, dt, inp):
        self.drive(dt, inp)
        if self.carry is None:
            self._try_pickup(reach=46 if not inp.confirm else 70)
        else:
            self._try_drop()

    def _try_pickup(self, reach):
        for orb in self.orbs:
            if math.hypot(orb["x"] - self.motion.x, self._y(orb) - self.motion.y) < reach:
                self._pick(orb)
                return

    def _pick(self, orb):
        self.carry = orb
        self.orbs.remove(orb)
        self.app.audio.play_sfx("collect")
        self.app.speak(self.unit_speech(orb["key"]))

    def _try_drop(self):
        body = pygame.Rect(0, 0, 70, 70)
        body.center = (int(self.motion.x), int(self.motion.y + 40))
        for item, rect in self.baskets:
            if body.colliderect(rect.inflate(-10, -6)):
                orb, self.carry = self.carry, None
                if item["key"] == self.c["target"] and orb["key"] == self.c["answer"]:
                    self.scene.succeed()
                else:
                    orb["x"], orb["base"] = orb["home"]
                    self.orbs.append(orb)
                    self.motion.place(self.motion.x, 470)
                    self.scene.miss()
                return

    def draw(self, surface):
        fonts = self.app.fonts
        sentence = self.c.get("sentence")
        if self.c.get("picture"):
            self.picture_card(surface, self.c["picture"], pygame.Rect(30, 96, 170, 150))
        hint = self.c["answer"] if self.scene.show_answer_hint() else None
        for item, rect in self.baskets:
            target = item["key"] == self.c["target"]
            glow = hint and target
            fill = mix(self.color, INK, 0.25)
            pulse = rect.inflate(8, 8) if (glow or (self.carry and target and self.scene.show_hint_arrow())) else rect
            round_box(surface, pulse, fill, GOLD if glow else WHITE, 22, 5 if glow else 3)
            if item.get("icon"):
                blit_icon(surface, item["icon"], rect.inflate(-rect.w * 0.35, -20))
            elif sentence:
                lines = fonts.wrap(item["label"], 30, rect.w - 40)
                for number, line in enumerate(lines[:2]):
                    text(surface, fonts, line, 30, (rect.centerx, rect.y + 18 + number * 40), WHITE, INK, "midtop")
            else:
                size = fit_size(fonts, item["label"], rect.w - 20, 44)
                text(surface, fonts, item["label"], size, rect.center, WHITE, INK, "center")
        for orb in self.orbs:
            y = self._y(orb)
            lit = orb["key"] == hint
            draw_token(surface, fonts, orb["x"], y, orb["label"], lit, self.tick, 40, self.world)
            if lit and self.scene.show_hint_arrow():
                draw_golden_arrow(surface, orb["x"], y - 10, self.tick)
        if self.carry and self.scene.show_hint_arrow():
            rect = next(rect for item, rect in self.baskets if item["key"] == self.c["target"])
            dashed_line(surface, (254, 240, 138), (self.motion.x, self.motion.y + 20), (rect.centerx, rect.y + 6), 6, 14, 10)
        self.hero(surface, self.motion.x, self.motion.y + 30, 1.1, self.motion.facing, self.motion.moving)
        if self.carry:
            draw_token(surface, fonts, self.motion.x, self.motion.y - 70, self.carry["label"], False, self.tick, 32, self.world)


# =================================================================== 2 — bolhas
class BubblesMechanic(Mechanic):
    def __init__(self, scene):
        super().__init__(scene)
        self.motion = HeroMotion(self.world, 760, 560, pygame.Rect(340, 170, 870, 450))
        cards = self.c["cards"]
        self.bubbles = []
        for index, card in enumerate(cards):
            self.bubbles.append({
                "card": card,
                "x": 450 + index * (700 / max(1, len(cards) - 1)),
                "y": 260 + (index % 3) * 110,
                "speed": 32 + (index % 3) * 9,
                "wobble": index * 1.7,
            })
        self.cooldown = 0.0
        self.busy: set[int] = set()

    def _float(self, dt):
        for bubble in self.bubbles:
            bubble["wobble"] += dt * 3
            bubble["x"] += math.sin(bubble["wobble"]) * 20 * dt
            bubble["y"] -= bubble["speed"] * dt
            if bubble["y"] < 170:
                bubble["y"] = 640
                bubble["x"] = min(1160, max(400, bubble["x"]))

    def ambient(self, dt, inp):
        self.drive(dt, inp)
        self._float(dt)

    def play(self, dt, inp):
        self.drive(dt, inp)
        self._float(dt)
        self.cooldown = max(0.0, self.cooldown - dt)
        for bubble in self.bubbles:
            key = id(bubble)
            dist = math.hypot(self.motion.x - bubble["x"], self.motion.y - bubble["y"])
            if dist > 110:
                self.busy.discard(key)
            elif dist < 72 and key not in self.busy and self.cooldown <= 0:
                self.busy.add(key)
                self._pop(bubble)
                return

    def _pop(self, bubble):
        self.app.audio.play_sfx("pop")
        if bubble["card"]["id"] == self.c["answer"]:
            self.scene.succeed()
            return
        bubble["y"] = 640
        self.cooldown = 0.6
        self.scene.miss()

    def draw(self, surface):
        fonts = self.app.fonts
        card = pygame.Rect(28, 150, 280, 450)
        self.panel(surface, card)
        cue = self.c.get("cue") or {}
        if self.c.get("sentence"):
            draw_speaker_badge(surface, fonts, card, self.tick)
        else:
            mouth = self.c.get("mouth")
            if mouth:
                draw_mouth_widget(surface, fonts, card.centerx, 250, mouth, self.c.get("caption", ""), self.tick,
                                  talking=self.scene.mouth_time > 0)
            else:
                text(surface, fonts, "ESCUTE", 24, (card.centerx, 180), INK, None, "midtop")
                pygame.draw.circle(surface, (245, 158, 11), (card.centerx, 280), 54)
                draw_speaker(surface, (card.centerx, 280), 26)
            if cue.get("icon"):
                blit_icon(surface, cue["icon"], pygame.Rect(card.x + 60, 380, 160, 140))
            if cue.get("label") and self.c.get("show_text"):
                text(surface, fonts, cue["label"], 26, (card.centerx, 540), INK, None, "midtop")
        hint = self.c["answer"] if self.scene.show_answer_hint() else None
        for bubble in self.bubbles:
            item = bubble["card"]
            lit = item["id"] == hint
            label = item["label"] if (self.c.get("show_text") or self.scene.labels_help()) else ""
            draw_bubble(surface, fonts, (bubble["x"], bubble["y"]), 72,
                        lambda dest, rect, name=item["icon"]: blit_icon(dest, name, rect), label, lit)
            if lit and self.scene.show_hint_arrow():
                draw_golden_arrow(surface, bubble["x"], bubble["y"] - 40, self.tick)
        self.hero(surface, self.motion.x, self.motion.y, 1.15, self.motion.facing, self.motion.moving)


def draw_speaker_badge(surface, fonts, card, tick):
    text(surface, fonts, "ESCUTE", 26, (card.centerx, card.y + 40), INK, None, "midtop")
    center = (card.centerx, card.centery)
    pygame.draw.circle(surface, (245, 158, 11), center, 70)
    draw_speaker(surface, center, 30)
    for ring in range(3):
        radius = 80 + ring * 18 + int((tick * 30) % 18)
        pygame.draw.circle(surface, (253, 186, 116), center, radius, 2)


# =================================================================== 3 — placas e figuras
class PickMechanic(Mechanic):
    def __init__(self, scene):
        super().__init__(scene)
        self.picker = CardPicker()
        self.cards = self.c["cards"]
        self.picker.set_count(len(self.cards))
        self.walk = 0.0
        self.walk_from = 640.0
        self.walk_to = 640.0
        self.hy = 560.0
        self.facing = 1
        self.pending = None
        self.success_walk = False
        self.revealed = False
        rects = self._rects()
        if rects:
            self.walk_from = self.walk_to = self._hero_x(rects[0])
            self.hy = self._hero_y(rects[0])

    def _wide(self) -> bool:
        return bool(self.c.get("wide"))

    def _rects(self):
        count = len(self.cards)
        if self._wide():
            # deixa faixa à esquerda para o Léo não cobrir o texto
            return [pygame.Rect(280, 250 + index * 104, 960, 88) for index in range(count)]
        width = 240 if count <= 3 else (210 if count == 4 else 180)
        gap = 22
        total = count * width + (count - 1) * gap
        x = (1280 - total) // 2
        return [pygame.Rect(x + index * (width + gap), 270, width, 230) for index in range(count)]

    def _hero_x(self, rect: pygame.Rect) -> float:
        return float(rect.x - 70) if self._wide() else float(rect.centerx)

    def _hero_y(self, rect: pygame.Rect) -> float:
        return float(rect.centery + 18) if self._wide() else float(rect.bottom + 36)

    def play(self, dt, inp):
        if self.walk:
            self.walk += dt
            duration = 0.9 if self.success_walk else 0.42
            if self.walk >= duration:
                self.walk = 0.0
                self.walk_from = self.walk_to
                if self.success_walk:
                    self.scene.succeed()
                    return
                if self.pending is not None:
                    choice = self.pending
                    self.pending = None
                    self.revealed = True
                    if self.cards[choice]["id"] == self.c["answer"]:
                        self.app.audio.play_sfx("collect")
                        self.success_walk = True
                        self.walk = 0.01
                    else:
                        self.scene.miss()
            return
        choice = self.picker.update(inp, len(self.cards))
        if choice == "__nav__":
            self.app.audio.play_sfx("navigate")
            # nas listas largas, Léo acompanha a opção focada
            if self._wide():
                rect = self._rects()[self.picker.focus]
                self.walk_from = self.walk_to
                self.walk_to = self._hero_x(rect)
                self.facing = 1 if self.walk_to >= self.walk_from else -1
                self.hy = self._hero_y(rect)
                self.walk = 0.01
                self.pending = None
                self.success_walk = False
        elif isinstance(choice, int):
            rect = self._rects()[choice]
            self.pending = choice
            self.success_walk = False
            self.walk_from = self.walk_to
            self.walk_to = self._hero_x(rect)
            self.facing = 1 if self.walk_to >= self.walk_from else -1
            self.hy = self._hero_y(rect)
            self.walk = 0.01

    def solve(self):
        self.scene.succeed()

    def draw(self, surface):
        fonts = self.app.fonts
        sign = self.c.get("sign") or {}
        banner = pygame.Rect(40, 92, 1200, 140)
        self.panel(surface, banner)
        x = banner.x + 24
        if sign.get("icon"):
            blit_icon(surface, sign["icon"], pygame.Rect(x, banner.y + 10, 130, 120))
            x += 150
        if sign.get("listen"):
            pygame.draw.circle(surface, (245, 158, 11), (x + 60, banner.centery), 52)
            draw_speaker(surface, (x + 60, banner.centery), 24)
            x += 140
        if sign.get("text"):
            width = banner.right - x - 30
            size = fit_size(fonts, sign["text"], width, 80 if len(sign["text"]) <= 3 else 56, 26)
            lines = [sign["text"]] if fonts.get(size).size(sign["text"])[0] <= width else fonts.wrap(sign["text"], size, width)
            for number, line in enumerate(lines[:2]):
                y = banner.centery - (len(lines[:2]) - 1) * (size // 2 + 4) + number * (size + 8)
                text(surface, fonts, line, size, (x + width // 2, y), INK, None, "center")
        rects = self._rects()
        hint = None
        if self.scene.show_answer_hint():
            hint = next((index for index, card in enumerate(self.cards) if card["id"] == self.c["answer"]), None)
        duration = 0.9 if self.success_walk else 0.42
        progress = min(1.0, self.walk / duration) if self.walk else 0.0
        eased = progress * progress * (3 - 2 * progress)
        hx = self.walk_from + (self.walk_to - self.walk_from) * eased if self.walk else self.walk_from
        # wide: Léo atrás/à esquerda das faixas para não cobrir a leitura
        if self._wide():
            self.hero(surface, hx, self.hy, 0.82, 1, bool(self.walk))
        self.picker.draw_frame(surface, rects, self.app.palette, self.tick, hint, self.scene.show_hint_arrow())
        for rect, card in zip(rects, self.cards):
            show_label = card.get("label") and (not card.get("icon") or self.revealed or self.scene.labels_help())
            if card.get("icon"):
                area = rect.inflate(-40, -70 if show_label else -40)
                area.y = rect.y + 16
                blit_icon(surface, card["icon"], area)
            if show_label:
                size = fit_size(fonts, card["label"], rect.w - 24, 30 if card.get("icon") or self._wide() else 64, 18)
                pos = (rect.centerx, rect.bottom - 26) if card.get("icon") else rect.center
                text(surface, fonts, card["label"], size, pos, INK, None, "center")
        if not self._wide():
            self.hero(surface, hx, self.hy, 0.95, self.facing, bool(self.walk))


# =================================================================== 4 — traçado / escada
class _Runner:
    """Léo como cursor: corre de um ponto a outro com saída e chegada suaves."""

    def __init__(self, x: float, y: float):
        self.x, self.y = x, y
        self.start = self.end = (x, y)
        self.t = self.length = 0.0
        self.facing = 1

    @property
    def moving(self) -> bool:
        return self.t < self.length

    def go(self, x: float, y: float) -> None:
        distance = math.hypot(x - self.x, y - self.y)
        self.start, self.end = (self.x, self.y), (x, y)
        self.t, self.length = 0.0, (0.16 + distance / 1100 if distance > 1 else 0.0)
        if abs(x - self.x) > 1:
            self.facing = 1 if x > self.x else -1

    def update(self, dt: float) -> None:
        if not self.moving:
            return
        self.t = min(self.length, self.t + dt)
        u = self.t / self.length
        eased = u * u * (3 - 2 * u)
        self.x = self.start[0] + (self.end[0] - self.start[0]) * eased
        self.y = self.start[1] + (self.end[1] - self.start[1]) * eased


class TraceMechanic(Mechanic):
    """Varinha: a letra de fundo é uma trilha desenhada pelos próprios traços, então
    as estrelas nunca saem da letra (a fonte da TV Box pode ser outra). Cada traço
    tem o número de início, uma seta do sentido e estrelas a cada poucos centímetros."""

    TRACK = 17       # largura da trilha, em unidades da letra (altura = 100)
    GAP = 24         # espaço entre letras da sílaba/palavra
    SPACING = 9      # distância entre estrelas, em unidades da letra

    def __init__(self, scene):
        super().__init__(scene)
        picture = bool(self.c.get("picture"))
        self.board = pygame.Rect(290 if picture else 230, 92, 790 if picture else 820, 560)
        self.paths = self._layout()
        self.dense = [path for path, _cum, _marks in self.paths]
        self.stroke = 0
        self.step = 0
        self.cursor = list(self.dense[0][0])
        self.trail: list[tuple[float, float, float]] = []
        self.guide = self._guide()

    # ----- geometria
    def _layout(self):
        glyphs = self.c["glyphs"]
        boxes = []
        for glyph in glyphs:
            xs = [x for stroke in glyph["strokes"] for x, _y in stroke]
            boxes.append((min(xs), max(xs)))
        units = sum(right - left for left, right in boxes) + self.GAP * (len(glyphs) - 1)
        inner = self.board.inflate(-70, -70)
        scale = min(inner.h / (100 + self.TRACK), inner.w / (units + self.TRACK))
        self.scale = scale
        x = inner.centerx - units * scale / 2
        top = inner.centery - 50 * scale
        paths = []
        for glyph, (left, right) in zip(glyphs, boxes):
            for stroke in glyph["strokes"]:
                points = [(x + (px - left) * scale, top + py * scale) for px, py in stroke]
                paths.append(self._measure(points))
            x += (right - left + self.GAP) * scale
        return paths

    def _measure(self, points):
        """Pontos densos, comprimento acumulado e as estrelas espalhadas por igual."""
        cum = [0.0]
        for a, b in zip(points, points[1:]):
            cum.append(cum[-1] + math.dist(a, b))
        length = cum[-1]
        spacing = max(26.0, self.SPACING * self.scale)
        count = max(1, round(length / spacing))
        marks = [length * index / count for index in range(count + 1)]
        return points, cum, marks

    @staticmethod
    def _at(path, cum, distance):
        distance = max(0.0, min(cum[-1], distance))
        for index in range(1, len(path)):
            if cum[index] >= distance:
                span = cum[index] - cum[index - 1] or 1.0
                u = (distance - cum[index - 1]) / span
                a, b = path[index - 1], path[index]
                return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        return path[-1]

    def _upto(self, path, cum, distance):
        points = [point for point, at in zip(path, cum) if at < distance]
        points.append(self._at(path, cum, distance))
        return points

    def _project(self, path, cum, start, end, point):
        """Distância ao longo do traço do ponto mais perto do cursor, entre start e end."""
        best, best_gap = start, float("inf")
        for index in range(1, len(path)):
            if cum[index] < start or cum[index - 1] > end:
                continue
            a, b = path[index - 1], path[index]
            span = cum[index] - cum[index - 1]
            if span <= 0:
                continue
            u = ((point[0] - a[0]) * (b[0] - a[0]) + (point[1] - a[1]) * (b[1] - a[1])) / (span * span)
            u = max(0.0, min(1.0, u))
            spot = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            gap = math.dist(spot, point)
            if gap < best_gap:
                best_gap, best = gap, max(start, min(end, cum[index - 1] + span * u))
        return best, best_gap

    # ----- jogo
    def _radius(self) -> float:
        return self.scene.tolerance(60 if self.app.adaptive.support >= 3 else 50, 44, 38)

    def play(self, dt, inp):
        if self.scene.celebrate > 0:
            return
        self.cursor[0] = min(1250, max(30, self.cursor[0] + inp.held_x * 400 * dt))
        self.cursor[1] = min(700, max(90, self.cursor[1] + inp.held_y * 400 * dt))
        if self.app.input.device == "mouse" and inp.device == "mouse":
            self.cursor = [float(inp.pointer[0]), float(inp.pointer[1])]
        self.trail = [(x, y, age + dt) for x, y, age in self.trail if age + dt < 0.35]
        if inp.held_x or inp.held_y or (self.trail and math.dist(self.trail[-1][:2], self.cursor) > 2):
            self.trail.append((self.cursor[0], self.cursor[1], 0.0))
        path, cum, marks = self.paths[self.stroke]
        radius = self._radius()
        while self.step < len(marks) - 1 and math.dist(self._at(path, cum, marks[self.step + 1]), self.cursor) <= radius:
            self.step += 1
            self.app.audio.play_sfx("navigate")
        if self.step >= len(marks) - 1:
            self._next_stroke()

    def _next_stroke(self) -> None:
        self.app.audio.play_sfx("collect")
        if self.stroke < len(self.paths) - 1:
            self.stroke += 1
            self.step = 0
            self.cursor = list(self.dense[self.stroke][0])
            return
        self.stroke = len(self.paths)
        self.scene.succeed()

    def solve(self):
        self.stroke = len(self.paths)
        self.scene.succeed()

    # ----- desenho
    def _guide(self) -> pygame.Surface:
        """A letra de fundo, desenhada uma vez: borda de todos os traços e depois o miolo."""
        sheet = pygame.Surface(self.board.size, pygame.SRCALPHA)
        width = max(10, int(self.TRACK * self.scale))
        origin = self.board.topleft
        edge = mix(self.color, INK, 0.3)
        for color, size in ((edge, width + 14), ((255, 255, 255), width)):
            for path in self.dense:
                local = [(x - origin[0], y - origin[1]) for x, y in path]
                _thick(sheet, color, local, size)
        return sheet

    def draw(self, surface):
        fonts = self.app.fonts
        if self.c.get("picture"):
            self.picture_card(surface, self.c["picture"], pygame.Rect(40, 200, 220, 200))
        round_box(surface, self.board, (255, 251, 235), self.color, 26, 6)
        surface.blit(self.guide, self.board.topleft)
        green = (34, 197, 94)
        fill = max(8, int(self.TRACK * self.scale * 0.62))
        for index, (path, cum, marks) in enumerate(self.paths):
            if index < self.stroke:
                _thick(surface, green, path, fill)
        if self.stroke < len(self.paths):
            self._draw_current(surface, fonts, fill)
        self._draw_wand(surface)
        self.hero(surface, 1170, 610, 0.95, -1, False)

    def _draw_current(self, surface, fonts, fill):
        path, cum, marks = self.paths[self.stroke]
        reached = marks[self.step]
        if self.step < len(marks) - 1:
            # o verde segue a varinha (a tolerância conta a estrela antes de a varinha chegar nela)
            ahead, gap = self._project(path, cum, max(0.0, reached - 80), marks[self.step + 1], self.cursor)
            if gap <= self._radius():
                reached = ahead
        if reached > 0:
            _thick(surface, (34, 197, 94), self._upto(path, cum, reached), fill)
        hard = self.scene.difficulty == "dificil"
        pulse = 0.5 + 0.5 * math.sin(self.tick * 6)
        for number, mark in enumerate(marks):
            if number <= self.step or (hard and number > self.step + 1):
                continue
            x, y = self._at(path, cum, mark)
            if number == self.step + 1:
                _star(surface, (x, y), 15 + 3 * pulse, (56, 189, 248), WHITE)
            else:
                pygame.draw.circle(surface, (148, 163, 184), (int(x), int(y)), 7)
                pygame.draw.circle(surface, WHITE, (int(x), int(y)), 7, 2)
        start = path[0]
        if not hard:
            # traços seguintes que começam no mesmo lugar (E, F, B...) só mostram o número na vez deles
            taken = [start]
            for later in range(self.stroke + 1, len(self.paths)):
                spot = self.paths[later][0][0]
                if any(math.dist(spot, other) < 36 for other in taken):
                    continue
                taken.append(spot)
                pygame.draw.circle(surface, (148, 163, 184), (int(spot[0]), int(spot[1])), 13)
                text(surface, fonts, str(later + 1), 16, spot, WHITE, None, "center")
        if self.step == 0:
            ahead = self._at(path, cum, min(cum[-1], 34))
            _arrow(surface, start, ahead, GOLD)
        pygame.draw.circle(surface, (22, 163, 74), (int(start[0]), int(start[1])), 17)
        pygame.draw.circle(surface, WHITE, (int(start[0]), int(start[1])), 17, 3)
        text(surface, fonts, str(self.stroke + 1), 20, start, WHITE, None, "center")
        total = len(self.paths)
        for index in range(total):
            dot = (self.board.x + 34 + index * 26, self.board.bottom - 26)
            tone = GOLD if index < self.stroke else ((56, 189, 248) if index == self.stroke else (148, 163, 184))
            pygame.draw.circle(surface, tone, dot, 9)

    def _draw_wand(self, surface):
        for x, y, age in self.trail:
            fade = 1 - age / 0.35
            pygame.draw.circle(surface, mix((253, 224, 71), WHITE, 1 - fade), (int(x), int(y)), max(1, int(7 * fade)))
        _star(surface, self.cursor, 19, GOLD, INK)


def _thick(surface, color, points, width) -> None:
    """Linha grossa com pontas e curvas redondas."""
    if len(points) > 1:
        pygame.draw.lines(surface, color, False, points, width)
    radius = width / 2
    for point in points:
        pygame.draw.circle(surface, color, (round(point[0]), round(point[1])), round(radius))


def _star(surface, center, radius, fill, edge) -> None:
    x, y = center
    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        reach = radius if index % 2 == 0 else radius * 0.45
        points.append((x + math.cos(angle) * reach, y + math.sin(angle) * reach))
    pygame.draw.polygon(surface, fill, points)
    pygame.draw.polygon(surface, edge, points, 2)


def _arrow(surface, start, ahead, color) -> None:
    """Seta do sentido do traço, ao lado do número de início."""
    dx, dy = ahead[0] - start[0], ahead[1] - start[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    base = (start[0] + ux * 30 + nx * 28, start[1] + uy * 30 + ny * 28)
    tip = (base[0] + ux * 30, base[1] + uy * 30)
    pygame.draw.line(surface, color, base, tip, 6)
    wing = 12
    head = [tip, (tip[0] - ux * wing + nx * wing * 0.8, tip[1] - uy * wing + ny * wing * 0.8),
            (tip[0] - ux * wing - nx * wing * 0.8, tip[1] - uy * wing - ny * wing * 0.8)]
    pygame.draw.polygon(surface, color, head)
    pygame.draw.polygon(surface, INK, head, 2)


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
WHEEL_COLORS = ((239, 68, 68), (249, 115, 22), (234, 179, 8), (34, 197, 94), (6, 182, 212), (59, 130, 246),
                (139, 92, 246), (236, 72, 153))


class LadderMechanic(Mechanic):
    """Escada de palavras: troca uma letra por vez, sempre formando palavra que existe.
    O Léo voa até a letra escolhida e abre a roleta com o alfabeto."""

    SCALE = 0.9
    CENTER = (640, 392)
    RADIUS = 250
    HUB = 112

    def __init__(self, scene):
        from data.word_ladder import LADDER_WORDS, shortest_path

        super().__init__(scene)
        self.words = LADDER_WORDS
        self.shortest = shortest_path
        self.word = self.c["source"]
        self.chain = [self.word]
        self.focus = 0
        self.tiles = self._tiles()
        self.runner = _Runner(*self._spot(0))
        self.opening = False
        self.wheel = None
        self.spin = 0.0
        self.pick = 0
        self.shake = 0.0
        self.won = False
        self.glow = [0.0] * len(self.word)

    # ----- lugares
    def _tiles(self):
        count = len(self.word)
        width, gap = 132, 26
        total = count * width + (count - 1) * gap
        x = (1280 - total) // 2
        return [pygame.Rect(x + index * (width + gap), 248, width, 140) for index in range(count)]

    def _undo_rect(self) -> pygame.Rect:
        return pygame.Rect(self.tiles[-1].right + 40, 270, 104, 104)

    def _spot(self, index: int) -> tuple[float, float]:
        rect = self.tiles[index] if index < len(self.tiles) else self._undo_rect()
        return float(rect.centerx), 530 - 40 * self.SCALE

    @property
    def modal(self) -> bool:
        return self.wheel is not None

    def _undo(self) -> None:
        if len(self.chain) < 2:
            return
        self.chain.pop()
        self.word = self.chain[-1]
        self._update_hint()
        self.app.audio.play_sfx("navigate")
        if len(self.chain) < 2:
            self.focus = len(self.word) - 1
            self.runner.go(*self._spot(self.focus))

    def _next(self) -> str | None:
        path = self.shortest(self.word, self.c["target"])
        return path[1] if path and len(path) > 1 else None

    # ----- jogo
    def ambient(self, dt, inp):
        self.runner.update(dt)
        self.shake = max(0.0, self.shake - dt)
        self.glow = [max(0.0, value - dt) for value in self.glow]
        if self.wheel is not None:
            self.wheel = min(1.0, self.wheel + dt / 0.22)
            self.spin += (self.pick - self.spin) * min(1.0, dt * 14)

    def play(self, dt, inp):
        self.ambient(dt, inp)
        if self.won:
            return
        if self.wheel is not None:
            self._play_wheel(inp)
            return
        count = len(self.word)
        # depois da última letra fica o botão Desfazer (quando já houve troca)
        stops = count + (1 if len(self.chain) > 1 else 0)
        if inp.left or inp.right:
            self.focus = (self.focus + (-1 if inp.left else 1)) % stops
            self.runner.go(*self._spot(self.focus))
            self.opening = False
            self.app.audio.play_sfx("navigate")
        if inp.click:
            if len(self.chain) > 1 and self._undo_rect().collidepoint(inp.mouse):
                self._undo()
            for index, rect in enumerate(self.tiles):
                if rect.collidepoint(inp.mouse):
                    self.focus = index
                    self.runner.go(*self._spot(index))
                    self.opening = True
        elif inp.confirm:
            if self.focus >= count:
                self._undo()
            else:
                self.opening = True
        if self.opening and not self.runner.moving:
            self.opening = False
            self._open()

    def _open(self) -> None:
        self.wheel = 0.0
        self.pick = LETTERS.index(self.word[self.focus])
        self.spin = float(self.pick)
        self.app.audio.play_sfx("pop")

    def _play_wheel(self, inp) -> None:
        if inp.back:
            self.wheel = None
            return
        step = -1 if (inp.left or inp.up) else (1 if (inp.right or inp.down) else 0)
        if step:
            self.pick += step
            self.app.audio.play_sfx("navigate")
        if inp.click:
            dx, dy = inp.mouse[0] - self.CENTER[0], inp.mouse[1] - self.CENTER[1]
            reach = math.hypot(dx, dy)
            if reach > self.RADIUS + 20:
                self.wheel = None
                return
            if reach > self.HUB:
                slot = round(math.degrees(math.atan2(dx, -dy)) / (360 / len(LETTERS)))
                self.pick = round(self.spin) + slot
            self._apply(LETTERS[self.pick % len(LETTERS)])
        elif inp.confirm and self.wheel >= 1.0:
            self._apply(LETTERS[self.pick % len(LETTERS)])

    def _apply(self, letter: str) -> None:
        if letter == self.word[self.focus]:
            self.wheel = None
            return
        candidate = self.word[: self.focus] + letter + self.word[self.focus + 1:]
        if candidate not in self.words:
            self.shake = 0.5
            self.scene.miss(S.LADDER_NOT_WORD)
            self.app.speak(S.LADDER_NOT_WORD)
            return
        self.wheel = None
        self.word = candidate
        self.chain.append(candidate)
        self.glow[self.focus] = 0.8
        self.app.audio.play_sfx("collect")
        self.app.speak(S.tile(candidate))
        if candidate == self.c["target"]:
            self.won = True
            self.scene.succeed()
            return
        self._update_hint()

    def _update_hint(self) -> None:
        nxt = self._next()
        self.c["hint_spoken"] = S.say(S.LADDER_HINT, S.tile(nxt)) if nxt else S.LADDER_HINT

    def solve(self):
        self.word = self.c["target"]
        self.won = True
        self.scene.succeed()

    # ----- desenho
    def draw(self, surface):
        fonts = self.app.fonts
        target = self.c["target"]
        for label, value, rect in (("ORIGEM", self.c["source"], pygame.Rect(240, 90, 330, 120)),
                                   ("DESTINO", target, pygame.Rect(710, 90, 330, 120))):
            round_box(surface, rect, mix(self.color, INK, 0.55), GOLD if label == "DESTINO" else (148, 163, 184), 20, 4)
            text(surface, fonts, label, 20, (rect.centerx, rect.y + 10), (226, 232, 240), None, "midtop")
            text(surface, fonts, value, 58, (rect.centerx, rect.centery + 14), WHITE, INK, "center")
        draw_golden_arrow_right(surface, 640, 150, self.tick)
        hint = None
        if self.scene.show_answer_hint():
            nxt = self._next()
            if nxt:
                hint = next(index for index, (a, b) in enumerate(zip(self.word, nxt)) if a != b), nxt
        for index, (rect, char) in enumerate(zip(self.tiles, self.word)):
            selected = index == self.focus
            done = char == target[index]
            fill = (187, 247, 208) if done else ((254, 249, 195) if selected else WHITE)
            lift = rect.move(0, -int(10 * math.sin(math.pi * self.glow[index] / 0.8)))
            round_box(surface, lift, fill, self.color if selected else (148, 163, 184), 22, 7 if selected else 3)
            if hint and hint[0] == index:
                pulse = 3 + int((math.sin(self.tick * 6) + 1) * 2)
                pygame.draw.rect(surface, GOLD, lift.inflate(pulse * 2, pulse * 2), 4, border_radius=24)
            text(surface, fonts, char, 96, lift.center, INK, None, "center")
        self._chain(surface)
        self.hero(surface, self.runner.x, self.runner.y, self.SCALE, self.runner.facing, self.runner.moving)
        if self.wheel is not None:
            self._draw_wheel(surface, hint)

    def _chain(self, surface) -> None:
        fonts = self.app.fonts
        chips = self.chain[-6:]
        size = 30
        widths = [fonts.get(size).size(word)[0] + 28 for word in chips]
        total = sum(widths) + 44 * (len(chips) - 1)
        x = 640 - total // 2
        for number, (word, width) in enumerate(zip(chips, widths)):
            chip = pygame.Rect(x, 600, width, 52)
            last = number == len(chips) - 1
            round_box(surface, chip, (254, 249, 195) if last else WHITE, GOLD if last else (148, 163, 184), 14, 3)
            text(surface, fonts, word, size, chip.center, INK, None, "center")
            if not last:
                ax = chip.right + 22
                pygame.draw.polygon(surface, WHITE, [(ax - 10, 616), (ax + 8, 626), (ax - 10, 636)])
            x += width + 44
        if len(self.chain) > 1:
            rect = self._undo_rect()
            selected = self.focus >= len(self.word)
            round_box(surface, rect, (254, 249, 195) if selected else WHITE, self.color if selected else (148, 163, 184),
                      22, 7 if selected else 3)
            cx, cy = rect.centerx, rect.centery - 14
            pygame.draw.arc(surface, INK, pygame.Rect(cx - 20, cy - 18, 40, 36), -math.pi / 2, math.pi, 6)
            pygame.draw.polygon(surface, INK, [(cx - 30, cy + 1), (cx - 10, cy + 1), (cx - 20, cy + 15)])
            text(surface, fonts, "Desfazer", 18, (cx, rect.bottom - 20), INK, None, "center")

    def _draw_wheel(self, surface, hint) -> None:
        fonts = self.app.fonts
        surface.blit(overlay(surface.get_size(), (15, 23, 42, 170)), (0, 0))
        grow = self.wheel * self.wheel * (3 - 2 * self.wheel)
        cx, cy = self.CENTER
        if self.shake > 0:
            cx += int(math.sin(self.shake * 50) * 12 * self.shake)
        outer = self.RADIUS * (0.6 + 0.4 * grow)
        inner = self.HUB * (0.6 + 0.4 * grow)
        step = math.tau / len(LETTERS)
        chosen = self.pick % len(LETTERS)
        need = hint[1][hint[0]] if hint and hint[0] == self.focus else None
        pygame.draw.circle(surface, (15, 23, 42), (cx, cy), int(outer + 14))
        pygame.draw.circle(surface, GOLD, (cx, cy), int(outer + 14), 5)
        for index, letter in enumerate(LETTERS):
            angle = (index - self.spin) * step
            top = index == chosen
            color = WHEEL_COLORS[index % len(WHEEL_COLORS)]
            if not top:
                color = mix(color, INK, 0.25)
            points = []
            for k in range(4):
                a = angle - step / 2 + step * k / 3
                points.append((cx + math.sin(a) * outer, cy - math.cos(a) * outer))
            for k in range(3, -1, -1):
                a = angle - step / 2 + step * k / 3
                points.append((cx + math.sin(a) * inner, cy - math.cos(a) * inner))
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, (15, 23, 42), points, 2)
            reach = (outer + inner) / 2 + (8 if top else 0)
            spot = (cx + math.sin(angle) * reach, cy - math.cos(angle) * reach)
            if letter == need:
                pygame.draw.circle(surface, GOLD, (int(spot[0]), int(spot[1])), 26, 4)
            text(surface, fonts, letter, 40 if top else 30, spot, WHITE, INK, "center")
        pointer = cy - outer - 8
        pygame.draw.polygon(surface, GOLD, [(cx - 22, pointer - 30), (cx + 22, pointer - 30), (cx, pointer + 6)])
        pygame.draw.polygon(surface, INK, [(cx - 22, pointer - 30), (cx + 22, pointer - 30), (cx, pointer + 6)], 3)
        pygame.draw.circle(surface, WHITE, (cx, cy), int(inner))
        pygame.draw.circle(surface, self.color, (cx, cy), int(inner), 6)
        letter = LETTERS[chosen]
        preview = self.word[: self.focus] + letter + self.word[self.focus + 1:]
        width = 44
        left = cx - width * len(preview) / 2 + width / 2
        for index, char in enumerate(preview):
            tone = self.color if index == self.focus else (100, 116, 139)
            text(surface, fonts, char, 52 if index == self.focus else 40, (left + index * width, cy), tone, None, "center")
        pygame.draw.line(surface, self.color, (left + self.focus * width - 18, cy + 30), (left + self.focus * width + 18, cy + 30), 4)
        text(surface, fonts, "Gire: setas   X escolhe   Círculo fecha", 22, (640, 690), WHITE, INK, "midtop")


def draw_golden_arrow_right(surface, x, y, tick):
    shift = math.sin(tick * 4) * 6
    x = int(x + shift)
    pygame.draw.polygon(surface, GOLD, [(x - 40, y - 12), (x + 10, y - 12), (x + 10, y - 26), (x + 40, y),
                                        (x + 10, y + 26), (x + 10, y + 12), (x - 40, y + 12)])
    pygame.draw.polygon(surface, INK, [(x - 40, y - 12), (x + 10, y - 12), (x + 10, y - 26), (x + 40, y),
                                       (x + 10, y + 26), (x + 10, y + 12), (x - 40, y + 12)], 3)


# =================================================================== 5 — campo (pegar na ordem)
class PlatformMechanic(Mechanic):
    def __init__(self, scene):
        super().__init__(scene)
        self.motion = HeroMotion(self.world, 160, 520, pygame.Rect(90, 230, 1110, 400))
        units = list(self.c["units"])
        pieces = [{"label": unit, "index": index, "decoy": False} for index, unit in enumerate(units)]
        pieces += [{"label": unit, "index": -1, "decoy": True} for unit in self.c.get("decoys", [])]
        slots = self._slots(len(pieces))
        order = list(range(len(pieces)))
        if self.c.get("level", 0):
            scene.rng.shuffle(order)
        for piece, slot in zip(pieces, (slots[index] for index in order)):
            piece["x"], piece["y"] = slot
            piece["got"] = False
        self.pieces = pieces
        self.units = units
        self.next = 0
        self.busy: set[int] = set()
        self.cooldown = 0.0

    def _slots(self, count):
        cols = 4 if count > 4 else max(2, count)
        rows = math.ceil(count / cols)
        slots = []
        for index in range(count):
            col, row = index % cols, index // cols
            x = 330 + col * (760 / max(1, cols - 1))
            y = 300 + row * (220 / max(1, rows - 1)) if rows > 1 else 400
            if self.c.get("level", 0):
                x += ((index * 37) % 60) - 30
                y += ((index * 19) % 40) - 20
            slots.append((x, y))
        return slots

    def ambient(self, dt, inp):
        self.drive(dt, inp)

    def play(self, dt, inp):
        self.drive(dt, inp)
        self.cooldown = max(0.0, self.cooldown - dt)
        for piece in self.pieces:
            if piece["got"]:
                continue
            key = id(piece)
            dist = math.hypot(piece["x"] - self.motion.x, piece["y"] - self.motion.y)
            if dist > 92:
                self.busy.discard(key)
            elif dist < 58 and key not in self.busy and self.cooldown <= 0:
                self._touch(piece)
                return

    def _touch(self, piece):
        if piece["decoy"] or piece["label"] != self.units[self.next]:
            self.busy.add(id(piece))
            self.cooldown = 0.6
            self.scene.miss()
            return
        piece["got"] = True
        self.next += 1
        self.app.audio.play_sfx("collect")
        self.app.speak(self.unit_speech(piece["label"]))
        if self.next >= len(self.units):
            self.scene.succeed()

    def draw(self, surface):
        fonts = self.app.fonts
        if self.c.get("picture"):
            self.picture_card(surface, self.c["picture"], pygame.Rect(30, 96, 180, 160))
        template = self.c["template"]
        widths = []
        for item in template:
            label = item if isinstance(item, str) else self.units[item]
            widths.append(max(52, fonts.get(26).size(label)[0] + 24))
        total = sum(widths) + 8 * (len(widths) - 1)
        x = max(230, 640 - total // 2)
        bar = pygame.Rect(x - 16, 96, total + 32, 72)
        round_box(surface, bar, (255, 255, 255), self.color, 18, 4)
        for item, width in zip(template, widths):
            slot = pygame.Rect(x, 106, width, 52)
            if isinstance(item, str):
                text(surface, fonts, item, 30, slot.center, (100, 116, 139), None, "center")
            else:
                got = item < self.next
                waiting = item == self.next
                round_box(surface, slot, (22, 163, 74) if got else (241, 245, 249), WHITE if got else (self.color if waiting else (203, 213, 225)), 10, 3 if waiting else 2)
                if got or (waiting and self.scene.show_answer_hint()):
                    text(surface, fonts, self.units[item], 26, slot.center, WHITE if got else (148, 163, 184), None, "center")
            x += width + 8
        hint = self.scene.show_hint_arrow()
        for piece in self.pieces:
            if piece["got"]:
                continue
            lit = hint and piece["index"] == self.next
            draw_token(surface, fonts, piece["x"], piece["y"], piece["label"], lit, self.tick, 36, self.world)
            if lit:
                draw_golden_arrow(surface, piece["x"], piece["y"] - 6, self.tick)
        self.hero(surface, self.motion.x, self.motion.y + 30, 1.05, self.motion.facing, self.motion.moving)


# =================================================================== 6 — oficina
class ForgeMechanic(Mechanic):
    WALK = 0.28

    def __init__(self, scene):
        super().__init__(scene)
        self.rows = self.c["rows"]
        self.row = 0
        self.cols = [0, 0]
        self.picked = [None, None]
        self.fusing = 0.0
        self.walk = 0.0
        spot = self._leo_spot(0, 0)
        self.hx, self.hy = spot
        self.walk_from = spot
        self.walk_to = spot
        self.facing = 1

    def _layout(self, row):
        items = self.rows[row]
        fonts = self.app.fonts
        widths = [max(110, fonts.get(30).size(item)[0] + 40) for item in items]
        total = sum(widths) + 16 * (len(items) - 1)
        scale = min(1.0, 980 / total)
        widths = [int(width * scale) for width in widths]
        total = sum(widths) + 16 * (len(items) - 1)
        x = 290 + (980 - total) // 2
        y = 360 if row == 0 else 510
        rects = []
        for width in widths:
            rects.append(pygame.Rect(x, y, width, 96))
            x += width + 16
        return rects

    def _leo_spot(self, row: int, col: int) -> tuple[float, float]:
        """Léo no corredor do meio, alinhado à opção focada."""
        rects = self._layout(row)
        rect = rects[min(col, len(rects) - 1)]
        if row == 0:
            return float(rect.centerx), float(rect.bottom + 26)
        return float(rect.centerx), float(rect.y - 18)

    def _enter_row(self, row: int) -> None:
        """Como numa matriz: vai para a opção logo acima/abaixo (a de centro mais próximo)."""
        here = self._layout(self.row)[self.cols[self.row]].centerx
        rects = self._layout(row)
        self.cols[row] = min(range(len(rects)), key=lambda index: abs(rects[index].centerx - here))
        self.row = row

    def _go_focus(self):
        target = self._leo_spot(self.row, self.cols[self.row])
        self.walk_from = (self.hx, self.hy) if not self.walk else self._hero_pose()[:2]
        self.walk_to = target
        self.facing = 1 if target[0] >= self.walk_from[0] else -1
        self.walk = 0.01

    def _hero_pose(self):
        if not self.walk:
            return self.hx, self.hy, False
        progress = min(1.0, self.walk / self.WALK)
        eased = progress * progress * (3 - 2 * progress)
        x = self.walk_from[0] + (self.walk_to[0] - self.walk_from[0]) * eased
        y = self.walk_from[1] + (self.walk_to[1] - self.walk_from[1]) * eased
        return x, y, True

    def play(self, dt, inp):
        if self.walk:
            self.walk += dt
            if self.walk >= self.WALK:
                self.walk = 0.0
                self.hx, self.hy = self.walk_to
        if self.fusing:
            self.fusing += dt
            if self.fusing > 0.8:
                self.scene.succeed()
            return
        moved = False
        target_row = 0 if inp.up else (1 if inp.down else self.row)
        if target_row != self.row:
            self._enter_row(target_row)
            moved = True
            self.app.audio.play_sfx("navigate")
        if inp.left or inp.right:
            step = -1 if inp.left else 1
            self.cols[self.row] = (self.cols[self.row] + step) % len(self.rows[self.row])
            moved = True
            self.app.audio.play_sfx("navigate")
        chosen = None
        if inp.click:
            for row in range(2):
                for index, rect in enumerate(self._layout(row)):
                    if rect.collidepoint(inp.mouse):
                        self.row, self.cols[row] = row, index
                        moved = True
                        chosen = row
        elif inp.confirm:
            chosen = self.row
        if moved:
            self._go_focus()
        if chosen is None:
            return
        value = self.rows[chosen][self.cols[chosen]]
        self.picked[chosen] = value
        if self.world != 5:
            self.app.speak(self.unit_speech(value))
        self.app.audio.play_sfx("collect")
        if self.picked[1 - chosen] is None:
            self._enter_row(1 - chosen)
            self._go_focus()
            return
        if self.picked == list(self.c["answer"]):
            self.fusing = 0.01
            self.app.audio.play_sfx("fuse")
        else:
            self.picked = [None, None]
            self.row = 0
            self._go_focus()
            self.scene.miss()

    def draw(self, surface):
        fonts = self.app.fonts
        if self.c.get("picture"):
            self.picture_card(surface, self.c["picture"], pygame.Rect(36, 96, 170, 150))
        machine = pygame.Rect(290, 110, 980, 200)
        round_box(surface, machine, mix(self.color, INK, 0.55), GOLD, 24, 5)
        joiner = self.c.get("joiner", "")
        # um tracinho por letra que falta, como nas fichas de alfabetização
        answer = self.c["answer"]
        blanks = ["  ".join(" ".join("_" * len(word)) for word in str(part).split()) for part in answer]
        left = self.picked[0] or blanks[0]
        right = self.picked[1] or blanks[1]
        if not joiner and not all(self.picked):
            joiner = " "
        formed = left + joiner + right
        display = self.c.get("display")
        if display and self.fusing == 0:
            text(surface, fonts, display, 34, (machine.centerx, machine.y + 36), (254, 240, 138), None, "center")
        elif self.fusing:
            text(surface, fonts, self.c["result"], 34, (machine.centerx, machine.y + 36), (254, 240, 138), None, "center")
        size = fit_size(fonts, formed, machine.w - 60, 72, 26)
        glow = WHITE if not self.fusing else GOLD
        text(surface, fonts, formed, size, (machine.centerx, machine.centery + 24), glow, INK, "center")
        hint = self.c["answer"] if self.scene.show_answer_hint() else None
        for row in range(2):
            rects = self._layout(row)
            title = self.c.get("titles", ("", ""))[row]
            if title:
                label = pygame.Rect(30, rects[0].y + 8, 240, 80)
                active = self.row == row and not self.fusing
                round_box(surface, label, mix(self.color, INK, 0.45 if active else 0.7), GOLD if active else (148, 163, 184),
                          16, 3)
                size = fit_size(fonts, title, label.w - 24, 26, 20)
                lines = [title] if fonts.get(size).size(title)[0] <= label.w - 24 else fonts.wrap(title, 24, label.w - 24)[:2]
                size = size if len(lines) == 1 else 24
                for number, line in enumerate(lines):
                    y = label.centery + (number - (len(lines) - 1) / 2) * 30
                    text(surface, fonts, line, size, (label.centerx, int(y)), WHITE, INK, "center")
            for index, (rect, item) in enumerate(zip(rects, self.rows[row])):
                selected = self.row == row and self.cols[row] == index
                picked = self.picked[row] == item
                fill = GOLD if picked else ((255, 255, 255) if not selected else (254, 249, 195))
                round_box(surface, rect, fill, self.color if selected else (148, 163, 184), 16, 5 if selected else 2)
                if hint and item == hint[row]:
                    pygame.draw.rect(surface, GOLD, rect.inflate(10, 10), 4, border_radius=18)
                size = fit_size(fonts, item, rect.w - 16, 44, 18)
                text(surface, fonts, item, size, rect.center, INK, None, "center")
        hx, hy, moving = self._hero_pose()
        self.hero(surface, hx, hy, 0.9, self.facing, moving or bool(self.fusing))


# =================================================================== 7 — tambor
class RhythmMechanic(Mechanic):
    """Léo pula na cama elástica; cada pulo revela um pedaço da resposta."""

    WAIT = 1.5

    def __init__(self, scene):
        super().__init__(scene)
        self.taps = 0
        self.idle = 0.0
        self.waves: list[float] = []
        self.reveal = False
        self.hold = 0.0

    def play(self, dt, inp):
        self.waves = [age + dt for age in self.waves if age < 0.8]
        if self.hold:
            self.hold -= dt
            if self.hold <= 0:
                self.scene.succeed()
            return
        if inp.confirm or inp.click:
            self._tap()
            return
        if self.taps:
            self.idle += dt
            if self.idle >= self.WAIT:
                self._check()

    def _tap(self):
        self.taps += 1
        self.idle = 0.0
        self.waves.append(0.0)
        self.rig.bounce()
        self.app.audio.play_sfx("jump")
        pieces = self.c["spoken_pieces"]
        if self.taps <= len(pieces):
            self.app.speak(pieces[self.taps - 1])

    def _check(self):
        if self.taps == self.c["answer"]:
            self.reveal = True
            self.hold = 1.0
        else:
            self.taps = 0
            self.idle = 0.0
            self.scene.miss()

    def draw(self, surface):
        fonts = self.app.fonts
        if self.c.get("picture"):
            self.picture_card(surface, self.c["picture"], pygame.Rect(60, 140, 260, 240))
        display = self.c.get("display")
        if display and (self.reveal or self.scene.show_answer_hint() or self.world == 5):
            size = fit_size(fonts, display, 860, 40, 20)
            text(surface, fonts, display, size, (800, 130), WHITE, INK, "center")
        # Só mostra os pedaços já pulados — sem caixas vazias que entregam a resposta.
        shown = self.c["pieces"][: self.taps] if not self.reveal else self.c["pieces"]
        if shown:
            widths = [max(90, fonts.get(30).size(piece)[0] + 36) for piece in shown]
            total = sum(widths) + 14 * (len(shown) - 1)
            x = 800 - total // 2
            for piece, width in zip(shown, widths):
                rect = pygame.Rect(x, 200, width, 84)
                round_box(surface, rect, GOLD, WHITE, 16, 3)
                text(surface, fonts, piece, fit_size(fonts, piece, width - 12, 34, 16), rect.center, INK, None, "center")
                x += width + 14
        bed = pygame.Rect(0, 0, 360, 160)
        bed.center = (800, 500)
        tramp = _train_sprite(f"trampoline_w{self.world}", (bed.w + 40, bed.h + 70)) or _train_sprite(
            "trampoline", (bed.w + 40, bed.h + 70)
        )
        if tramp is not None:
            push = self.rig.bed_push
            if push > 0.02:
                scaler = pygame.transform.scale if is_constrained() else pygame.transform.smoothscale
                tramp = scaler(tramp, (tramp.get_width(), int(tramp.get_height() * (1 - 0.06 * push))))
            surface.blit(tramp, tramp.get_rect(midbottom=(bed.centerx, bed.bottom + 36)))
        else:
            pygame.draw.rect(surface, (71, 85, 105), (bed.x + 20, bed.bottom - 8, 18, 70), border_radius=4)
            pygame.draw.rect(surface, (71, 85, 105), (bed.right - 38, bed.bottom - 8, 18, 70), border_radius=4)
            pygame.draw.ellipse(surface, (30, 41, 59), bed.move(0, 10))
            pygame.draw.ellipse(surface, (56, 189, 248), bed)
            pygame.draw.ellipse(surface, (14, 165, 233), bed.inflate(-36, -28))
            pygame.draw.ellipse(surface, WHITE, bed, 4)
        for age in self.waves:
            pygame.draw.ellipse(surface, GOLD, bed.inflate(int(age * 90), int(age * 50)), 3)
        text(surface, fonts, f"Pulos: {self.taps}", 26, (800, 640), WHITE, INK, "midtop")
        sink = 0.06 * self.rig.bed_push * (bed.h + 70) * 0.5
        self.hero(surface, bed.centerx, bed.y + 10 + sink, 1.15, 1, False)


# =================================================================== 8 — trem (ordenar)
class SequenceMechanic(Mechanic):
    WALK = 0.4

    def __init__(self, scene):
        super().__init__(scene)
        self.pool = list(self.c["tiles"])
        self.used = [False] * len(self.pool)
        self.placed: list[str] = []
        self.focus = 0
        self.ride = 0.0
        self.checked = False
        self.pending = None
        self.walk = 0.0
        self.facing = 1
        rects = self._pool_rects()
        # Léo começa já perto das letras/sílabas
        start = rects[0] if rects else pygame.Rect(200, 430, 100, 86)
        self.hx = float(start.centerx)
        self.hy = float(start.bottom + 48)
        self.walk_from = (self.hx, self.hy)
        self.walk_to = (self.hx, self.hy)

    def _wagon_rects(self):
        # vagões em 230–1060: sobra espaço para a locomotiva (≈170 px) dentro da tela
        count = len(self.c["answer"])
        width = min(160, (830 - 14 * (count - 1)) // count)
        total = count * width + 14 * (count - 1)
        x = 230 + (830 - total) // 2
        return [pygame.Rect(x + index * (width + 14), 170, width, 104) for index in range(count)]

    def _pool_rects(self):
        count = len(self.pool)
        width = min(160, (1160 - 14 * (count - 1)) // count)
        total = count * width + 14 * (count - 1)
        x = (1280 - total) // 2
        return [pygame.Rect(x + index * (width + 14), 430, width, 86) for index in range(count)]

    def _hero_pose(self):
        if not self.walk:
            return self.hx, self.hy, False
        progress = min(1.0, self.walk / self.WALK)
        eased = progress * progress * (3 - 2 * progress)
        x = self.walk_from[0] + (self.walk_to[0] - self.walk_from[0]) * eased
        y = self.walk_from[1] + (self.walk_to[1] - self.walk_from[1]) * eased
        return x, y, True

    def _go_to(self, x: float, y: float, pick: int | None = None):
        self.walk_from = self._hero_pose()[:2]
        self.walk_to = (x, y)
        self.facing = 1 if x >= self.walk_from[0] else -1
        self.walk = 0.01
        self.pending = pick

    def _apply_pick(self, pick: int):
        self.used[pick] = True
        self.placed.append(self.pool[pick])
        self.app.audio.play_sfx("collect")
        self.app.speak(self.unit_speech(self.pool[pick]))
        self.hx, self.hy = self.walk_to
        if len(self.placed) == len(self.c["answer"]):
            if self.placed == list(self.c["answer"]):
                self.ride = 0.01
                self.app.audio.play_sfx("unlock")
            elif not self.checked:
                self.checked = True
                self.scene.miss()
                self._clear()

    def play(self, dt, inp):
        if self.ride:
            self.ride += dt
            if self.ride > 1.2:
                self.scene.succeed()
            return
        if self.walk:
            self.walk += dt
            if self.walk >= self.WALK:
                self.walk = 0.0
                self.hx, self.hy = self.walk_to
                if self.pending is not None:
                    pick = self.pending
                    self.pending = None
                    self._apply_pick(pick)
            return
        free = [index for index, used in enumerate(self.used) if not used]
        if free and self.focus not in free:
            self.focus = free[0]
        if free and (inp.left or inp.right):
            position = free.index(self.focus)
            self.focus = free[(position + (1 if inp.right else -1)) % len(free)]
            self.app.audio.play_sfx("navigate")
        if inp.down or inp.up:
            self._undo()
            return
        pick = None
        if inp.click:
            for index, rect in enumerate(self._pool_rects()):
                if rect.collidepoint(inp.mouse) and not self.used[index]:
                    pick = index
            for rect in self._wagon_rects():
                if rect.collidepoint(inp.mouse):
                    self._undo()
                    return
        elif inp.confirm and free:
            pick = self.focus
        if pick is None or len(self.placed) >= len(self.c["answer"]):
            return
        rect = self._pool_rects()[pick]
        self._go_to(float(rect.centerx), float(rect.bottom + 48), pick)

    def _undo(self):
        if self.walk or not self.placed:
            return
        last = self.placed.pop()
        for index in range(len(self.pool) - 1, -1, -1):
            if self.pool[index] == last and self.used[index]:
                self.used[index] = False
                self.focus = index
                rect = self._pool_rects()[index]
                self._go_to(float(rect.centerx), float(rect.bottom + 48), None)
                break
        self.checked = False

    def _clear(self):
        self.placed = []
        self.used = [False] * len(self.pool)
        self.checked = False
        self.pending = None
        self.walk = 0.0
        rects = self._pool_rects()
        if rects:
            self.hx = float(rects[0].centerx)
            self.hy = float(rects[0].bottom + 48)
            self.walk_from = self.walk_to = (self.hx, self.hy)

    def _vehicle_kind(self) -> str:
        if self.world == 2:
            return "sub"
        if self.world == 5:
            return "ship"
        return "train"

    def draw(self, surface):
        fonts = self.app.fonts
        kind = self._vehicle_kind()
        if self.c.get("picture"):
            # menor e mais alto: não invade o trilho/faixa nos mundos 3–5
            self.picture_card(surface, self.c["picture"], pygame.Rect(36, 88, 168, 148))
        shift = int(self.ride * 900)
        wagons = self._wagon_rects()
        hint = self.c["answer"] if self.scene.show_answer_hint() else None
        _draw_path(surface, kind, self.tick, rail_left=220)
        for index, rect in enumerate(wagons):
            rect = rect.move(shift, 0)
            _draw_wagon(
                surface, fonts, rect, self.color,
                self.placed[index] if index < len(self.placed) else None,
                hint[index] if hint and index == len(self.placed) else None,
                kind=kind,
            )
            if index < len(wagons) - 1:
                nxt = wagons[index + 1].move(shift, 0)
                link = (56, 189, 248) if kind == "sub" else ((167, 139, 250) if kind == "ship" else (71, 85, 105))
                pygame.draw.rect(surface, link, (rect.right - 2, rect.centery - 4, nxt.x - rect.right + 4, 8), border_radius=3)
        engine = pygame.Rect(wagons[-1].right + 18 + shift, 150, 150, 130)
        _draw_engine(surface, engine, self.tick, kind=kind)
        expected = hint[len(self.placed)] if hint and len(self.placed) < len(hint) else None
        for index, (rect, tile) in enumerate(zip(self._pool_rects(), self.pool)):
            if self.used[index]:
                continue
            focused = index == self.focus
            lit = tile == expected and self.scene.show_hint_arrow()
            round_box(surface, rect, (254, 249, 195) if focused else WHITE, GOLD if lit else (self.color if focused else (148, 163, 184)), 14, 5 if focused or lit else 2)
            text(surface, fonts, tile, fit_size(fonts, tile, rect.w - 14, 36, 16), rect.center, INK, None, "center")
        if self.ride:
            self.hero(surface, engine.centerx - 10, engine.y + 20, 0.75, 1, True)
        else:
            hx, hy, moving = self._hero_pose()
            self.hero(surface, hx, hy, 0.9, self.facing, moving)


def _draw_path(surface, kind: str, tick: float, rail_left: int = 0) -> None:
    if kind == "sub":
        pygame.draw.rect(surface, (12, 74, 110), (rail_left, 300, 1280 - rail_left, 18))
        pygame.draw.rect(surface, (56, 189, 248), (rail_left, 304, 1280 - rail_left, 8))
        for i in range(rail_left, 1280, 48):
            bx = i + int((tick * 40 + i) % 20)
            by = 292 - (i // 40) % 3 * 4
            pygame.draw.circle(surface, (186, 230, 253), (bx, by), 3 + (i // 60) % 3, 2)
        return
    if kind == "ship":
        pygame.draw.rect(surface, (46, 16, 101), (rail_left, 300, 1280 - rail_left, 16))
        pygame.draw.rect(surface, (167, 139, 250), (rail_left, 304, 1280 - rail_left, 6))
        for i in range(rail_left, 1280, 40):
            pygame.draw.circle(surface, (250, 204, 21), (i + int(math.sin(tick + i) * 4), 296), 2)
        return
    pygame.draw.rect(surface, (120, 53, 15), (rail_left, 302, 1280 - rail_left, 14))
    pygame.draw.rect(surface, (161, 98, 7), (rail_left, 304, 1280 - rail_left, 6))
    for tie in range(rail_left, 1280, 36):
        pygame.draw.rect(surface, (92, 64, 40), (tie, 298, 22, 8), border_radius=2)


def _slot_label(surface, fonts, rect, label, ghost=None):
    slot = pygame.Rect(0, 0, rect.w - 28, 44)
    slot.midbottom = (rect.centerx, rect.bottom - 8)
    pygame.draw.rect(surface, (254, 249, 195), slot, border_radius=10)
    pygame.draw.rect(surface, WHITE, slot, 2, border_radius=10)
    if label:
        text(surface, fonts, label, fit_size(fonts, label, slot.w - 10, 32, 14), slot.center, INK, None, "center")
    elif ghost:
        text(surface, fonts, ghost, fit_size(fonts, ghost, slot.w - 10, 32, 14), slot.center, (148, 163, 184), None, "center")


def _draw_wagon(surface, fonts, rect, color, label, ghost=None, kind: str = "train"):
    sprite_name = {"sub": "sub_wagon", "ship": "ship_wagon"}.get(kind, "train_wagon")
    sprite = _train_sprite(sprite_name, (rect.w + 28, rect.h + 52))
    if sprite is not None:
        surface.blit(sprite, sprite.get_rect(midbottom=(rect.centerx, rect.bottom + 22)))
        _slot_label(surface, fonts, rect, label, ghost)
        return
    if kind == "sub":
        body = pygame.Rect(rect.x, rect.y + 18, rect.w, rect.h - 10)
        pygame.draw.ellipse(surface, mix((14, 116, 144), INK, 0.2), body.move(0, 4))
        pygame.draw.ellipse(surface, mix((56, 189, 248), WHITE, 0.15), body)
        pygame.draw.ellipse(surface, WHITE, body, 3)
        _slot_label(surface, fonts, rect, label, ghost)
        return
    if kind == "ship":
        body = pygame.Rect(rect.x + 4, rect.y + 22, rect.w - 8, rect.h - 20)
        round_box(surface, body.move(0, 3), mix((76, 29, 149), INK, 0.35), None, 18, 0)
        round_box(surface, body, mix((124, 58, 237), WHITE, 0.12), WHITE, 18, 3)
        _slot_label(surface, fonts, rect, label, ghost)
        return
    body = rect.inflate(-4, -8)
    round_box(surface, body.move(0, 4), mix(color, INK, 0.45), None, 16, 0)
    round_box(surface, body, mix(color, WHITE, 0.18), WHITE, 16, 3)
    window = pygame.Rect(body.x + 12, body.y + 12, body.w - 24, 28)
    pygame.draw.rect(surface, (186, 230, 253), window, border_radius=8)
    pygame.draw.rect(surface, WHITE, window, 2, border_radius=8)
    if label:
        text(surface, fonts, label, fit_size(fonts, label, body.w - 16, 36, 16), (body.centerx, body.y + 72), WHITE, INK, "center")
    elif ghost:
        text(surface, fonts, ghost, fit_size(fonts, ghost, body.w - 16, 36, 16), (body.centerx, body.y + 72), (148, 163, 184), None, "center")
    for wheel in (body.x + 28, body.right - 28):
        pygame.draw.circle(surface, (15, 23, 42), (wheel, body.bottom + 12), 16)
        pygame.draw.circle(surface, (100, 116, 139), (wheel, body.bottom + 12), 16, 3)
        pygame.draw.circle(surface, (226, 232, 240), (wheel, body.bottom + 12), 5)


def _draw_engine(surface, engine, tick, kind: str = "train"):
    sprite_name = {"sub": "sub_engine", "ship": "ship_engine"}.get(kind, "train_engine")
    sprite = _train_sprite(sprite_name, (engine.w + 56, engine.h + 48))
    if sprite is not None:
        dest = sprite.get_rect(midbottom=(engine.centerx + 8, engine.bottom + 18))
        surface.blit(sprite, dest)
        if kind == "sub":
            for bubble in range(3):
                age = (tick * 1.5 + bubble * 0.3) % 1.0
                pygame.draw.circle(
                    surface, (186, 230, 253),
                    (dest.x + 24 - int(age * 18), dest.centery + int(math.sin(tick + bubble) * 6)),
                    max(3, int(7 * (1 - age))), 2,
                )
        elif kind == "ship":
            for flame in range(3):
                age = (tick * 2.0 + flame * 0.25) % 1.0
                pygame.draw.circle(
                    surface, (251, 146, 60) if flame % 2 == 0 else (250, 204, 21),
                    (dest.x + 8 - int(age * 16), dest.centery + flame * 5 - 5),
                    max(4, int(9 * (1 - age))),
                )
        else:
            for puff in range(3):
                age = (tick * 1.4 + puff * 0.35) % 1.0
                pygame.draw.circle(
                    surface, (226, 232, 240),
                    (dest.x + int(dest.w * 0.28) + int(math.sin(tick + puff) * 6), dest.y + 18 - int(age * 30)),
                    max(4, int(9 * (1 - age * 0.5))),
                )
        return
    boiler = pygame.Rect(engine.x + 10, engine.y + 28, engine.w - 20, engine.h - 40)
    round_box(surface, boiler.move(0, 4), (127, 29, 29), None, 18, 0)
    round_box(surface, boiler, (220, 38, 38), WHITE, 18, 3)
    cab = pygame.Rect(engine.right - 58, engine.y + 8, 50, 70)
    round_box(surface, cab, (185, 28, 28), WHITE, 12, 3)
    pygame.draw.rect(surface, (186, 230, 253), cab.inflate(-14, -24).move(0, -6), border_radius=6)
    chimney = pygame.Rect(engine.x + 28, engine.y - 8, 22, 40)
    pygame.draw.rect(surface, (30, 41, 59), chimney, border_radius=4)
    pygame.draw.ellipse(surface, (71, 85, 105), (chimney.x - 4, chimney.y - 8, chimney.w + 8, 16))
    for puff in range(3):
        age = (tick * 1.4 + puff * 0.35) % 1.0
        pygame.draw.circle(surface, (226, 232, 240),
                           (chimney.centerx + int(math.sin(tick + puff) * 6), chimney.y - int(12 + age * 36)),
                           max(4, int(10 * (1 - age * 0.5))))
    nose = pygame.Rect(engine.x - 8, boiler.centery - 16, 28, 32)
    pygame.draw.ellipse(surface, (250, 204, 21), nose)
    pygame.draw.ellipse(surface, WHITE, nose, 2)
    for wheel in (engine.x + 36, engine.x + 78, engine.right - 34):
        pygame.draw.circle(surface, (15, 23, 42), (wheel, boiler.bottom + 10), 18)
        pygame.draw.circle(surface, (100, 116, 139), (wheel, boiler.bottom + 10), 18, 3)
        pygame.draw.circle(surface, GOLD, (wheel, boiler.bottom + 10), 6)


MECHANICS = {
    "carry": CarryMechanic,
    "bubbles": BubblesMechanic,
    "pick": PickMechanic,
    "trace": TraceMechanic,
    "ladder": LadderMechanic,
    "platform": PlatformMechanic,
    "forge": ForgeMechanic,
    "rhythm": RhythmMechanic,
    "sequence": SequenceMechanic,
}
