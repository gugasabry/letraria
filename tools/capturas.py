"""Gera capturas PNG das principais telas para revisão visual.

Uso: python tools/capturas.py [pasta_destino]
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("LETRARIA_DATA_DIR", tempfile.mkdtemp(prefix="letraria_shots_"))

import pygame  # noqa: E402

from core.app import GameApp  # noqa: E402
from core.input_manager import InputState  # noqa: E402


def run(app, seconds: float, dt: float = 1 / 30) -> None:
    steps = max(1, int(seconds / dt))
    for _ in range(steps):
        pygame.event.pump()
        app.tick += dt
        app.input_state = InputState()
        app.scene.update(dt, app.input_state)
    app.scene.draw(app.screen)


def shot(app, out: Path, name: str) -> None:
    pygame.image.save(app.screen, str(out / f"{name}.png"))
    print("salvo", name)


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "capturas"
    out.mkdir(parents=True, exist_ok=True)
    app = GameApp()
    app.settings["narration"] = False
    app.audio.narration = False

    app.goto("boot")
    run(app, 2.9)
    shot(app, out, "01_abertura")

    profile = app.save.ensure_demo()
    app.start_profile(profile)
    app.settings["narration"] = False
    app.audio.narration = False

    app.goto("title")
    run(app, 1.0)
    shot(app, out, "02_titulo")
    app.scene.choosing = True
    run(app, 0.3)
    shot(app, out, "03_dificuldade")

    panels = app.story["prologue"]
    for index in range(len(panels)):
        app.goto("story", panels=panels, on_done=lambda: None, world=1)
        run(app, 0.1)
        app.scene._show(index)
        app.scene.portrait_age = 1.0
        app.scene.box_age = 1.0
        app.scene.visible = app.scene.total
        run(app, 0.3)
        shot(app, out, f"04_prologo_{index + 1:02d}")

    for target in (2, 5):
        app.goto("portal", origin=target - 1, target=target, on_done=lambda: None)
        for moment in (1.2, 2.6, 4.6):
            app.scene.time = moment
            run(app, 1 / 30)
            shot(app, out, f"05_portal_{target}_{int(moment * 10):02d}")

    for world in range(1, 6):
        if world > 1:
            app.mark_story("cleared", world - 1)
        app.goto("map", world=world)
        run(app, 1.0)
        shot(app, out, f"06_mapa_{world}")

    for world in range(1, 6):
        for slot in range(1, 11):
            app.goto("phase", phase_id=(world - 1) * 10 + slot)
            run(app, 1.5)
            shot(app, out, f"07_fase_{world}_{slot:02d}")

    app.show_results(app.scene._payload())
    run(app, 1.5)
    shot(app, out, "08_resultado")
    for name in ("progress", "settings"):
        app.goto(name)
        run(app, 0.5)
        shot(app, out, f"09_{name}")
    app.audio.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
