"""Importa as artes geradas por IA para assets/art (1280x720 JPG, sprites PNG)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "art"
SIZE = (1280, 720)

BACKDROPS = ["keyart", "story_mundos", "story_papaletras", "story_apagao", "story_leo", "story_final"]
BACKDROPS += [f"map_{w}" for w in range(1, 6)]
BACKDROPS += [f"bg_{w}_{s}" for w in range(1, 6) for s in range(1, 11)]
RENAME = {"keyart": "keyart2"}


def import_backdrop(src_dir: Path, name: str) -> None:
    src = src_dir / f"{RENAME.get(name, name)}.jpg"
    image = pygame.image.load(str(src))
    if image.get_size() != SIZE:
        image = pygame.transform.smoothscale(image.convert(), SIZE)
    pygame.image.save(image, str(OUT / f"{name}.jpg"))


def _green_mask(rgb: np.ndarray) -> np.ndarray:
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    return (g > 120) & (g - r > 60) & (g - b > 60)


def _flood_from_border(mask: np.ndarray) -> np.ndarray:
    reached = np.zeros_like(mask)
    reached[0, :] = mask[0, :]
    reached[-1, :] = mask[-1, :]
    reached[:, 0] = mask[:, 0]
    reached[:, -1] = mask[:, -1]
    while True:
        grown = reached.copy()
        grown[1:, :] |= reached[:-1, :]
        grown[:-1, :] |= reached[1:, :]
        grown[:, 1:] |= reached[:, :-1]
        grown[:, :-1] |= reached[:, 1:]
        grown &= mask
        if (grown == reached).all():
            return reached
        reached = grown


def import_sprite(src_dir: Path, name: str, height: int) -> None:
    image = pygame.image.load(str(src_dir / f"{name}_raw.jpg")).convert()
    rgb = pygame.surfarray.array3d(image)
    background = _flood_from_border(_green_mask(rgb))
    edge = np.zeros_like(background)
    edge[1:, :] |= background[:-1, :]
    edge[:-1, :] |= background[1:, :]
    edge[:, 1:] |= background[:, :-1]
    edge[:, :-1] |= background[:, 1:]
    edge &= ~background
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    spill = edge | ((g > r + 25) & (g > b + 25) & ~background)
    rgb[..., 1] = np.where(spill, np.minimum(g, np.maximum(r, b)), g).astype(np.uint8)
    alpha = np.where(background, 0, np.where(edge, 140, 255)).astype(np.uint8)
    sprite = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    pygame.surfarray.blit_array(sprite, rgb)
    sprite = sprite.convert_alpha()
    pygame.surfarray.pixels_alpha(sprite)[:] = alpha
    bounds = sprite.get_bounding_rect(min_alpha=10)
    sprite = sprite.subsurface(bounds).copy()
    scale = height / sprite.get_height()
    sprite = pygame.transform.smoothscale(sprite, (round(sprite.get_width() * scale), height))
    pygame.image.save(sprite, str(OUT / f"{name}.png"))


def main() -> int:
    src_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".cursor" / "projects" / "c-Users-guga-OneDrive-Documentos-Letraria" / "assets"
    pygame.init()
    pygame.display.set_mode((1, 1))
    OUT.mkdir(parents=True, exist_ok=True)
    for name in BACKDROPS:
        import_backdrop(src_dir, name)
    import_sprite(src_dir, "papaletras", 560)
    print(f"{len(BACKDROPS)} fundos + 1 sprite em {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
