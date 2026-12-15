"""Doutor Papaletras por frames de arte (walk + idles).

Caminhada: 4 frames sincronizados ao deslocamento (contato → passa → contato → passa).
Na espera do mapa: ações aleatórias. Diálogos: idle normal.
Todos os frames cabem no mesmo retângulo; meditar usa escala menor.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import pygame

from config import is_constrained

ART_DIR = Path(__file__).resolve().parents[1] / "assets" / "art"
_CACHE: dict[tuple, pygame.Surface] = {}

WALK_FRAMES = [f"papa_walk_{i}" for i in range(4)]
# pixels por ciclo completo (contato→passa→contato→passa)
WALK_CYCLE_PX = 40.0
# meditar ocupa mais o quadro — reduz para não parecer gigante
CLIP_HEIGHT_SCALE = {
    "meditate": 0.72,
    "nap": 0.92,
}
FIDGET_FRAMES = [f"papa_fidget_{i}" for i in range(4)]
ACTION_CLIPS = {
    "idle": (["papa_idle"], 0.9),
    "laugh": (["papa_laugh"], 0.55),
    "taunt": (["papa_taunt"], 0.6),
    "yawn": (["papa_yawn"], 0.7),
    "gloat": (["papa_gloat"], 0.6),
    "nap": (["papa_nap"], 1.0),
    "dance": (["papa_dance"], 0.35),
    "aim": (["papa_aim"], 0.7),
    "meditate": (["papa_meditate"], 1.0),
    "fidget": (FIDGET_FRAMES, 0.28),
    "walk": (WALK_FRAMES, 0.09),
}

WAIT_WEIGHTS = {
    "idle": 14,
    "fidget": 16,
    "laugh": 10,
    "taunt": 12,
    "yawn": 8,
    "gloat": 7,
    "nap": 9,
    "dance": 11,
    "aim": 10,
    "meditate": 8,
}


def _load_raw(name: str) -> pygame.Surface | None:
    for candidate in (ART_DIR / f"{name}.png", ART_DIR / "papaletras.png"):
        if not candidate.exists():
            continue
        try:
            image = pygame.image.load(str(candidate))
            if pygame.display.get_surface() is not None:
                image = image.convert_alpha()
            return image
        except pygame.error:
            return None
    return None


def _fitted(name: str, height: int, flip: bool) -> pygame.Surface | None:
    """Escala o sprite para caber num canvas fixo — todos os humores com o mesmo tamanho."""
    key = ("fit", name, int(height), flip)
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    source = _load_raw(name)
    if source is None:
        return None
    box_h = max(8, int(height))
    box_w = max(8, int(height * 0.78))
    sw, sh = source.get_size()
    scale = min(box_w / max(1, sw), box_h / max(1, sh))
    tw = max(1, int(sw * scale))
    th = max(1, int(sh * scale))
    sprite = pygame.transform.smoothscale(source, (tw, th))
    if flip:
        sprite = pygame.transform.flip(sprite, True, False)
    canvas = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    canvas.blit(sprite, sprite.get_rect(midbottom=(box_w // 2, box_h)))
    if len(_CACHE) > 80:
        _CACHE.clear()
    _CACHE[key] = canvas
    return canvas


class PapaletrasPuppet:
    """Controla clip atual: walk no deslocamento, ações aleatórias na espera."""

    def __init__(self, seed: int | None = None):
        self.seed = seed if seed is not None else random.randint(1, 9999)
        self.clip = "idle"
        self.frame = 0
        self.age = 0.0
        self.hold = 2.5
        self.phase = "wait"
        self.distance = 0.0
        self.aim = None
        self._rng = random.Random(self.seed)
        self._retarget("idle", instant=True)

    def set_phase(self, phase: str) -> None:
        if phase == self.phase:
            return
        self.phase = phase
        if phase == "walk":
            self._retarget("walk", instant=True)
        elif phase == "talk":
            self._retarget("idle", instant=True)
        elif phase == "wait":
            self._retarget(self._pick_wait(), instant=False)

    def force(self, mood: str) -> None:
        if mood not in ACTION_CLIPS:
            mood = "idle"
        self._retarget(mood, instant=True)

    def _pick_wait(self) -> str:
        pool = [(name, weight) for name, weight in WAIT_WEIGHTS.items() if name != self.clip]
        total = sum(w for _, w in pool) or 1
        pick = self._rng.uniform(0, total)
        acc = 0.0
        for name, weight in pool:
            acc += weight
            if pick <= acc:
                return name
        return "idle"

    def _retarget(self, clip: str, instant: bool = False) -> None:
        self.clip = clip if clip in ACTION_CLIPS else "idle"
        self.frame = 0
        self.age = 0.0
        names, per = ACTION_CLIPS[self.clip]
        loops = 1
        if self.clip == "fidget":
            loops = self._rng.randint(3, 6)
        elif self.clip in ("dance", "laugh", "taunt", "aim"):
            loops = self._rng.randint(2, 4)
        elif self.clip in ("nap", "meditate"):
            loops = self._rng.randint(4, 7)
        elif self.clip == "idle":
            loops = self._rng.randint(2, 4)
        self.hold = max(0.8, len(names) * per * loops)
        if instant:
            self.age = 0.0

    def update(self, dt: float, walking: bool = False, distance_delta: float = 0.0) -> None:
        if walking or self.phase == "walk":
            if self.clip != "walk":
                self._retarget("walk", instant=True)
            self.distance += abs(distance_delta)
            cycle = max(0.0, self.distance / WALK_CYCLE_PX)
            self.frame = int(cycle * len(WALK_FRAMES)) % len(WALK_FRAMES)
            self.age += dt
            return

        if self.clip == "walk":
            self._retarget(self._pick_wait(), instant=True)

        self.age += dt
        names, per = ACTION_CLIPS[self.clip]
        self.frame = int(self.age / per) % len(names) if len(names) > 1 else 0

        if self.phase == "wait" and self.age >= self.hold:
            self._retarget(self._pick_wait())

    def current_name(self) -> str:
        names, _ = ACTION_CLIPS.get(self.clip, ACTION_CLIPS["idle"])
        return names[self.frame % len(names)]


_PUPPET = PapaletrasPuppet(seed=7)


def shared_puppet() -> PapaletrasPuppet:
    return _PUPPET


def draw_papaletras(
    surface: pygame.Surface,
    center_x: float,
    bottom: float,
    height: int,
    tick: float,
    flip: bool = False,
    walk: float | None = None,
    shadow: bool = False,
    sparks: bool = False,
    fonts=None,
    mood: str | None = None,
    puppet: PapaletrasPuppet | None = None,
    aim_at: tuple[float, float] | None = None,
    **_kwargs,
) -> pygame.Rect | None:
    """Desenha o frame atual no mesmo tamanho visual para todos os humores."""
    actor = puppet or _PUPPET
    if mood and mood in ACTION_CLIPS and actor.phase != "walk":
        if actor.clip != mood:
            actor.force(mood)

    if walk is not None:
        frame = int(walk * len(WALK_FRAMES)) % len(WALK_FRAMES)
        name = WALK_FRAMES[frame]
        bob = abs(math.sin(walk * math.pi * 2)) * height * 0.018
        clip = "walk"
    else:
        name = actor.current_name()
        clip = actor.clip
        bob = 0.0
        if clip == "dance":
            bob = abs(math.sin(tick * 10)) * height * 0.035
        elif clip == "laugh":
            bob = abs(math.sin(tick * 12)) * height * 0.018
        elif clip == "idle":
            bob = math.sin(tick * 2.3) * height * 0.01
        elif clip == "fidget":
            bob = math.sin(tick * 3.5) * height * 0.01
        elif clip == "walk":
            # sobe/desce no meio do passo (frames 1–2 e 4–5)
            phase = (actor.frame + 0.5) / max(1, len(WALK_FRAMES))
            bob = abs(math.sin(phase * math.pi * 2)) * height * 0.022

    draw_h = int(height * CLIP_HEIGHT_SCALE.get(clip, 1.0))
    sprite = _fitted(name, draw_h, flip)
    if sprite is None:
        sprite = _fitted("papaletras", draw_h, flip)
        if sprite is None:
            return None

    width, full = sprite.get_size()
    if shadow and not is_constrained():
        shade = pygame.Rect(0, 0, int(width * 0.55), max(5, int(full * 0.05)))
        shade.center = (int(center_x), int(bottom))
        pygame.draw.ellipse(surface, (12, 16, 30), shade)

    # ancora no mesmo midbottom do height pedido (meditar menor “sobe” os pés)
    foot = int(bottom - bob)
    rect = sprite.get_rect(midbottom=(int(center_x), foot))
    surface.blit(sprite, rect)

    if not is_constrained() and walk is None:
        _action_fx(surface, rect, clip, tick, fonts, flip, aim_at or actor.aim)
    return rect


def _action_fx(surface, rect, clip, tick, fonts, flip, aim_at) -> None:
    cx, top = rect.centerx, rect.y
    if clip == "nap" and fonts is not None:
        # zzz claros — sem manchas roxas
        for i in range(3):
            age = (tick * 0.5 + i * 0.28) % 1.0
            face = fonts.render("z" if i < 2 else "Z", 14 + i * 3, (226, 232, 240)).copy()
            face.set_alpha(int(200 * (1 - age)))
            surface.blit(face, face.get_rect(center=(cx + 16 + i * 8 + age * 10, top - 4 - age * 28)))
    elif clip == "laugh" and fonts is not None:
        for i, glyph in enumerate(("há", "há")):
            age = (tick * 1.3 + i * 0.25) % 1.0
            face = fonts.render(glyph, 16, (250, 204, 21)).copy()
            face.set_alpha(int(200 * (1 - age)))
            surface.blit(face, face.get_rect(center=(cx - 20 + i * 36, top - 2 - age * 22)))
    elif clip == "dance" and fonts is not None:
        for i, note in enumerate(("♪", "♫")):
            age = (tick * 0.9 + i * 0.35) % 1.0
            face = fonts.render(note, 18, (244, 114, 182)).copy()
            face.set_alpha(int(190 * (1 - age)))
            surface.blit(face, face.get_rect(center=(cx - 18 + i * 30, top - age * 30)))
    elif clip == "aim":
        mx = rect.x + (rect.w * 0.88 if flip else rect.w * 0.12)
        my = rect.y + rect.h * 0.38
        target = aim_at or (mx + (160 if flip else -160), my + 30)
        for i in range(8):
            t = (i + (tick * 3) % 1) / 8
            pygame.draw.circle(
                surface, (250, 204, 21),
                (int(mx + (target[0] - mx) * t), int(my + (target[1] - my) * t)),
                2,
            )
        pygame.draw.circle(surface, (248, 113, 113), (int(target[0]), int(target[1])), 10, 2)
    elif clip == "meditate":
        # anel discreto — sem aura enorme
        age = (tick * 0.4) % 1.0
        radius = int(10 + age * 12)
        ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(ring, (186, 230, 253, int(100 * (1 - age))), (radius + 2, radius + 2), radius, 2)
        surface.blit(ring, (cx - radius - 2, rect.centery - radius))
