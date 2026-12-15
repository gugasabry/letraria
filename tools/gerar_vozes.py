"""Gera (ou confere) todos os MP3 de fala do Letraria para jogar 100% offline.

Uso:
    python tools/gerar_vozes.py            gera só o que falta
    python tools/gerar_vozes.py --limpar   apaga todos os MP3 e gera tudo do zero
    python tools/gerar_vozes.py --podar    apaga os MP3 de falas que não existem mais
    python tools/gerar_vozes.py --conferir joga as 50 fases sem tela e confere se
                                           toda fala ouvida está no catálogo e gravada
"""

from __future__ import annotations

import os
import random
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import voice  # noqa: E402


def _key(who: str | None, text: str) -> tuple[str, str]:
    return voice.speaker(who), " ".join(text.split())


def spoken_in_play(seeds: int = 3, frames: int = 240) -> set[tuple[str, str]]:
    """Joga todas as cenas com entradas aleatórias e devolve cada trecho falado."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    os.environ.setdefault("LETRARIA_DATA_DIR", tempfile.mkdtemp(prefix="letraria_vozes_"))
    import pygame

    from core.adaptive_engine import DIFFICULTIES
    from core.app import GameApp
    from core.input_manager import InputState
    from data.worlds import WORLD_COUNT, all_phase_ids, split_phase

    heard: set[tuple[str, str]] = set()
    app = GameApp()

    def record(text, who=None):
        for profile, part in voice.voiced_lines(who, text or ""):
            heard.add(_key(profile, part))

    app.speak = record
    app.start_profile(app.save.ensure_demo())
    rng = random.Random(7)

    def step(inp=None):
        pygame.event.pump()
        app.tick += 1 / 30
        app.input_state = inp or InputState()
        app.scene.update(1 / 30, app.input_state)

    def noise() -> InputState:
        inp = InputState()
        inp.held_x = rng.choice((-1, 0, 1))
        inp.held_y = rng.choice((-1, 0, 0, 1))
        inp.confirm = rng.random() < 0.12
        inp.left = rng.random() < 0.05
        inp.right = rng.random() < 0.05
        inp.up = rng.random() < 0.03
        inp.down = rng.random() < 0.03
        return inp

    app.goto("title")
    step()
    for story_key in ("prologue", "ending"):
        for panel in app.story[story_key]:
            record(panel["text"], panel.get("who"))
    for world, data in app.story.get("transitions", {}).items():
        for panel in data.get("panels", []):
            record(panel["text"], panel.get("who"))
    for panels in app.story.get("arrivals", {}).values():
        for panel in panels:
            record(panel["text"], panel.get("who"))
    for line in app.story.get("ui", {}).values():
        record(line, "leo")
    for target in range(2, WORLD_COUNT + 1):
        app.goto("portal", origin=target - 1, target=target, on_done=lambda: None)
        for _ in range(170):
            step()

    for difficulty in DIFFICULTIES:
        app.set_difficulty(difficulty)
        for phase in all_phase_ids():
            world, slot = split_phase(phase)
            if slot == 1 and world > 1:
                app.mark_story("cleared", world - 1)
            if slot == 1:
                app.goto("map", world=world)
                for _ in range(5):
                    step(noise())
            for _seed in range(seeds):
                app.goto("phase", phase_id=phase)
                scene = app.scene
                for frame in range(frames):
                    if app.scene is not scene or scene.victory:
                        break
                    step(noise())
                    if frame % 60 == 30 and not scene.celebrate:
                        scene.miss()
                    if frame % 80 == 50:
                        scene.give_hint()
                guard = 0
                while app.scene is scene and not scene.victory and guard < 20:
                    scene.debug_solve()
                    step()
                    guard += 1
                if app.scene is scene and scene.victory:
                    app.show_results(scene._payload())
                    step()
    for name in ("progress", "settings"):
        app.goto(name)
        for _ in range(30):
            step(noise())
    app.audio.shutdown()
    return heard


def check(seeds: int = 3) -> int:
    root = voice.prepare_cache()
    catalog = {_key(who, text) for who, text in voice.catalog_lines()}
    heard = spoken_in_play(seeds)
    outside = sorted(heard - catalog)
    missing = voice.missing_lines(root)
    print(f"Trechos ouvidos no jogo: {len(heard)} · catálogo: {len(catalog)}")
    for who, text in outside[:60]:
        print(f"  fora do catálogo [{who}] {text!r}")
    print(f"Fora do catálogo: {len(outside)} · MP3 faltando: {len(missing)}")
    return 1 if outside or missing else 0


def generate(clean: bool) -> int:
    root = voice.cache_dir()
    if clean:
        removed = 0
        for path in root.glob("*.mp3"):
            path.unlink(missing_ok=True)
            removed += 1
        (root / "voz.txt").unlink(missing_ok=True)
        voice._PREPARED.clear()
        print(f"Apagados {removed} MP3 antigos.")
    voice.prepare_cache(root)
    pending = voice.missing_lines(root)
    print(f"Catálogo: {len(voice.catalog_lines())} falas · faltando: {len(pending)}")
    started = time.time()
    last = [0.0]

    def progress(done, total):
        if time.time() - last[0] > 2 or done == total:
            last[0] = time.time()
            print(f"  {done}/{total}", flush=True)

    for _round in range(3):
        pending = voice.missing_lines(root)
        if not pending:
            break
        voice.preload_catalog(root, progress=progress, workers=6, lines=pending)
    left, total = voice.missing_count(root)
    print(f"Pronto em {time.time() - started:.0f}s: {total - left}/{total} gravadas, faltando {left}.")
    return 1 if left else 0


def prune() -> int:
    """Apaga os MP3 de falas que saíram do jogo (palavras removidas, textos trocados)."""
    root = voice.prepare_cache()
    keep = {voice.cache_path(root, text, who).name for who, text in voice.catalog_lines()}
    removed = 0
    for path in root.glob("*.mp3"):
        if path.name not in keep:
            path.unlink(missing_ok=True)
            removed += 1
    print(f"MP3 fora do catálogo apagados: {removed}")
    return 0


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--conferir" in args:
        return check()
    if "--podar" in args:
        return prune()
    return generate("--limpar" in args)


if __name__ == "__main__":
    raise SystemExit(main())
