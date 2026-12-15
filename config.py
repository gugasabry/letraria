"""Configuração central do Letraria.

Altere os nomes aqui para rebatizar o jogo sem procurar strings pela base de código.
"""

from __future__ import annotations

import os
import platform

GAME_TITLE = "Letraria"
GAME_SUBTITLE = "As aventuras de Léo pelos mundos"
GAME_TAGLINE = "Ajude Léo a resgatar as letras!"
GAME_SERIES = "Mundos do Saber"
WINDOW_TITLE = f"{GAME_TITLE} — {GAME_SUBTITLE}"
ORG_NAME = "letraria"
SCHEMA_VERSION = 2

# Atualização automática: repositório público no GitHub (veja GITHUB.md).
UPDATE_REPO = os.environ.get("LETRARIA_UPDATE_REPO", "gugasabry/letraria")
UPDATE_BRANCH = os.environ.get("LETRARIA_UPDATE_BRANCH", "main")

WIDTH = 1280
HEIGHT = 720
FPS = 60
FPS_TVBOX = 30

# Velocidade de reprodução só da narradora (não mexe no MP3 gerado).
# 1.0 = normal; 1.2 = 20% mais rápida; 0.5 = metade; 0 = muda.
NARRATOR_PLAYBACK_SPEED = 0.95

# Metas de engenharia (validar na TV Box; não são resultados medidos).
TARGET_RAM_MB = 180
TARGET_DISK_MB = 50
TARGET_BOOT_S = 10

DEADZONE = 0.42
NAV_REPEAT_DELAY = 0.38
NAV_REPEAT_RATE = 0.16


def is_constrained() -> bool:
    """TV Box Armbian / ARM com pouca RAM: menos partículas e menos threads."""
    if os.environ.get("LETRARIA_TVBOX") == "1":
        return True
    machine = platform.machine().lower()
    return machine in {"aarch64", "armv8l", "armv7l", "arm", "aarch64_be"}


def target_fps() -> int:
    return FPS_TVBOX if is_constrained() else FPS


THEMES = ("natureza", "espaco")

PALETTES = {
    "natureza": {
        "sky_top": (92, 176, 224),
        "sky_bottom": (198, 228, 246),
        "mountain": (86, 132, 168),
        "mountain_light": (126, 168, 196),
        "hill": (62, 150, 92),
        "hill_dark": (38, 112, 68),
        "grass": (74, 168, 86),
        "earth": (146, 104, 64),
        "water": (64, 156, 196),
        "water_deep": (36, 110, 156),
        "ink": (32, 40, 58),
        "cream": (255, 248, 232),
        "panel": (255, 250, 240),
        "gold": (236, 176, 48),
        "gold_deep": (196, 124, 28),
        "leaf": (46, 140, 96),
        "berry": (214, 78, 86),
        "leo": (28, 132, 142),
        "leo_dark": (18, 86, 98),
        "scarf": (232, 112, 64),
        "skin": (244, 196, 150),
        "hair": (62, 42, 36),
        "focus": (255, 196, 48),
        "ok": (52, 158, 96),
        "soft_warn": (214, 140, 64),
        "cloud": (255, 255, 255),
        "shadow": (24, 36, 48),
        "lumi": (186, 240, 96),
        "crystal": (120, 210, 230),
        "wood": (168, 112, 64),
        "wood_dark": (112, 72, 40),
        "accent": (255, 122, 92),
    },
    "espaco": {
        "sky_top": (18, 16, 48),
        "sky_bottom": (48, 28, 92),
        "mountain": (36, 28, 78),
        "mountain_light": (78, 56, 140),
        "hill": (28, 36, 88),
        "hill_dark": (16, 20, 52),
        "grass": (24, 48, 88),
        "earth": (48, 36, 72),
        "water": (48, 96, 168),
        "water_deep": (20, 48, 110),
        "ink": (236, 240, 255),
        "cream": (28, 24, 58),
        "panel": (36, 32, 72),
        "gold": (120, 220, 255),
        "gold_deep": (64, 140, 210),
        "leaf": (64, 210, 170),
        "berry": (255, 96, 160),
        "leo": (64, 196, 210),
        "leo_dark": (28, 110, 150),
        "scarf": (196, 96, 255),
        "skin": (244, 196, 150),
        "hair": (24, 18, 40),
        "focus": (120, 240, 255),
        "ok": (64, 220, 160),
        "soft_warn": (255, 170, 96),
        "cloud": (180, 190, 255),
        "shadow": (8, 6, 24),
        "lumi": (160, 255, 220),
        "crystal": (140, 180, 255),
        "wood": (70, 56, 120),
        "wood_dark": (36, 28, 78),
        "accent": (255, 120, 196),
    },
}


def comfort_color(color: tuple[int, int, int], amount: float = 0.45) -> tuple[int, int, int]:
    """Aproxima a cor de um cinza-azulado suave para o modo de conforto sensorial."""
    calm = (132, 142, 138)
    return tuple(int(c + (calm[i] - c) * amount) for i, c in enumerate(color))


def active_palette(theme: str, comfort: bool) -> dict[str, tuple[int, int, int]]:
    base = PALETTES.get(theme, PALETTES["natureza"])
    if not comfort:
        return dict(base)
    softened = {}
    for key, value in base.items():
        if key in {"ink", "cream", "panel", "focus"}:
            softened[key] = value
        else:
            softened[key] = comfort_color(value, 0.38)
    return softened
