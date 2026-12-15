"""Léo, o explorador luminoso, Lumi, a guia, e a boquinha articulatória."""

from __future__ import annotations

import math

import pygame

from config import is_constrained


def draw_leo(surface, x, y, palette, tick, facing=1, mode="idle", look=0.0, antenna=(255, 210, 80), scale=1.0):
    """Personagem principal com respiração, passo, pulo e olhar."""
    breath = math.sin(tick * 2.4) * (2 if mode == "idle" else 1)
    walk = math.sin(tick * 8.0) if mode == "run" else 0.0
    squash = 1.0
    stretch = 1.0
    if mode == "jump":
        stretch = 1.12
        squash = 0.9
    elif mode == "land":
        squash = 1.16
        stretch = 0.86
    height = 118 * scale * stretch
    width = 78 * scale * squash
    left = x - width / 2
    top = y - height + breath
    skin = palette["skin"]
    tunic = palette["leo"]
    tunic_dark = palette["leo_dark"]
    scarf = palette["scarf"]
    hair = palette["hair"]
    ink = (32, 28, 36)

    if not is_constrained():
        shadow = pygame.Surface((int(width + 24), 18), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 60), shadow.get_rect())
        surface.blit(shadow, (x - shadow.get_width() / 2, y - 8))
    else:
        pygame.draw.ellipse(surface, (24, 32, 40), (int(x - width / 2), int(y - 8), int(width + 8), 14))

    lean = int(max(-1, min(1, facing)) * 6)

    def px(rx, ry):
        return int(left + rx * width + lean * (0.5 - ry)), int(top + ry * height)

    # Mochila e lanterna.
    pygame.draw.ellipse(surface, (48, 72, 96), pygame.Rect(px(0.62, 0.42), (int(width * 0.34), int(height * 0.28))))
    pygame.draw.circle(surface, antenna, px(0.78, 0.4), max(3, int(6 * scale)))

    # Pernas.
    leg = int(10 * walk)
    pygame.draw.line(surface, tunic_dark, px(0.38, 0.62), px(0.32, 0.86 + leg / 80), max(6, int(8 * scale)))
    pygame.draw.line(surface, tunic_dark, px(0.58, 0.62), px(0.66, 0.86 - leg / 80), max(6, int(8 * scale)))
    pygame.draw.ellipse(surface, (72, 48, 36), pygame.Rect(px(0.22, 0.84), (int(width * 0.22), int(height * 0.1))))
    pygame.draw.ellipse(surface, (72, 48, 36), pygame.Rect(px(0.58, 0.84), (int(width * 0.22), int(height * 0.1))))

    # Corpo.
    body = pygame.Rect(px(0.22, 0.4), (int(width * 0.56), int(height * 0.32)))
    pygame.draw.rect(surface, tunic, body, border_radius=int(16 * scale))
    pygame.draw.rect(surface, tunic_dark, pygame.Rect(body.x, body.bottom - int(8 * scale), body.w, int(8 * scale)), border_radius=4)
    pygame.draw.polygon(surface, scarf, [px(0.3, 0.4), px(0.7, 0.4), px(0.62, 0.56), px(0.4, 0.58)])

    # Braços.
    arm_swing = int(12 * walk)
    pygame.draw.line(surface, skin, px(0.24, 0.46), px(0.08, 0.64 + arm_swing / 90), max(5, int(6 * scale)))
    pygame.draw.line(surface, skin, px(0.76, 0.46), px(0.9, 0.62 - arm_swing / 90), max(5, int(6 * scale)))
    pygame.draw.circle(surface, skin, px(0.08, 0.66 + arm_swing / 90), max(4, int(5 * scale)))
    pygame.draw.circle(surface, skin, px(0.9, 0.64 - arm_swing / 90), max(4, int(5 * scale)))

    # Cabeça.
    head_c = px(0.5, 0.24)
    head_r = max(16, int(width * 0.34))
    pygame.draw.circle(surface, skin, head_c, head_r)
    pygame.draw.ellipse(surface, hair, pygame.Rect(head_c[0] - head_r, head_c[1] - head_r - 2, head_r * 2, int(head_r * 1.05)))
    pygame.draw.circle(surface, skin, (head_c[0], head_c[1] + 2), int(head_r * 0.78))
    pygame.draw.circle(surface, hair, (head_c[0] - int(head_r * 0.7), head_c[1] - 2), int(head_r * 0.28))
    pygame.draw.circle(surface, hair, (head_c[0] + int(head_r * 0.55), head_c[1] - int(head_r * 0.2)), int(head_r * 0.22))

    # Antena.
    base = (head_c[0] + int(4 * facing), head_c[1] - head_r + 4)
    tip = (base[0] + int(8 * facing), base[1] - int(18 * scale))
    pygame.draw.line(surface, tunic_dark, base, tip, 3)
    glow = int(6 + math.sin(tick * 5) * 1.5)
    pygame.draw.circle(surface, antenna, tip, max(4, int(glow * scale)))
    pygame.draw.circle(surface, (255, 255, 255), tip, max(2, int(2 * scale)))

    # Rosto.
    blink = 1.0
    if math.sin(tick * 0.85) > 0.96:
        blink = 0.15
    eye_dx = int(max(-4, min(4, look)) * 3)
    eye_y = head_c[1] + 1
    for side in (-0.28, 0.22):
        center = (head_c[0] + int(head_r * side) + eye_dx // 3, eye_y)
        eye = pygame.Rect(0, 0, int(head_r * 0.42), max(2, int(head_r * 0.42 * blink)))
        eye.center = center
        pygame.draw.ellipse(surface, (255, 255, 255), eye)
        if blink > 0.4:
            pygame.draw.circle(surface, ink, (center[0] + eye_dx, center[1]), max(2, int(head_r * 0.12)))
            pygame.draw.circle(surface, (255, 255, 255), (center[0] + eye_dx - 2, center[1] - 2), max(1, int(head_r * 0.05)))
    smile = pygame.Rect(head_c[0] - 8, head_c[1] + 6, 16, 10)
    pygame.draw.arc(surface, (168, 84, 78), smile, 3.4, 6.1, 2)


def draw_lumi(surface, x, y, palette, tick, mood="idle"):
    """Guia vaga-lume: espera, surpresa, fala e comemoração."""
    bob = math.sin(tick * 3.0) * (6 if mood != "cheer" else 10)
    spin = tick * 4 if mood == "cheer" else 0
    cx, cy = int(x), int(y + bob)
    wing = palette["cloud"]
    body = palette["lumi"]
    left_wing = pygame.Surface((36, 24), pygame.SRCALPHA)
    pygame.draw.ellipse(left_wing, (*wing, 150), left_wing.get_rect())
    right = pygame.transform.flip(left_wing, True, False)
    angle = math.sin(tick * 14) * (18 if mood == "talk" else 10)
    if mood == "surprise":
        angle = -28
    surface.blit(pygame.transform.rotate(left_wing, 20 + angle + spin), (cx - 40, cy - 18))
    surface.blit(pygame.transform.rotate(right, -20 - angle - spin), (cx + 4, cy - 18))
    pygame.draw.ellipse(surface, body, pygame.Rect(cx - 14, cy - 16, 28, 34))
    pygame.draw.circle(surface, (255, 255, 220), (cx, cy + 4), 7)
    pygame.draw.circle(surface, palette["ink"] if palette["ink"][0] < 80 else (20, 24, 32), (cx - 5, cy - 4), 2)
    pygame.draw.circle(surface, palette["ink"] if palette["ink"][0] < 80 else (20, 24, 32), (cx + 5, cy - 4), 2)
    if mood == "cheer":
        pygame.draw.arc(surface, (40, 40, 40), pygame.Rect(cx - 6, cy - 2, 12, 8), 3.3, 6.1, 2)
    elif mood == "surprise":
        pygame.draw.circle(surface, (40, 40, 40), (cx, cy + 4), 3, 1)
    else:
        pygame.draw.arc(surface, (40, 40, 40), pygame.Rect(cx - 5, cy, 10, 6), 3.4, 6.0, 1)
    pygame.draw.line(surface, (80, 120, 40), (cx - 4, cy - 16), (cx - 10, cy - 28), 2)
    pygame.draw.line(surface, (80, 120, 40), (cx + 4, cy - 16), (cx + 10, cy - 28), 2)
    pygame.draw.circle(surface, (255, 230, 120), (cx - 10, cy - 28), 3)
    pygame.draw.circle(surface, (255, 230, 120), (cx + 10, cy - 28), 3)


MOUTH_SHAPES = {
    "OPEN_WIDE": {"open": 0.92, "round": 0.35, "teeth": 0.7, "tongue": 0.55},
    "SMILE_MID": {"open": 0.42, "round": 0.2, "teeth": 0.8, "tongue": 0.2},
    "ROUND_LIPS": {"open": 0.55, "round": 0.95, "teeth": 0.15, "tongue": 0.1},
    "BILABIAL": {"open": 0.05, "round": 0.4, "teeth": 0.0, "tongue": 0.0},
    "LABIODENTAL": {"open": 0.18, "round": 0.25, "teeth": 1.0, "tongue": 0.05},
    "ALVEOLAR": {"open": 0.34, "round": 0.3, "teeth": 0.9, "tongue": 0.75},
    "VELAR": {"open": 0.48, "round": 0.45, "teeth": 0.2, "tongue": 0.15},
}


def draw_mouth(surface, x, y, shape, tick, palette, talking=False):
    spec = MOUTH_SHAPES.get(shape, MOUTH_SHAPES["SMILE_MID"])
    pulse = (0.5 + 0.5 * math.sin(tick * 10)) if talking else 0.0
    open_amount = spec["open"] * (0.65 + 0.35 * pulse if talking else 0.85)
    w, h = 116, 86
    box = pygame.Rect(int(x), int(y), w, h)
    pygame.draw.rect(surface, palette["panel"], box, border_radius=18)
    pygame.draw.rect(surface, palette["gold"], box, width=3, border_radius=18)
    face = pygame.Rect(box.x + 18, box.y + 10, 80, 66)
    pygame.draw.ellipse(surface, palette["skin"], face)
    mouth_w = int(34 + spec["round"] * 18)
    mouth_h = max(4, int(8 + open_amount * 28))
    mouth = pygame.Rect(0, 0, mouth_w, mouth_h)
    mouth.center = (face.centerx, face.centery + 10)
    pygame.draw.ellipse(surface, (92, 36, 42), mouth)
    if spec["teeth"] > 0.4 and mouth_h > 8:
        teeth = pygame.Rect(mouth.x + 4, mouth.y + 2, mouth.w - 8, max(3, int(mouth.h * 0.28)))
        pygame.draw.rect(surface, (255, 250, 245), teeth, border_radius=2)
    if spec["tongue"] > 0.4 and mouth_h > 10:
        tongue = pygame.Rect(mouth.x + 6, mouth.bottom - int(mouth.h * 0.45), mouth.w - 12, max(4, int(mouth.h * 0.35)))
        pygame.draw.ellipse(surface, (214, 96, 104), tongue)
    pygame.draw.arc(surface, (168, 96, 110), pygame.Rect(face.x + 16, face.y + 34, 48, 20), 0.2, 2.8, 2)
    return box
