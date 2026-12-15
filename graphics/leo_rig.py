"""Animação do Léo.

Andar e correr são animados por partes (como em jogos 2D profissionais): o corpo
e as duas pernas saem de leo_w<N>_stand (tools/cortar_pernas.py) e cada perna gira
no próprio quadril. O pé de apoio fica preso ao chão e vai para trás enquanto o
outro sobe e avança; o corpo sobe e desce no ritmo do passo. Nada é espelhado,
então o pé sempre aponta para onde o Léo vai. No espaço (mundo 5) ele voa: as
pernas ficam soltas e as chamas dos propulsores crescem com o movimento.

Os desenhos (tools/importar_leo.py) olham para a esquerda; facing >= 0 espelha.
Cada quadro montado ou transformado fica em cache (LRU), então na TV Box o ciclo
de passo quase só reaproveita superfícies prontas.
"""

from __future__ import annotations

import json
import math
import random
from collections import OrderedDict

import pygame

from config import is_constrained

POSES = ("stand", "wave", "jump", "heart", "kiss")
REF_HEIGHT = 528   # altura de leo_w1_stand.png
UNIT_HEIGHT = 118  # altura na tela com scale=1

EMOTES = ("tchau", "beijo", "danca", "coracao", "sorriso", "rodopio", "cambalhota", "mortal")
LENGTH = {
    "tchau": 1.6, "beijo": 1.8, "danca": 2.4, "coracao": 2.0,
    "sorriso": 1.3, "rodopio": 1.0, "cambalhota": 1.0, "mortal": 1.05,
}
# durante estas o Léo não anda: ele está no ar
LOCKED = {"rodopio", "cambalhota", "mortal"}
FLIP_TRAVEL = {"cambalhota": 72.0, "mortal": -58.0}
TURN = 0.2
KICK = 0.16      # antecipação ao começar a andar: agacha um tiquinho e sai
LEAN_SPRING = (110.0, 11.0)  # rigidez e amortecimento da inclinação (balança um pouco ao frear)
TRAMP_HEIGHT = 74.0  # alto o bastante para ser pulo, sem cobrir as plaquinhas das sílabas
# distância percorrida (scale=1) num ciclo completo: dois passos
STRIDE = 100.0
RUN_STRIDE = 140.0
# passada em comprimentos de perna: alcance do pé, altura do pé no ar, sobe-e-desce
# do corpo, fração do ciclo com o pé no chão (correr < 0.5 = os dois pés no ar) e balanço
WALK = {"reach": 0.8, "lift": 0.38, "bob": 0.12, "duty": 0.56, "sway": 2.5}
RUN = {"reach": 1.05, "lift": 0.6, "bob": 0.22, "duty": 0.4, "sway": 4.0}
HEART = (244, 63, 94)
PINK = (251, 113, 133)
DUST = {1: (161, 128, 92), 2: (186, 230, 253), 3: (241, 245, 249), 4: (217, 180, 110), 5: (196, 181, 253)}
FLAME = ((56, 189, 248, 140), (125, 211, 252, 210), (240, 249, 255, 255))

_SOURCE: dict = {}
_SCALED: dict = {}
_POSED: OrderedDict = OrderedDict()
_LEGS: OrderedDict = OrderedDict()
_BUILT: OrderedDict = OrderedDict()
_GLYPHS: dict = {}
_PARTS: dict | None = None


# ------------------------------------------------------------------ imagens
def _source(name: str):
    if name not in _SOURCE:
        from graphics.art import _path

        path = _path(name)
        image = None
        if path is not None:
            try:
                image = pygame.image.load(str(path))
                try:
                    image = image.convert_alpha()
                except pygame.error:
                    pass
            except pygame.error:
                image = None
        _SOURCE[name] = image
    return _SOURCE[name]


def _scaled(name: str, factor: float):
    key = (name, round(factor * 400))
    frame = _SCALED.get(key)
    if frame is None:
        source = _source(name)
        if source is None:
            return None
        size = (max(1, round(source.get_width() * factor)), max(1, round(source.get_height() * factor)))
        frame = pygame.transform.smoothscale(source, size)
        if len(_SCALED) > 48:
            _SCALED.pop(next(iter(_SCALED)))
        _SCALED[key] = frame
    return frame


def _lru(cache: OrderedDict, key, limit: int, build):
    frame = cache.get(key)
    if frame is not None:
        cache.move_to_end(key)
        return frame
    frame = build()
    cache[key] = frame
    if len(cache) > limit:
        cache.popitem(last=False)
    return frame


def _transform(key, frame, flip: bool, sx: float, sy: float, angle: float):
    """Quadro espelhado, achatado e girado — quantizado para reaproveitar o cache."""
    sx, sy = round(sx, 2), round(sy, 2)
    # graus inteiros deixam o balanço macio; na TV Box, de 2 em 2 para caber no cache
    step = 2 if is_constrained() else 1
    angle = round(angle / step) * step % 360 if abs(angle) >= 0.5 else 0

    def build():
        image = frame
        if flip:
            image = pygame.transform.flip(image, True, False)
        if sx != 1.0 or sy != 1.0:
            size = (max(1, round(image.get_width() * sx)), max(1, round(image.get_height() * sy)))
            scaler = pygame.transform.scale if is_constrained() else pygame.transform.smoothscale
            image = scaler(image, size)
        if angle:
            image = pygame.transform.rotozoom(image, angle, 1.0)
        return image

    return _lru(_POSED, (key, flip, sx, sy, angle), 120, build)


def has_sprites(world: int) -> bool:
    return _source(f"leo_w{world}_stand") is not None


def _parts(world: int) -> dict | None:
    """Quadris e pernas de tools/cortar_pernas.py; sem eles o Léo anda com o desenho inteiro."""
    global _PARTS
    if _PARTS is None:
        from graphics.art import ART_DIR

        try:
            _PARTS = json.loads((ART_DIR / "leo_parts.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _PARTS = {}
    info = _PARTS.get(str(world))
    if not info or _source(f"leo_w{world}_body") is None:
        return None
    return info


def _shadow(width: int, height: int):
    key = ("shadow", width, height)
    sheet = _GLYPHS.get(key)
    if sheet is None:
        sheet = pygame.Surface((width, height), pygame.SRCALPHA)
        for i in range(4):
            box = pygame.Rect(0, 0, width - i * width // 6, height - i * height // 6)
            box.center = (width // 2, height // 2)
            pygame.draw.ellipse(sheet, (8, 12, 24, 40), box)
        _GLYPHS[key] = sheet
    return sheet


def _glyph(kind: str, size: int, color) -> pygame.Surface:
    """Coração, nota musical, brilho e poeira desenhados em 2x e reduzidos (bordas lisas)."""
    size = max(4, int(size))
    key = (kind, size, color)
    sheet = _GLYPHS.get(key)
    if sheet is not None:
        return sheet
    big = size * 2
    art = pygame.Surface((big, big), pygame.SRCALPHA)
    c = big / 2
    if kind == "heart":
        r = big * 0.27
        shape = [(c - big * 0.47, c - big * 0.08), (c + big * 0.47, c - big * 0.08), (c, c + big * 0.42)]
        dark = tuple(max(0, v - 70) for v in color)
        for tone, grow in ((dark, 2), (color, 0)):
            pygame.draw.circle(art, tone, (c - r * 0.92, c - big * 0.12), r + grow)
            pygame.draw.circle(art, tone, (c + r * 0.92, c - big * 0.12), r + grow)
            pygame.draw.polygon(art, tone, [(x, y + (grow if y > c else 0)) for x, y in shape])
        pygame.draw.circle(art, (255, 255, 255, 200), (c - r * 1.05, c - big * 0.2), max(2, r * 0.32))
    elif kind == "note":
        pygame.draw.ellipse(art, color, (c - big * 0.36, c + big * 0.08, big * 0.36, big * 0.26))
        pygame.draw.line(art, color, (c - big * 0.02, c + big * 0.2), (c - big * 0.02, c - big * 0.4), max(2, big // 12))
        pygame.draw.polygon(art, color, [(c - big * 0.02, c - big * 0.42), (c + big * 0.34, c - big * 0.24),
                                         (c + big * 0.34, c - big * 0.1), (c - big * 0.02, c - big * 0.26)])
    elif kind == "spark":
        arm, waist = big * 0.48, big * 0.12
        points = []
        for index in range(8):
            radius = arm if index % 2 == 0 else waist
            angle = index * math.pi / 4 - math.pi / 2
            points.append((c + math.cos(angle) * radius, c + math.sin(angle) * radius))
        pygame.draw.polygon(art, color, points)
        pygame.draw.circle(art, (255, 255, 255), (c, c), big * 0.1)
    else:  # poeira
        for ring in range(4):
            pygame.draw.circle(art, (*color, 70), (c, c), big * (0.5 - ring * 0.1))
    sheet = pygame.transform.smoothscale(art, (size, size))
    _GLYPHS[key] = sheet
    return sheet


def _faded(glyph: pygame.Surface, fade: float) -> pygame.Surface:
    """Cópia com transparência: o cache nunca é alterado (set_alpha(None) apagaria o fundo)."""
    if fade >= 0.99:
        return glyph
    copy = glyph.copy()
    copy.set_alpha(int(255 * max(0.0, fade)))
    return copy


def _ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _approach(value: float, target: float, rate: float) -> float:
    if value < target:
        return min(target, value + rate)
    return max(target, value - rate)


def _rotate_about(offset_x: float, offset_y: float, degrees: float) -> tuple[float, float]:
    """Gira um deslocamento como o pygame gira a imagem (anti-horário na tela)."""
    rad = math.radians(degrees)
    return (offset_x * math.cos(rad) + offset_y * math.sin(rad),
            -offset_x * math.sin(rad) + offset_y * math.cos(rad))


# ------------------------------------------------------------------ passada
def gait(phase: float, amount: float, run: float) -> dict:
    """Pés (avanço, altura) em comprimentos de perna, subida do corpo e balanço.

    Cada pé passa `duty` do ciclo apoiado (vai de +alcance a -alcance em linha reta,
    acompanhando o chão) e o resto no ar (volta para a frente num arco). Andando,
    o corpo fica mais alto quando a perna de apoio está em pé; correndo, mais baixo
    no apoio e mais alto no voo, como uma mola.
    """
    p = {key: WALK[key] + (RUN[key] - WALK[key]) * run for key in WALK}
    duty = p["duty"]
    feet = []
    for offset in (0.0, 0.5):
        u = (phase + offset) % 1.0
        if u < duty:
            t = u / duty
            fwd, lift = p["reach"] * (1 - 2 * t), 0.0
        else:
            t = (u - duty) / (1 - duty)
            fwd = p["reach"] * (2 * _ease(t) - 1)
            # o pé sobe rápido e pousa devagar, sem bater no chão
            lift = p["lift"] * math.sin(math.pi * t ** 0.8)
        feet.append((fwd * amount, lift * amount))
    wave = math.cos(4 * math.pi * (phase - duty / 2))
    bob = p["bob"] * amount * ((0.5 + 0.5 * wave) * (1 - run) + (0.5 - 0.5 * wave) * run)
    return {"feet": feet, "bob": bob, "sway": p["sway"] * amount * math.sin(math.tau * phase)}


def fly_pose(time: float, forward: float, rise: float, thrust: float) -> dict:
    """Pernas soltas no espaço: vão para trás quando ele avança e encolhem quando desce."""
    feet = []
    for index, shift in enumerate((0.0, 1.9)):
        dangle = math.sin(time * 2.4 + shift) * 0.1
        tuck = 0.12 + 0.3 * max(0.0, -rise) + index * 0.04
        feet.append((-0.45 * max(-1.0, min(1.3, forward)) + dangle, tuck))
    return {"feet": feet, "bob": 0.0, "sway": math.sin(time * 1.3) * 2.0, "thrust": thrust}


def _flame(canvas, x: float, y: float, dx: float, dy: float, length: float, width: float, flicker: float) -> None:
    px, py = -dy, dx
    for color, lk, wk in zip(FLAME, (1.0, 0.72, 0.42), (1.0, 0.62, 0.32)):
        tip = length * lk * flicker
        w = width * wk
        pygame.draw.polygon(canvas, color, [
            (x + px * w, y + py * w),
            (x + dx * tip * 0.45 + px * w * 0.85, y + dy * tip * 0.45 + py * w * 0.85),
            (x + dx * tip, y + dy * tip),
            (x + dx * tip * 0.45 - px * w * 0.85, y + dy * tip * 0.45 - py * w * 0.85),
            (x - px * w, y - py * w),
        ])


def _leg_image(world: int, name: str, factor: float, angle: float):
    angle = round(angle / 2) * 2
    base = _scaled(f"leo_w{world}_leg_{name}", factor)
    if base is None:
        return None
    if not angle:
        return base
    return _lru(_LEGS, (world, name, round(factor * 400), angle), 80,
                lambda: pygame.transform.rotozoom(base, angle, 1.0))


def _compose(world: int, factor: float, legs: dict, flicker: float = 1.0):
    """Corpo + pernas na pose pedida. Devolve (quadro, chave, altura dos pés no quadro)."""
    info = _parts(world)
    W, H = info["size"]
    mx, top, bottom = round(W * factor * 0.3), round(H * factor * 0.08), round(H * factor * 0.34)
    feet = tuple((round(f, 2), round(l, 2)) for f, l in legs["feet"])
    bob, sway = round(legs.get("bob", 0.0), 2), round(legs.get("sway", 0.0))
    thrust = round(legs.get("thrust", 0.0) * flicker, 1)
    key = ("built", world, round(factor * 400), feet, bob, sway, thrust)

    def build():
        body = _scaled(f"leo_w{world}_body", factor)
        canvas = pygame.Surface((round(W * factor) + 2 * mx, round(H * factor) + top + bottom), pygame.SRCALPHA)
        reach = sum(leg["length"] for leg in info["legs"]) / len(info["legs"])
        lift_body = bob * reach
        placed = []
        for leg, (fwd, up) in zip(info["legs"], feet):
            hx, hy = leg["hip"]
            length = leg["length"]
            extra = hy - leg["top"]
            hip = (hx, hy - lift_body)
            # o desenho olha para a esquerda: ir para a frente é ir para -x
            foot = [hx - fwd * reach, hy + length - up * reach]
            vx, vy = foot[0] - hip[0], foot[1] - hip[1]
            dist = math.hypot(vx, vy) or 1.0
            longest = length + 0.8 * extra
            if dist > longest:
                foot = [hip[0] + vx * longest / dist, hip[1] + vy * longest / dist]
                vx, vy, dist = foot[0] - hip[0], foot[1] - hip[1], longest
            ux, uy = vx / dist, vy / dist
            angle = math.degrees(math.atan2(ux, uy))
            pivot = (foot[0] - ux * length, foot[1] - uy * length)
            placed.append((leg, angle, pivot, foot, (ux, uy)))
        if thrust:
            for leg, _angle, _pivot, foot, (ux, uy) in placed:
                fx, fy = mx + foot[0] * factor, top + foot[1] * factor
                _flame(canvas, fx - ux * 6 * factor, fy - uy * 6 * factor, ux, uy,
                       thrust * reach * 0.8 * factor, reach * 0.2 * factor, 1.0)
        for leg, angle, pivot, _foot, _dir in placed:
            image = _leg_image(world, leg["name"], factor, angle)
            if image is None:
                continue
            base = _scaled(f"leo_w{world}_leg_{leg['name']}", factor)
            ox = (leg["hip"][0] - leg["left"]) * factor - base.get_width() / 2
            oy = (leg["hip"][1] - leg["top"]) * factor - base.get_height() / 2
            rx, ry = _rotate_about(ox, oy, round(angle / 2) * 2)
            center = (mx + pivot[0] * factor - rx, top + pivot[1] * factor - ry)
            canvas.blit(image, image.get_rect(center=(round(center[0]), round(center[1]))))
        hips = sum(leg["hip"][0] for leg in info["legs"]) / len(info["legs"])
        hip_y = info["hip_y"]
        if sway and not is_constrained():
            turned = pygame.transform.rotozoom(body, sway, 1.0)
            ox = hips * factor - body.get_width() / 2
            oy = hip_y * factor - body.get_height() / 2
            rx, ry = _rotate_about(ox, oy, sway)
            center = (mx + hips * factor - rx, top + (hip_y - lift_body) * factor - ry)
            canvas.blit(turned, turned.get_rect(center=(round(center[0]), round(center[1]))))
        else:
            canvas.blit(body, (mx, round(top - lift_body * factor)))
        return canvas

    frame = _lru(_BUILT, key, 48, build)
    return frame, key, top + H * factor


# ------------------------------------------------------------------ desenho
def render(surface, world, frame, x, y, s, flip, sx=1.0, sy=1.0, angle=0.0, lift=0.0, pivot=0.0,
           dx=0.0, shadow=True, support=False, tick=0.0, legs=None) -> bool:
    """(x, y) segue o draw_hero: os pés ficam em y + 40*s; lift sobe o corpo.
    Com `legs` (gait/fly_pose) o Léo é montado por partes; senão usa o desenho `frame`."""
    factor = UNIT_HEIGHT * s / REF_HEIGHT
    stand = _scaled(f"leo_w{world}_stand", factor)
    if stand is None:
        return False
    if legs is not None and _parts(world) is not None:
        flicker = 0.85 + 0.3 * random.random() if legs.get("thrust") else 1.0
        built, key, feet_y = _compose(world, factor, legs, flicker)
        image = _transform(key, built, flip, sx, sy, angle)
        body_h = stand.get_height() * sy
        # centro do quadro em relação aos pés, antes de girar
        below = (built.get_height() / 2 - feet_y) * sy
    else:
        base = _scaled(f"leo_w{world}_{frame}", factor)
        if base is None:
            base, frame = stand, "stand"
        image = _transform((f"leo_w{world}_{frame}", round(factor * 400)), base, flip, sx, sy, angle)
        body_h = base.get_height() * sy
        below = -body_h / 2
    ground = y + 40 * s
    feet = (x + dx, ground - lift)
    if shadow and world != 5:
        shrink = max(0.35, 1.0 - max(0.0, lift) / (170 * s))
        sw, sh = max(8, int(stand.get_width() * 0.62 * shrink)), max(6, int(14 * s * shrink))
        surface.blit(_shadow(sw, sh), (int(x + dx - sw / 2), int(ground - sh / 2)))
    # giro em torno do pivô (0 = pés, 0.5 = meio do corpo)
    px, py = feet[0], feet[1] - pivot * body_h
    rx, ry = _rotate_about(0.0, below + pivot * body_h, angle)
    rect = image.get_rect(center=(int(round(px + rx)), int(round(py + ry))))
    bx, by = _rotate_about(0.0, -(0.5 - pivot) * body_h, angle)
    middle = (px + bx, py + by)
    if support:
        glow = max(6, int(10 * s + math.sin(tick * 7.2) * 2 * s))
        top = (int(middle[0]), int(middle[1] - body_h * 0.43))
        pygame.draw.circle(surface, (253, 224, 71), top, glow + int(6 * s), max(2, int(2 * s)))
    surface.blit(image, rect)
    if world == 2:
        from graphics.look import _bubbles

        _bubbles(surface, (int(middle[0]), int(middle[1] - body_h * 0.42)), s, tick * 60.0)
    return True


def static_frame(tick: float, moving: bool, world: int, pose: str | None):
    """Pose sem estado (cenas e cutscenes): (quadro, lift, sx, sy, pernas)."""
    if pose in POSES:
        return pose, 0.0, 1.0, 1.0, None
    if world == 5:
        hover = 6 + math.sin(tick * 3) * 6
        return "stand", hover, 1.0, 1.0, fly_pose(tick, 0.8 if moving else 0.0, 0.0, 0.95 if moving else 0.5)
    if not moving:
        breath = math.sin(tick * 2.6)
        return "stand", 0.0, 1 - breath * 0.01, 1 + breath * 0.015, None
    return "stand", 0.0, 1.0, 1.0, gait((tick * 2.6) % 1.0, 1.0, 0.0)


# ------------------------------------------------------------------ estado
class LeoRig:
    def __init__(self, world: int = 1, facing: int = 1):
        self.world = world
        self.facing = 1 if facing >= 0 else -1
        self.turn = 0.0
        self.x: float | None = None
        self.y = 0.0
        self.vx = self.vy = 0.0
        self.last_tick: float | None = None
        self.time = 0.0
        self.phase = 0.0
        self.walk_w = 0.0
        self.run_w = 0.0
        self.amount = 0.0
        self.thrust = 0.5
        self.settle = 0.0
        self.kick = 0.0
        self.lean = 0.0
        self.lean_v = 0.0
        self.forward = 0.0
        self.moving = False
        self.emote_name: str | None = None
        self.last_emote: str | None = None
        self.emote_t = 0.0
        self.emote_fired: set[str] = set()
        self.bag: list[str] = []
        self.shift = 0.0
        self.effects: list[dict] = []
        self.rng = random.Random()
        self.tramp: dict | None = None
        self.tramp_side = 1
        self.scale = 1.0

    # ------------------------------------------------ controle
    @property
    def busy(self) -> bool:
        return self.emote_name in LOCKED

    @property
    def bed_push(self) -> float:
        """Quanto a lona afunda (0–1) no agachar e na aterrissagem do trampolim."""
        jump = self.tramp
        if not jump:
            return 0.0
        if jump["state"] == "crouch":
            return _ease(jump["t"] / 0.09)
        if jump["state"] == "land":
            return math.sin(math.pi * min(1.0, jump["t"] / 0.16))
        return 0.0

    def emote(self, name: str | None = None) -> str | None:
        if self.busy or self.tramp:
            return None
        if name is None:
            if not self.bag:
                self.bag = list(EMOTES)
                self.rng.shuffle(self.bag)
                if self.bag[-1] == self.last_emote:
                    self.bag.insert(0, self.bag.pop())
            name = self.bag.pop()
        self.last_emote = name
        self.emote_name = name
        self.emote_t = 0.0
        self.emote_fired = set()
        return name

    def take_shift(self) -> float:
        """Deslocamento da cambalhota já concluída; quem move o Léo soma na posição."""
        shift, self.shift = self.shift, 0.0
        if shift and self.x is not None:
            self.x += shift
        return shift

    def bounce(self) -> None:
        """Um toque no trampolim: agacha e pula; toques no ar viram quiques seguidos."""
        self.emote_name = None
        jump = self.tramp
        if jump is None:
            self.tramp = {"state": "crouch", "t": 0.0, "queue": 0}
        elif jump["state"] == "land" and jump["t"] > 0.05:
            self._launch(jump["queue"])
        else:
            jump["queue"] = min(2, jump["queue"] + 1)

    def _launch(self, queue: int) -> None:
        self.tramp_side = -self.tramp_side
        self.tramp = {"state": "air", "t": 0.0, "queue": queue, "length": 0.42 if queue else 0.5}

    # ------------------------------------------------ passo do tempo
    def _follow(self, x: float, y: float, tick: float, s: float, running: bool, facing: int | None) -> None:
        dt = 0.0 if self.last_tick is None else max(0.0, min(0.1, tick - self.last_tick))
        self.last_tick = tick
        self.scale = s
        if self.x is None or dt <= 0.0:
            self.x, self.y = x, y
            return
        dx, dy = x - self.x, y - self.y
        step = math.hypot(dx, dy)
        if step > 90:
            self.vx = self.vy = 0.0
            step = 0.0
        else:
            k = min(1.0, dt * 14)
            self.vx += (dx / dt - self.vx) * k
            self.vy += (dy / dt - self.vy) * k
        self.x, self.y = x, y
        self._advance(dt, step, s, running, facing)

    def _advance(self, dt: float, step: float, s: float, running: bool, facing: int | None) -> None:
        self.time += dt
        speed = math.hypot(self.vx, self.vy)
        was = self.moving
        self.moving = speed > 26 * s and not self.tramp
        if self.emote_name and self.moving and not self.busy:
            self.emote_name = None
        want = self.facing
        if self.moving and abs(self.vx) > 14 * s:
            want = 1 if self.vx > 0 else -1
        elif not self.moving and facing is not None and not self.emote_name:
            want = 1 if facing >= 0 else -1
        if want != self.facing and not self.busy:
            self.facing = want
            self.turn = TURN
        self.turn = max(0.0, self.turn - dt)
        self.walk_w = _approach(self.walk_w, 1.0 if self.moving else 0.0, dt * (8 if self.moving else 6))
        self.run_w = _approach(self.run_w, 1.0 if (self.moving and running) else 0.0, dt * 5)
        # passos menores quando ele anda devagar (começo e fim da caminhada)
        self.amount = _approach(self.amount, max(0.45, min(1.0, speed / (150 * s))) if self.moving else 0.0, dt * 6)
        rise = -self.vy / (260 * s)
        want_thrust = 0.45 + 0.55 * min(1.0, speed / (220 * s)) + 0.5 * max(0.0, rise) - 0.25 * max(0.0, -rise)
        want_thrust += 0.3 * self.run_w
        self.thrust = _approach(self.thrust, max(0.25, min(1.6, want_thrust)), dt * 4)
        if self.moving:
            if not was and not self.emote_name:
                self.kick = KICK
            stride = (STRIDE + (RUN_STRIDE - STRIDE) * self.run_w) * s
            before = self.phase
            self.phase = (self.phase + step / stride) % 1.0
            if self.world != 5 and int(before * 2) != int(self.phase * 2):
                if self.run_w > 0.5:
                    self._spawn_burst("dust", 2, -self.facing * 10 * s, 0, 40)
                elif self.world in (1, 3, 4) and not is_constrained():
                    # passinho: uma nuvem bem leve onde o pé pousou
                    self._spawn("dust", -self.facing * 6 * s, 40 * s, -self.facing * 12, -6, 0.4, 9 * s,
                                DUST.get(self.world, DUST[1]))
        elif was:
            self.settle = 0.22
        self.settle = max(0.0, self.settle - dt)
        self.kick = max(0.0, self.kick - dt)
        self._advance_lean(dt, s)
        self._advance_emote(dt, s)
        self._advance_tramp(dt)
        self._advance_effects(dt)

    def _advance_lean(self, dt: float, s: float) -> None:
        """Inclinação numa mola: vai para a frente ao andar, joga o corpo ao arrancar e
        balança para trás ao frear antes de se aprumar (como um desenho animado)."""
        forward = self.vx * self.facing
        accel = (forward - self.forward) / dt if dt > 0 else 0.0
        self.forward = forward
        target = (2.5 + 5 * self.run_w) * self.walk_w
        target += max(-6.0, min(5.0, accel / (900 * s) * 4))
        if self.tramp or self.busy:
            target = 0.0
        stiff, damp = LEAN_SPRING
        self.lean_v += ((target - self.lean) * stiff - self.lean_v * damp) * dt
        self.lean += self.lean_v * dt
        self.lean = max(-9.0, min(12.0, self.lean))

    def _advance_emote(self, dt: float, s: float) -> None:
        name = self.emote_name
        if not name:
            return
        self.emote_t += dt
        t = self.emote_t
        if name == "beijo" and t > 0.42:
            self._fire_once("kiss", lambda: self._spawn_kiss(s))
        elif name == "coracao":
            beat = int(t / 0.28)
            self._fire_once(f"h{beat}", lambda: self._spawn("heart", self.rng.uniform(-30, 30) * s, -105 * s,
                                                                    self.rng.uniform(-12, 12), -60, 1.1, 18 * s, HEART))
        elif name == "danca":
            beat = int(t / 0.6)
            self._fire_once(f"n{beat}", lambda: self._spawn("note", self.rng.choice((-1, 1)) * 38 * s, -80 * s,
                                                                    self.rng.uniform(-20, 20), -55, 1.2, 20 * s, (253, 224, 71)))
        elif name == "sorriso":
            hop = int(t / 0.6)
            self._fire_once(f"s{hop}", lambda: self._spawn_burst("spark", 4, 0, -70 * s, 90))
        elif name == "rodopio":
            self._fire_once("whirl", lambda: self._spawn_burst("spark", 6, 0, -40 * s, 110))
        elif name in FLIP_TRAVEL:
            self._fire_once("off", lambda: self._spawn_burst("dust", 5, 0, 0, 70))
            if t > LENGTH[name] * 0.82:
                self._fire_once("land", lambda: self._spawn_burst("dust", 6, self._flip_dx(1.0, s), 0, 80))
        if t >= LENGTH[name]:
            if name in FLIP_TRAVEL:
                self.shift += self._flip_dx(1.0, s)
            self.emote_name = None

    def _advance_tramp(self, dt: float) -> None:
        jump = self.tramp
        if not jump:
            return
        jump["t"] += dt
        if jump["state"] == "crouch" and jump["t"] >= 0.09:
            self._launch(jump["queue"])
        elif jump["state"] == "air" and jump["t"] >= jump["length"]:
            self.tramp = {"state": "land", "t": 0.0, "queue": jump["queue"]}
            self._spawn_burst("spark", 3, 0, 0, 70)
        elif jump["state"] == "land":
            if jump["queue"] and jump["t"] >= 0.07:
                self._launch(jump["queue"] - 1)
            elif jump["t"] >= 0.16:
                self.tramp = None

    def _advance_effects(self, dt: float) -> None:
        alive = []
        for fx in self.effects:
            fx["age"] += dt
            if fx["age"] >= fx["life"]:
                continue
            fx["x"] += fx["vx"] * dt
            fx["y"] += fx["vy"] * dt
            if fx["kind"] == "dust":
                fx["vy"] -= 20 * dt
            alive.append(fx)
        self.effects = alive[-40:]

    def _fire_once(self, key: str, action) -> None:
        if key not in self.emote_fired:
            self.emote_fired.add(key)
            action()

    def _spawn(self, kind, ox, oy, vx, vy, life, size, color, grow=0.0):
        self.effects.append({"kind": kind, "x": (self.x or 0) + ox, "y": self.y + oy, "vx": vx, "vy": vy,
                             "age": 0.0, "life": life, "size": size, "color": color, "grow": grow})

    def _spawn_burst(self, kind: str, count: int, ox: float, oy: float, speed: float) -> None:
        s = self.scale
        color = DUST.get(self.world, DUST[1]) if kind == "dust" else (253, 224, 71)
        for index in range(count):
            angle = math.pi + (index + 0.5) / count * math.pi if kind == "dust" else self.rng.uniform(0, math.tau)
            self._spawn(kind, ox + math.cos(angle) * 8 * s, oy + 40 * s if kind == "dust" else oy,
                        math.cos(angle) * speed, math.sin(angle) * speed * (0.4 if kind == "dust" else 1.0),
                        0.45 if kind == "dust" else 0.6, (16 if kind == "dust" else 12) * s, color)

    def _spawn_kiss(self, s: float) -> None:
        self._spawn("heart", self.facing * 24 * s, -12 * s, self.facing * 70, -70, 1.2, 16 * s, HEART, grow=46 * s)
        for _ in range(3):
            self._spawn("heart", self.facing * 20 * s, -10 * s, self.facing * self.rng.uniform(30, 90),
                        self.rng.uniform(-90, -40), 1.0, 10 * s, PINK)

    def _flip_dx(self, u: float, s: float) -> float:
        return self.facing * FLIP_TRAVEL.get(self.emote_name or "", 0.0) * s * u

    # ------------------------------------------------ pose
    def _pose(self, s: float):
        """(quadro, lift, sx, sy, ângulo, pivô, dx, espelhado, pernas)."""
        facing = self.facing
        frame, lift, sx, sy, angle, pivot, dx = "stand", 0.0, 1.0, 1.0, 0.0, 0.0, 0.0
        legs = None
        breath = math.sin(self.time * 2.6)
        if self.world == 5:
            lift = (7 + math.sin(self.time * 1.9) * 5) * s
            forward = self.vx * facing / (260 * s)
            legs = fly_pose(self.time, forward, -self.vy / (260 * s), self.thrust)
            # inclina para onde voa, como quem é empurrado pelos propulsores
            angle = math.sin(self.time * 1.3) * 2 - facing * max(-6.0, min(14.0, forward * 11))
        elif self.world == 2:
            lift = (3 + math.sin(self.time * 1.6) * 3) * s
        w = self.walk_w if self.world != 5 else 0.0
        # parado: respira e transfere o peso de um pé para o outro, bem de leve
        sx, sy = 1 - breath * 0.01 * (1 - w), 1 + breath * 0.015 * (1 - w)
        if self.world != 5:
            angle += math.sin(self.time * 1.7) * 1.2 * (1 - w)
            angle += -facing * self.lean
        if w > 0.01:
            legs = gait(self.phase, self.amount * w, self.run_w)
            # achata no pouso do pé e estica quando passa por cima da perna
            peak = WALK["bob"] + (RUN["bob"] - WALK["bob"]) * self.run_w
            high = legs["bob"] / max(1e-6, peak * self.amount * w) if self.amount * w > 0.01 else 0.5
            stretch = w * (0.022 * high - 0.034 * (1 - high)) * (1 + 0.5 * self.run_w)
            sy *= 1 + stretch
            sx *= 1 - stretch * 0.7
        if self.kick > 0:
            u = math.sin(math.pi * (1 - self.kick / KICK))
            sy *= 1 - 0.07 * u
            sx *= 1 + 0.05 * u
        if self.settle > 0:
            u = math.sin(math.pi * (1 - self.settle / 0.22))
            sy *= 1 - 0.06 * u
            sx *= 1 + 0.04 * u
        if self.tramp:
            frame, lift, sx, sy, angle = self._tramp_pose(s)
            legs = None
        elif self.emote_name:
            pose = self._emote_pose(s, frame, lift, sx, sy, angle, legs)
            frame, lift, sx, sy, angle, pivot, dx, facing, legs = pose
        if self.turn > 0:
            k = self.turn / TURN
            sx *= max(0.3, abs(math.cos(math.pi * (1 - k))))
            # vira com um pulinho, em vez de só espelhar
            if not self.tramp and not self.emote_name:
                lift += math.sin(math.pi * (1 - k)) * 6 * s
            if k > 0.5:
                facing = -facing
        # cambalhota terminada: até a posição ser somada, o Léo fica onde pousou
        dx += self.shift
        return frame, lift, sx, sy, angle, pivot, dx, facing >= 0, legs

    def _tramp_pose(self, s: float):
        jump = self.tramp
        t = jump["t"]
        if jump["state"] == "crouch":
            u = _ease(t / 0.09)
            return "stand", -6 * s * u, 1 + 0.12 * u, 1 - 0.18 * u, 0.0
        if jump["state"] == "land":
            u = math.sin(math.pi * min(1.0, t / 0.16))
            return "stand", -8 * s * u, 1 + 0.12 * u, 1 - 0.2 * u, 0.0
        u = min(1.0, t / jump["length"])
        height = 4 * u * (1 - u) * TRAMP_HEIGHT * s
        stretch = max(0.0, 1 - u / 0.25) * 0.14 - max(0.0, (u - 0.8) / 0.2) * 0.06
        frame = "jump" if 0.08 < u < 0.88 else "stand"
        return frame, height, 1 - stretch * 0.6, 1 + stretch, self.tramp_side * 7 * math.sin(math.pi * u)

    def _emote_pose(self, s, frame, lift, sx, sy, angle, legs):
        name, t = self.emote_name, self.emote_t
        length = LENGTH[name]
        env = _ease(min(t / 0.18, (length - t) / 0.18, 1.0))
        facing, pivot, dx = self.facing, 0.0, 0.0
        if name == "tchau":
            frame = "wave"
            angle += math.sin(t * math.tau * 2.2) * 6 * env
            lift += abs(math.sin(t * math.tau * 2.2)) * 2 * s
        elif name == "beijo":
            if t < 0.3:
                u = _ease(t / 0.3)
                angle += facing * 5 * u
                sy *= 1 - 0.04 * u
            else:
                frame = "kiss"
                push = math.exp(-((t - 0.5) / 0.12) ** 2)
                angle += -facing * 6 * push
                sx *= 1 + 0.04 * push
        elif name == "danca":
            beat, u = divmod(t / 0.3, 1.0)
            beat = int(beat)
            facing = facing if (beat // 2) % 2 == 0 else -facing
            kick = math.sin(math.pi * u) * env
            feet = [(0.0, 0.0), (0.0, 0.0)]
            feet[beat % 2] = (0.55 * kick, 0.5 * kick)
            legs = {"feet": feet, "bob": 0.1 * kick, "sway": (6 if beat % 2 else -6) * env,
                    "thrust": legs.get("thrust", 0.0) if legs else 0.0}
            lift += math.sin(math.pi * u) * 8 * s * env
            angle += (8 if beat % 2 else -8) * env
        elif name == "coracao":
            frame = "heart" if t > 0.12 else "stand"
            lift += abs(math.sin(t * math.tau * 1.2)) * 3 * s
            angle += math.sin(t * math.tau * 0.9) * 4 * env
        elif name == "sorriso":
            u = (t % 0.6) / 0.6
            airborne = 0.12 < u < 0.88
            frame = "jump" if airborne else "stand"
            hop = math.sin(math.pi * max(0.0, min(1.0, (u - 0.1) / 0.8)))
            lift += hop * 26 * s
            squash = 0.0 if airborne else math.sin(math.pi * (u / 0.12 if u < 0.12 else (1 - u) / 0.12))
            sy *= 1 - 0.12 * squash + 0.06 * hop * (1 - u)
            sx *= 1 + 0.08 * squash
        elif name == "rodopio":
            if t < 0.1 or t > 0.9:
                u = math.sin(math.pi * (t / 0.1 if t < 0.1 else (1 - t) / 0.1) / 2)
                sy *= 1 - 0.1 * u
                sx *= 1 + 0.08 * u
            else:
                u = _ease((t - 0.1) / 0.8)
                spin = u * 2 * math.tau
                sx *= max(0.12, abs(math.cos(spin)))
                facing = facing if math.cos(spin) >= 0 else -facing
                lift += math.sin(math.pi * (t - 0.1) / 0.8) * 24 * s
                frame = "jump" if 0.15 < u < 0.85 else "stand"
        elif name in FLIP_TRAVEL:
            crouch, land = 0.16, length * 0.82
            high = 95 if name == "cambalhota" else 112
            if t < crouch:
                u = _ease(t / crouch)
                sy *= 1 - 0.18 * u
                sx *= 1 + 0.1 * u
            elif t < land:
                u = (t - crouch) / (land - crouch)
                frame = "jump"
                pivot = 0.5
                lift += 4 * u * (1 - u) * high * s
                turn = 360 * _ease(u)
                angle = -facing * turn if name == "cambalhota" else facing * turn
                dx = self._flip_dx(_ease(u), s)
                sy *= 1 + 0.1 * max(0.0, 1 - u / 0.2)
            else:
                u = math.sin(math.pi * min(1.0, (t - land) / (length - land)))
                dx = self._flip_dx(1.0, s)
                sy *= 1 - 0.16 * u
                sx *= 1 + 0.1 * u
                angle = 0.0
        # no espaço o Léo parado continua com as pernas soltas e o fogo aceso
        if name != "danca" and (frame != "stand" or self.world != 5):
            legs = None
        return frame, lift, sx, sy, angle, pivot, dx, facing, legs

    # ------------------------------------------------ desenho
    def draw(self, surface, x: float, y: float, tick: float, scale: float = 1.0, facing: int | None = None,
             running: bool = False, support: bool = False, shadow: bool = True, world: int | None = None) -> bool:
        s = max(0.45, scale)
        if world is not None:
            self.world = world
        self._follow(x, y, tick, s, running, facing)
        frame, lift, sx, sy, angle, pivot, dx, flip, legs = self._pose(s)
        self._draw_effects(surface, s, behind=True)
        ok = render(surface, self.world, frame, x, y, s, flip, sx, sy, angle, lift, pivot, dx,
                    shadow, support, tick, legs)
        if ok and self.emote_name == "coracao":
            self._draw_held_heart(surface, x, y - lift, s)
        self._draw_effects(surface, s, behind=False)
        return ok

    def _draw_held_heart(self, surface, x, y, s) -> None:
        t = self.emote_t
        grow = _ease((t - 0.15) / 0.3) * _ease((LENGTH["coracao"] - t) / 0.25)
        if grow <= 0.02:
            return
        size = int(44 * s * grow * (1 + 0.12 * math.sin(t * 11)))
        if size < 6:
            return
        glyph = _glyph("heart", size, HEART)
        surface.blit(glyph, glyph.get_rect(center=(int(x), int(y - 108 * s))))

    def _draw_effects(self, surface, s, behind: bool) -> None:
        for fx in self.effects:
            if (fx["kind"] == "dust") != behind:
                continue
            u = fx["age"] / fx["life"]
            size = fx["size"] + fx["grow"] * _ease(u * 1.6)
            if fx["kind"] == "dust":
                size *= 0.6 + u
            fade = 1.0 if u < 0.6 else max(0.0, 1 - (u - 0.6) / 0.4)
            glyph = _faded(_glyph(fx["kind"], int(size), fx["color"]), fade)
            wobble = math.sin(fx["age"] * 7 + fx["life"] * 10) * 4 * s if fx["kind"] in ("heart", "note") else 0
            surface.blit(glyph, glyph.get_rect(center=(int(fx["x"] + wobble), int(fx["y"]))))
