"""Ponto de entrada do Letraria."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    if "--check" in args:
        return run_check()
    if "--diagnose" in args:
        from tools.diagnose import run
        return run()
    from core.app import GameApp

    GameApp().run()
    return 0


def run_check() -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import tempfile

    os.environ.setdefault("LETRARIA_DATA_DIR", tempfile.mkdtemp(prefix="letraria_check_"))
    from data.pedagogical_db import validate_content
    from graphics.icons import icon_keys

    errors = validate_content(icon_keys())
    if errors:
        for error in errors:
            print(error)
        return 1
    from core.app import GameApp
    from data.worlds import WORLD_COUNT, all_phase_ids, split_phase

    app = GameApp()
    app.settings["narration"] = False
    app.audio.narration = False
    for _ in range(3):
        _frame(app)
    profile = app.save.ensure_demo()
    app.start_profile(profile)
    app.settings["narration"] = False
    app.audio.narration = False
    app.goto("title")
    _frame(app)
    for key in ("prologue", "ending"):
        app.goto("story", panels=app.story[key], on_done=lambda: None, world=1)
        for _ in range(4):
            _frame(app)
    for world in range(1, WORLD_COUNT):
        app.goto("portal", origin=world, target=world + 1, on_done=lambda: None)
        for step in range(0, 60, 6):
            app.scene.time = step / 10
            _frame(app, already_polled=True)
    for phase_id in all_phase_ids():
        world, slot = split_phase(phase_id)
        if slot == 1 and world > 1:
            app.mark_story("cleared", world - 1)
        app.goto("phase", phase_id=phase_id)
        for _ in range(5):
            app.input_state.held_x = 1
            app.input_state.confirm = False
            _frame(app, already_polled=True)
        guard = 0
        while not getattr(app.scene, "victory", False) and guard < 12:
            app.scene.debug_solve()
            _frame(app, already_polled=True)
            guard += 1
        if not app.scene.victory:
            print(f"Fase {phase_id} não concluiu no autoteste.")
            return 1
        app.show_results(app.scene._payload())
        _frame(app, already_polled=True)
        if slot == 10:
            app.goto("map", world=world)
            _frame(app, already_polled=True)
    for name in ("progress", "settings"):
        app.goto(name)
        _frame(app, already_polled=True)
    print("Autoteste visual e pedagógico concluído: 50 fases.")
    app.audio.shutdown()
    return 0


def _frame(app, already_polled=False):
    import pygame

    dt = 0.016
    app.tick += dt
    events = pygame.event.get()
    if not already_polled:
        app.input_state = app.input.poll(events, dt)
    app.scene.update(dt, app.input_state)
    app.scene.draw(app.screen)
    pygame.display.flip()


if __name__ == "__main__":
    raise SystemExit(main())
