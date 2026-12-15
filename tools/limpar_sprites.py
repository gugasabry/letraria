"""Limpa sprites gerados por IA para assets/art.

Uso:
  python tools/limpar_sprites.py nome1 nome2 ...          remove o quadriculado de assets/art/<nome>.png
  python tools/limpar_sprites.py --verde origem.jpg nome   recorta fundo verde chapado -> assets/art/<nome>.png

Quadriculado: o fundo é o que se alcança a partir da borda passando só por pixels
quase transparentes ou cinza-claros sem cor. Os contornos escuros do desenho
barram o preenchimento, então brilhos brancos internos ficam.
Verde: só some o verde ligado à borda (ou verde puro), para não furar folhas do desenho.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "art"


def _grow(mask: np.ndarray) -> np.ndarray:
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def flood_from_border(candidate: np.ndarray) -> np.ndarray:
    reached = np.zeros_like(candidate)
    reached[0, :], reached[-1, :] = candidate[0, :], candidate[-1, :]
    reached[:, 0], reached[:, -1] = candidate[:, 0], candidate[:, -1]
    while True:
        grown = _grow(reached) & candidate
        if (grown == reached).all():
            return reached
        reached = grown


def clean(surface: pygame.Surface) -> pygame.Surface:
    rgb = pygame.surfarray.array3d(surface).astype(np.int16)
    alpha = pygame.surfarray.array_alpha(surface).astype(np.int16)
    high = rgb.max(axis=2)
    low = rgb.min(axis=2)
    checker = (high - low < 28) & (high > 150)
    background = flood_from_border((alpha < 90) | checker)
    # fecha buracos de 1 px entre casas do quadriculado
    background |= _grow(background) & (alpha < 140)
    edge = _grow(background) & ~background
    new_alpha = np.where(background, 0, np.where(edge, np.minimum(alpha, 170), np.maximum(alpha, 255)))
    weak = ~background & ~edge & (alpha < 160)
    new_alpha = np.where(weak, np.minimum(255, alpha * 3 // 2), new_alpha)
    out = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.surfarray.blit_array(out, rgb.astype(np.uint8))
    pygame.surfarray.pixels_alpha(out)[:] = new_alpha.clip(0, 255).astype(np.uint8)
    bounds = out.get_bounding_rect(min_alpha=24).inflate(8, 8).clip(out.get_rect())
    return out.subsurface(bounds).copy()


def key_green(surface: pygame.Surface, width: int = 640) -> pygame.Surface:
    rgb = pygame.surfarray.array3d(surface).astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    green = g - np.maximum(r, b)
    region = flood_from_border(green > 42) | (green > 150)
    region |= _grow(region) & (green > 20)
    alpha = np.where(region, np.clip((96 - green) / 54, 0.0, 1.0), 1.0)
    ring = _grow(_grow(region))
    rgb[..., 1] = np.where(ring & (green > 0), np.maximum(r, b) + np.minimum(green, 6), g)
    out = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.surfarray.blit_array(out, np.clip(rgb, 0, 255).astype(np.uint8))
    pygame.surfarray.pixels_alpha(out)[:] = (alpha * 255).astype(np.uint8)
    out = out.subsurface(out.get_bounding_rect(min_alpha=24)).copy()
    if out.get_width() > width:
        out = pygame.transform.smoothscale(out, (width, round(out.get_height() * width / out.get_width())))
    return out


def main() -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))
    if sys.argv[1:2] == ["--verde"]:
        sheet = key_green(pygame.image.load(sys.argv[2]).convert())
        pygame.image.save(sheet, str(ART / f"{sys.argv[3]}.png"))
        print(f"{sys.argv[3]}: {sheet.get_size()}")
        return
    for name in sys.argv[1:]:
        path = ART / f"{name}.png"
        sheet = clean(pygame.image.load(str(path)).convert_alpha())
        pygame.image.save(sheet, str(path))
        print(f"{name}: {sheet.get_size()}")


if __name__ == "__main__":
    main()
