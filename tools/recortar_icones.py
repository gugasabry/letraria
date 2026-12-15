"""Recorta folhas 3x3 de ícones geradas por IA (fundo de cor-chave) em PNGs transparentes.

Uso: python tools/recortar_icones.py folha.jpg nome1,nome2,...,nome9 [mais folhas...]
Os nomes seguem a ordem da grade (linha a linha, da esquerda para a direita).
"""

from __future__ import annotations

import os
import sys
import unicodedata
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "icons"
SIZE = 256
PAD = 10
SOFT = (38.0, 96.0)


def slug(name: str) -> str:
    text = unicodedata.normalize("NFD", name.strip().casefold())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def _key_color(rgb: np.ndarray) -> np.ndarray:
    border = np.concatenate([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3),
                             rgb[:, :8].reshape(-1, 3), rgb[:, -8:].reshape(-1, 3)])
    return np.median(border, axis=0)


def _alpha(rgb: np.ndarray, key: np.ndarray) -> np.ndarray:
    dist = np.sqrt(((rgb - key) ** 2).sum(axis=2))
    low, high = SOFT
    return np.clip((dist - low) / (high - low), 0.0, 1.0)


def _despill(rgb: np.ndarray, alpha: np.ndarray, key: np.ndarray) -> np.ndarray:
    """Tira o tom da cor-chave das bordas semitransparentes."""
    out = rgb.copy()
    edge = (alpha > 0) & (alpha < 1)
    a = alpha[..., None]
    unmixed = (rgb - (1 - a) * key) / np.maximum(a, 0.25)
    out[edge] = np.clip(unmixed[edge], 0, 255)
    if key[1] < key[0] and key[1] < key[2]:
        magenta = (out[..., 0] > out[..., 1] + 60) & (out[..., 2] > out[..., 1] + 60) & edge
        out[..., 0] = np.where(magenta, np.minimum(out[..., 0], out[..., 1] + 60), out[..., 0])
        out[..., 2] = np.where(magenta, np.minimum(out[..., 2], out[..., 1] + 60), out[..., 2])
    else:
        green = (out[..., 1] > np.maximum(out[..., 0], out[..., 2]) + 30) & edge
        out[..., 1] = np.where(green, np.maximum(out[..., 0], out[..., 2]) + 30, out[..., 1])
    return out


def _labels(mask: np.ndarray):
    """Componentes conexos (4-vizinhos) por varredura simples com união-busca."""
    h, w = mask.shape
    parent = list(range(h * w + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    labels = np.zeros((h, w), dtype=np.int32)
    nxt = 1
    for y in range(h):
        row = mask[y]
        above = labels[y - 1] if y else None
        for x in np.flatnonzero(row):
            left = labels[y, x - 1] if x and row[x - 1] else 0
            up = above[x] if above is not None and mask[y - 1, x] else 0
            if left and up:
                a, b = find(left), find(up)
                if a != b:
                    parent[max(a, b)] = min(a, b)
                labels[y, x] = min(a, b)
            elif left or up:
                labels[y, x] = left or up
            else:
                labels[y, x] = nxt
                nxt += 1
    roots = np.array([find(i) for i in range(nxt)], dtype=np.int32)
    return roots[labels]


def cut_sheet(path: Path, names: list[str], grid: int = 3) -> list[Path]:
    image = pygame.image.load(str(path)).convert()
    rgb = pygame.surfarray.array3d(image).transpose(1, 0, 2).astype(np.float32)
    h, w, _ = rgb.shape
    key = _key_color(rgb)
    alpha = _alpha(rgb, key)
    color = _despill(rgb, alpha, key)
    small = alpha[::2, ::2] > 0.5
    labels = _labels(small)
    ids, counts = np.unique(labels[labels > 0], return_counts=True)
    cells: dict[int, list[int]] = {}
    min_area = (small.size // (grid * grid)) * 0.002
    for label, count in zip(ids, counts):
        if count < min_area:
            continue
        ys, xs = np.nonzero(labels == label)
        cx, cy = xs.mean() * 2, ys.mean() * 2
        cell = int(cy // (h / grid)) * grid + int(cx // (w / grid))
        cells.setdefault(cell, []).append(label)
    saved = []
    OUT.mkdir(parents=True, exist_ok=True)
    for index, name in enumerate(names):
        if not name or index not in cells:
            if name:
                print(f"  sem objeto na célula {index + 1} ({name})")
            continue
        keep = np.isin(labels, cells[index])
        keep = np.repeat(np.repeat(keep, 2, axis=0), 2, axis=1)[:h, :w]
        grown = keep.copy()
        for _ in range(3):
            grown[1:] |= grown[:-1].copy()
            grown[:-1] |= grown[1:].copy()
            grown[:, 1:] |= grown[:, :-1].copy()
            grown[:, :-1] |= grown[:, 1:].copy()
        a = np.where(grown, alpha, 0.0)
        ys, xs = np.nonzero(a > 0.02)
        top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop_rgb = color[top:bottom, left:right].astype(np.uint8)
        crop_a = (a[top:bottom, left:right] * 255).astype(np.uint8)
        sprite = pygame.Surface((right - left, bottom - top), pygame.SRCALPHA)
        pygame.surfarray.blit_array(sprite, crop_rgb.transpose(1, 0, 2))
        sprite = sprite.convert_alpha()
        pygame.surfarray.pixels_alpha(sprite)[:] = crop_a.T
        box = SIZE - 2 * PAD
        scale = box / max(sprite.get_width(), sprite.get_height())
        sprite = pygame.transform.smoothscale(
            sprite, (max(1, round(sprite.get_width() * scale)), max(1, round(sprite.get_height() * scale))))
        canvas = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
        canvas.blit(sprite, sprite.get_rect(center=(SIZE // 2, SIZE // 2)))
        dest = OUT / f"{slug(name)}.png"
        pygame.image.save(canvas, str(dest))
        saved.append(dest)
    return saved


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    pygame.init()
    pygame.display.set_mode((1, 1))
    total = 0
    for sheet, names in zip(args[::2], args[1::2]):
        listed = [name.strip() for name in names.split(",")]
        saved = cut_sheet(Path(sheet), listed)
        print(f"{Path(sheet).name}: {len(saved)} ícones")
        total += len(saved)
    print(f"Total: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
