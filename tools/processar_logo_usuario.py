"""Importa logo LETRARIA com fundo transparente e recorta sobras."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "art" / "logo_letraria.png"
DEFAULT_SRC = Path(r"D:\Downloads\LETRARIA.png")
MAX_WIDTH = 1600


def process(src: Path, dest: Path) -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))
    image = pygame.image.load(str(src)).convert_alpha()
    rgb = np.transpose(pygame.surfarray.array3d(image), (1, 0, 2))
    alpha = np.transpose(pygame.surfarray.array_alpha(image)).astype(np.uint8)

    # zera pretos residuais opacos (caso venham sem alpha)
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    near_black = (r <= 10) & (g <= 10) & (b <= 10)
    alpha = np.where(near_black, 0, alpha).astype(np.uint8)
    cleaned = rgb.copy()
    cleaned[alpha == 0] = 0

    sheet = pygame.Surface((cleaned.shape[1], cleaned.shape[0]), pygame.SRCALPHA)
    pygame.surfarray.blit_array(sheet, np.transpose(cleaned, (1, 0, 2)))
    pygame.surfarray.pixels_alpha(sheet)[:] = np.transpose(alpha)

    bounds = sheet.get_bounding_rect(min_alpha=8)
    pad = 10
    crop = pygame.Rect(
        max(0, bounds.x - pad),
        max(0, bounds.y - pad),
        min(sheet.get_width() - max(0, bounds.x - pad), bounds.w + pad * 2),
        min(sheet.get_height() - max(0, bounds.y - pad), bounds.h + pad * 2),
    )
    sheet = sheet.subsurface(crop).copy()
    if sheet.get_width() > MAX_WIDTH:
        scale = MAX_WIDTH / sheet.get_width()
        sheet = pygame.transform.smoothscale(
            sheet,
            (MAX_WIDTH, max(1, int(sheet.get_height() * scale))),
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(sheet, str(dest))
    opaque = (np.transpose(pygame.surfarray.array_alpha(sheet)) > 0).mean() * 100
    print(f"logo salvo: {dest} size={sheet.get_size()} opaque={opaque:.1f}%")


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    process(src, OUT)
