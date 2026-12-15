"""Importa frames de caminhada (fundo verde) para assets/art/papa_walk_*.png."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "art"
SRC = Path(
    r"C:\Users\guga_\.cursor\projects\c-Users-guga-OneDrive-Documentos-Letraria\assets"
)
# Ciclo clássico 4 poses: contato E → passa D → contato D → passa E
ORDER = ["pw_b0", "pw_b1", "pw_b2", "pw_b3"]
HEIGHT = 560


def _green_mask(rgb: np.ndarray) -> np.ndarray:
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    return ((g > 90) & (g - r > 35) & (g - b > 35)) | ((g > 140) & (g > r + 20) & (g > b + 20))


def _near_black(rgb: np.ndarray) -> np.ndarray:
    return (rgb[..., 0] < 18) & (rgb[..., 1] < 18) & (rgb[..., 2] < 18)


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


def import_one(src: Path, dest: Path, height: int) -> None:
    image = pygame.image.load(str(src)).convert()
    rgb = pygame.surfarray.array3d(image)  # x,y,3
    # trabalhar em y,x
    rgb_yx = np.transpose(rgb, (1, 0, 2))
    mask = _green_mask(rgb_yx) | _near_black(rgb_yx)
    background = _flood_from_border(mask)
    edge = np.zeros_like(background)
    edge[1:, :] |= background[:-1, :]
    edge[:-1, :] |= background[1:, :]
    edge[:, 1:] |= background[:, :-1]
    edge[:, :-1] |= background[:, 1:]
    edge &= ~background
    r = rgb_yx[..., 0].astype(np.int16)
    g = rgb_yx[..., 1].astype(np.int16)
    b = rgb_yx[..., 2].astype(np.int16)
    spill = edge | ((g > r + 20) & (g > b + 20) & ~background)
    cleaned = rgb_yx.copy()
    cleaned[..., 1] = np.where(spill, np.minimum(g, np.maximum(r, b)), g).astype(np.uint8)
    alpha = np.where(background, 0, np.where(edge, 150, 255)).astype(np.uint8)
    cleaned[background] = 0

    sheet = pygame.Surface((cleaned.shape[1], cleaned.shape[0]), pygame.SRCALPHA)
    pygame.surfarray.blit_array(sheet, np.transpose(cleaned, (1, 0, 2)))
    pygame.surfarray.pixels_alpha(sheet)[:] = np.transpose(alpha)
    bounds = sheet.get_bounding_rect(min_alpha=12)
    sheet = sheet.subsurface(bounds).copy()
    scale = height / sheet.get_height()
    sheet = pygame.transform.smoothscale(
        sheet, (max(1, round(sheet.get_width() * scale)), height)
    )
    pygame.image.save(sheet, str(dest))
    print(f"{dest.name}: {sheet.get_size()}")


def main() -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))
    OUT.mkdir(parents=True, exist_ok=True)
    # remove frames antigos extras se existirem
    for i in range(8):
        old = OUT / f"papa_walk_{i}.png"
        if old.exists():
            old.unlink()
    for index, stem in enumerate(ORDER):
        src = SRC / f"{stem}.jpg"
        if not src.exists():
            src = SRC / f"{stem}.png"
        if not src.exists():
            raise SystemExit(f"faltando {stem}")
        import_one(src, OUT / f"papa_walk_{index}.png", HEIGHT)


if __name__ == "__main__":
    main()
