"""Diagnóstico local de plataforma, tamanho e memória."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def project_size_mb() -> float:
    total = 0
    for path in ROOT.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            total += path.stat().st_size
    return total / (1024 * 1024)


def run() -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    from config import GAME_TITLE
    from core.diagnostics import memory_mb, platform_summary

    pygame.init()
    info = platform_summary()
    print(f"{GAME_TITLE} — diagnóstico")
    for key, value in info.items():
        print(f"{key}: {value}")
    print(f"pygame: {pygame.version.ver}")
    print(f"tamanho do projeto: {project_size_mb():.2f} MB")
    print(f"RAM após iniciar o pygame: {memory_mb():.1f} MB" if memory_mb() else "RAM: n/d")
    print("Equipamento de desenvolvimento. Estes números não substituem a medição na TV Box H313.")
    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
