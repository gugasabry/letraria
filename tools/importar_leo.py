"""Importa os sprites pintados do Léo (fundo verde) para assets/art/leo_<mundo>_<pose>.png.

Uso: python tools/importar_leo.py [pasta_com_os_jpg]
Poses por mundo: stand, walk, wave, jump, heart, kiss (jpg) e walk2, que é gerada
espelhando só as pernas da walk — assim o corpo fica idêntico e o passo alterna.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "art"
SRC = Path(r"C:\Users\guga_\.cursor\projects\c-Users-guga-OneDrive-Documentos-Letraria\assets")
SCALE = 0.6  # igual para todas as poses: o gerador mantém o enquadramento da referência
# verde dominante (g - max(r, b)): até OPAQUE é personagem, a partir de CLEAR é fundo
OPAQUE = 42
CLEAR = 96
POSES = ("stand", "walk", "wave", "jump", "heart", "kiss")
# arquivos que não seguem o padrão leo_w<N>_<pose>.jpg
RENAMED = {
    ("leo_w1", "wave"): "leo_w1_idle",
    ("leo_w5", "stand"): "leo_w5_stand-2",
    ("leo_w5", "heart"): "leo_w5_heart-2",
}


def chroma_key(surface: pygame.Surface, glass: bool = False) -> pygame.Surface:
    rgb = pygame.surfarray.array3d(surface).astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    green = g - np.maximum(r, b)
    alpha = np.clip((CLEAR - green) / (CLEAR - OPAQUE), 0.0, 1.0)
    soft = alpha < 1.0
    ring = soft.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        ring |= np.roll(np.roll(soft, dx, 0), dy, 1)
    # capacete de vidro: o fundo verde aparece através dele em todo lugar
    despill = (green > 0) if glass else (ring & (green > 0))
    rgb[..., 1] = np.where(despill, np.maximum(r, b) + np.minimum(green, 6), g)
    out = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.surfarray.blit_array(out, np.clip(rgb, 0, 255).astype(np.uint8))
    pygame.surfarray.pixels_alpha(out)[:] = (alpha * 255).astype(np.uint8)
    return out


def _body_mask(sheet: pygame.Surface) -> np.ndarray:
    """Azul claro do corpo (sem braços/pernas azul-marinho)."""
    rgb = pygame.surfarray.array3d(sheet).astype(np.int16)
    alpha = pygame.surfarray.array_alpha(sheet)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (alpha > 200) & (b > 185) & (r < 120) & (g > 95) & (g < 185)


def swap_legs(sheet: pygame.Surface) -> pygame.Surface:
    """Espelha a faixa abaixo do corpo em torno do quadril: a outra perna vai à frente."""
    mask = _body_mask(sheet)
    rows = np.nonzero(mask.sum(axis=0) > 6)[0]
    top = int(rows[-1]) + 1
    alpha = pygame.surfarray.array_alpha(sheet)
    hips = np.nonzero(alpha[:, top:top + 10] > 128)[0]
    axis = float(hips.mean()) if len(hips) else sheet.get_width() / 2
    strip = sheet.subsurface((0, top, sheet.get_width(), sheet.get_height() - top)).copy()
    flipped = pygame.transform.flip(strip, True, False)
    out = sheet.copy()
    out.fill((0, 0, 0, 0), (0, top, sheet.get_width(), sheet.get_height() - top))
    shift = int(round(2 * axis - sheet.get_width()))
    out.blit(flipped, (shift, top))
    return out


def prepare(src: Path, world: int) -> pygame.Surface:
    sheet = chroma_key(pygame.image.load(str(src)).convert(), glass=world == 5)
    return sheet.subsurface(sheet.get_bounding_rect(min_alpha=24)).copy()


def save(sheet: pygame.Surface, dest: Path) -> None:
    size = (max(1, round(sheet.get_width() * SCALE)), max(1, round(sheet.get_height() * SCALE)))
    sheet = pygame.transform.smoothscale(sheet, size)
    sheet = sheet.subsurface(sheet.get_bounding_rect(min_alpha=12)).copy()
    pygame.image.save(sheet, str(dest))
    print(f"{dest.name}: {sheet.get_size()}")


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC
    pygame.init()
    pygame.display.set_mode((1, 1))
    for world in range(1, 6):
        prefix = f"leo_w{world}"
        for pose in POSES:
            stem = RENAMED.get((prefix, pose), f"{prefix}_{pose}")
            src = folder / f"{stem}.jpg"
            if not src.exists():
                raise SystemExit(f"faltando {src.name}")
            sheet = prepare(src, world)
            save(sheet, OUT / f"{prefix}_{pose}.png")
            if pose == "walk":
                save(swap_legs(sheet), OUT / f"{prefix}_walk2.png")


if __name__ == "__main__":
    main()
