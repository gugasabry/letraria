"""Aplicação, loop e troca de cenas do Letraria."""

from __future__ import annotations

import logging
import os
import random

import pygame

from config import HEIGHT, WIDTH, WINDOW_TITLE, active_palette, is_constrained, target_fps
from core.adaptive_engine import AdaptiveEngine, normalize_difficulty
from core.audio_engine import AudioEngine
from core.diagnostics import memory_mb, platform_summary
from core.input_manager import InputManager, InputState
from core.lifecycle import force_kill, install_crash_exit, set_exit_hook
from core.save_manager import NEXT_DIFFICULTY, SaveManager
from core.voice import load_story
from data.worlds import WORLD_COUNT, phase_info, split_phase
from graphics.kit import FontBook, panel
from graphics.scenery import Scenery

log = logging.getLogger("letraria")


class GameApp:
    def __init__(self):
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        try:
            pygame.mixer.pre_init(22050, -16, 2, 2048 if is_constrained() else 1024)
        except pygame.error:
            pass
        if is_constrained():
            import gc
            gc.set_threshold(2000, 25, 25)
        pygame.init()
        pygame.joystick.init()
        self.save = SaveManager()
        self.settings = self.save.global_settings()
        if os.environ.get("SDL_VIDEODRIVER") != "dummy":
            self.settings["fullscreen"] = True
        self.screen = None
        self.apply_display()
        pygame.display.set_caption(WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        self._target_fps = target_fps()
        self._fade_sheet = None
        self.fonts = FontBook()
        self.audio = AudioEngine()
        self.audio.initialize()
        self.apply_settings()
        self.scenery = Scenery()
        self.input = InputManager()
        self.input_state = InputState()
        self.adaptive = AdaptiveEngine(self.settings.get("difficulty", "facil"))
        self.story = load_story()
        self.profile = None
        self.tick = 0.0
        self.running = True
        self.research = False
        self.fade = 255
        self.last_result = None
        self.active_seed = 0
        self.fixed_seed = os.environ.get("LETRARIA_SEED")
        self.platform_info = platform_summary()
        self.welcomed = False
        self._play_flush_age = 0.0
        self.papaletras_spot: dict[int, int] = {}
        from core.network import ConnectionMonitor, network_enabled
        from graphics.papaletras import PapaletrasPuppet

        self.net = ConnectionMonitor()
        self.update_info: dict | None = None
        self._update_job = None
        self.asked_network = False
        self.asked_update = False
        if network_enabled():
            self.net.refresh()
        else:
            self.net.state = "desligada"
        self.papa = PapaletrasPuppet()
        self.refresh_palette()
        self.scene_name = ""
        self.scene = None
        self.goto("boot")

    # ------------------------------------------------------------ ajustes
    def refresh_palette(self):
        self.palette = active_palette(self.settings.get("theme", "natureza"), self.settings.get("comfort", False))

    def apply_display(self):
        flags = pygame.SCALED
        if os.environ.get("SDL_VIDEODRIVER") == "dummy":
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
            return
        if self.settings.get("fullscreen", True):
            flags |= pygame.FULLSCREEN
        else:
            flags |= pygame.RESIZABLE
            if hasattr(pygame, "WINDOWMAXIMIZED"):
                flags |= pygame.WINDOWMAXIMIZED
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        try:
            pygame.mouse.set_visible(False)
        except pygame.error:
            pass

    def apply_settings(self):
        self.audio.apply_settings(
            self.settings.get("music", 0.55),
            self.settings.get("sfx", 0.8),
            self.settings.get("voice", 1.0),
            self.settings.get("narration", True),
        )
        self.refresh_palette()

    def persist_settings(self):
        if self.profile:
            self.save.save_settings(self.profile["id"], self.settings)
        else:
            self.save.save_global_settings(self.settings)

    @property
    def difficulty(self) -> str:
        return normalize_difficulty(self.settings.get("difficulty"))

    def set_difficulty(self, value: str) -> None:
        self.settings["difficulty"] = normalize_difficulty(value)
        self.adaptive.set_mode(self.settings["difficulty"])
        self.persist_settings()
        self.save_adaptive()

    def seed_for(self, phase_id: int) -> int:
        if self.fixed_seed is not None:
            return int(self.fixed_seed) + phase_id * 97
        return random.SystemRandom().randrange(1, 1_000_000_000)

    # ------------------------------------------------------------ perfil
    def start_profile(self, profile: dict):
        self.profile = profile
        self.settings = dict(profile["settings"])
        self.apply_settings()
        self.adaptive = AdaptiveEngine(self.settings.get("difficulty", "facil"))
        stored = profile.get("adaptive") or {}
        stored_skills = stored.get("skills") or {}
        for skill, row in profile.get("skills", {}).items():
            stored_skills.setdefault(skill, {
                "correct": int(row["correct"]),
                "wrong": int(row["wrong"]),
                "hints": int(row["hints"]),
                "time": 0.0,
            })
        stored["skills"] = stored_skills
        self.adaptive.restore(stored)
        self.scenery.clear()

    def new_profile(self, difficulty: str) -> dict:
        self.settings["difficulty"] = normalize_difficulty(difficulty)
        self.save.save_global_settings(self.settings)
        profile = self.save.create_profile("Jogador")
        self.start_profile(profile)
        return profile

    def reload_profile(self):
        if not self.profile:
            return
        snapshot = self.adaptive.snapshot()
        self.profile = self.save.profile(self.profile["id"])
        self.adaptive.restore(snapshot)

    def save_adaptive(self):
        if self.profile:
            self.save.save_adaptive(self.profile["id"], self.adaptive.snapshot())

    def story_state(self) -> dict:
        return self.profile["story"] if self.profile else {}

    def mark_story(self, key: str, value=True) -> None:
        if not self.profile:
            return
        state = self.profile["story"]
        if isinstance(state.get(key), list):
            if value not in state[key]:
                state[key].append(value)
        else:
            state[key] = value
        self.save.save_story(self.profile["id"], state)

    def tick_playtime(self, dt: float) -> None:
        """Soma só o tempo com a aventura aberta; grava a cada poucos segundos."""
        if not self.profile or self.scene_name in {"boot", "title"}:
            return
        story = self.profile.setdefault("story", {})
        if story.get("play_frozen"):
            return
        story["play_seconds"] = float(story.get("play_seconds") or 0.0) + max(0.0, float(dt))
        self._play_flush_age += max(0.0, float(dt))
        if self._play_flush_age >= 3.0:
            self.flush_playtime()

    def flush_playtime(self, freeze: bool = False) -> None:
        """Persiste o tempo jogado (Alt+F4 / saída brusca perdem no máx. ~3s)."""
        if not self.profile:
            return
        story = self.profile.setdefault("story", {})
        if freeze:
            story["play_frozen"] = True
        self.save.save_story(self.profile["id"], story)
        self._play_flush_age = 0.0

    def freeze_playtime(self) -> int:
        """Trava o cronômetro da aventura e devolve os segundos para o ranking."""
        self.flush_playtime(freeze=True)
        return self.save.adventure_seconds(self.profile)

    def suggest_harder_difficulty(self) -> str:
        """Após zerar: recomenda o próximo nível e já deixa selecionado."""
        nxt = NEXT_DIFFICULTY.get(self.difficulty, self.difficulty)
        self.settings["suggested_difficulty"] = nxt
        self.settings["difficulty"] = nxt
        self.persist_settings()
        return nxt

    # ------------------------------------------------------------ voz
    def speak(self, text: str, who: str | None = None):
        if self.settings.get("narration", True):
            self.audio.speak(text, who)

    def ui_line(self, key: str) -> str:
        return self.story.get("ui", {}).get(key, "")

    def welcome_line(self) -> str:
        """Saudação do Léo conforme a hora do sistema."""
        from data.speech import leo_greeting

        return leo_greeting()

    # ------------------------------------------------------------ internet
    def poll_network(self) -> None:
        """Acompanha o teste de internet e, quando online, consulta a versão no GitHub."""
        from core import updater
        from core.network import Job

        self.net.poll()
        if self.net.online and self.update_info is None and self._update_job is None:
            self._update_job = Job(updater.check)
        job = self._update_job
        if job is not None and job.done:
            self._update_job = None
            if job.error:
                self.update_info = {"local": updater.local_version(), "remote": None, "newer": False}
            else:
                self.update_info = job.result

    def recheck_network(self) -> None:
        from core.network import network_enabled

        if network_enabled():
            self.update_info = None
            self.net.refresh()

    # ------------------------------------------------------------ comandos globais
    def toggle_fullscreen(self):
        self.settings["fullscreen"] = not self.settings.get("fullscreen", False)
        self.apply_display()
        if self.profile:
            self.save.save_settings(self.profile["id"], self.settings)

    def toggle_comfort(self):
        self.settings["comfort"] = not self.settings.get("comfort", False)
        self.settings["reduce_motion"] = self.settings["comfort"]
        self.refresh_palette()
        self.scenery.clear()
        self.audio.play_sfx("select")

    def toggle_research(self):
        self.research = not self.research

    def handle_global(self, inp) -> None:
        if inp.fullscreen:
            self.toggle_fullscreen()
        if inp.telemetry:
            self.toggle_research()
        if inp.comfort:
            self.toggle_comfort()

    # ------------------------------------------------------------ cenas
    def goto(self, name: str, keep_voice: bool = False, **kwargs):
        from scenes.boot_scene import BootScene
        from scenes.overworld_scene import MapScene
        from scenes.phases import PhaseScene
        from scenes.progress_scene import ProgressScene
        from scenes.results_scene import ResultsScene
        from scenes.settings_scene import SettingsScene
        from scenes.ranking_scene import RankingScene
        from scenes.portal_scene import PortalCutscene
        from scenes.story_scene import StoryScene
        from scenes.title_scene import TitleScene

        if not keep_voice:
            self.audio.stop_voice()
        self.scene_name = name
        if name == "boot":
            self.scene = BootScene(self)
        elif name == "title":
            self.scene = TitleScene(self)
        elif name == "about":
            from scenes.about_scene import AboutScene

            self.scene = AboutScene(self)
        elif name == "map":
            self.scene = MapScene(self, kwargs.get("world"), kwargs.get("notice", ""), kwargs.get("slot"))
        elif name == "settings":
            self.scene = SettingsScene(self, kwargs.get("origin", "title"))
        elif name == "progress":
            self.scene = ProgressScene(self)
        elif name == "ranking":
            self.scene = RankingScene(
                self,
                stars=kwargs.get("stars"),
                seconds=kwargs.get("seconds"),
                enter=kwargs.get("enter", True),
                origin=kwargs.get("origin", "title"),
            )
        elif name == "results":
            self.scene = ResultsScene(self)
        elif name == "wifi":
            from scenes.wifi_scene import WifiScene

            self.scene = WifiScene(self, kwargs.get("back", ("title", {})))
        elif name == "update":
            from scenes.update_scene import UpdateScene

            self.scene = UpdateScene(self, kwargs.get("back", ("title", {})), kwargs.get("start", False))
        elif name == "phase":
            self.scene = PhaseScene(self, kwargs["phase_id"])
        elif name == "story":
            self.scene = StoryScene(self, kwargs["panels"], kwargs["on_done"], kwargs.get("world", 1), kwargs.get("card"))
        elif name == "portal":
            self.scene = PortalCutscene(self, kwargs["origin"], kwargs["target"], kwargs["on_done"])
        else:
            raise KeyError(name)
        self.fade = 180
        self.scene.on_enter()

    def show_results(self, payload: dict):
        self.last_result = payload
        self.goto("results")

    # ------------------------------------------------------------ história
    def play_prologue(self, then=None):
        def done():
            self.mark_story("seen_prologue", True)
            (then or (lambda: self.enter_world(1)))()

        self.goto("story", panels=self.story.get("prologue", []), on_done=done, world=0)

    def begin_adventure(self):
        if not self.story_state().get("seen_prologue"):
            self.play_prologue()
            return
        self.enter_world(self.save.latest_world(self.profile))

    def enter_world(self, world: int, notice: str = ""):
        panels = self.story.get("arrivals", {}).get(str(world), [])
        if panels and world not in self.story_state().get("arrivals_seen", []):
            def done():
                self.mark_story("arrivals_seen", world)
                self.goto("map", world=world, notice=notice)

            self.goto("story", panels=panels, on_done=done, world=world)
            return
        self.goto("map", world=world, notice=notice)

    def play_transition(self, world: int):
        """Papaletras foge do mundo vencido; portal até o próximo mundo."""
        nxt = world + 1
        block = self.story.get("transitions", {}).get(str(world), {})

        def arrive():
            self.mark_story("transitions_seen", world)
            self.enter_world(nxt)

        def portal():
            self.goto("portal", origin=world, target=nxt, on_done=arrive)

        self.goto("story", panels=block.get("panels", []), on_done=portal, world=world)

    def play_ending(self):
        def done():
            seconds = self.freeze_playtime()
            stars = self.save.total_stars(self.profile) if self.profile else 0
            self.mark_story("ending_seen", True)
            self.suggest_harder_difficulty()
            self.goto("ranking", enter=True, stars=stars, seconds=seconds)

        self.goto("story", panels=self.story.get("ending", []), on_done=done, world=WORLD_COUNT)

    def ensure_profile(self) -> dict:
        if self.profile is None:
            latest = self.save.latest_profile()
            if latest is None:
                self.new_profile(self.settings.get("difficulty", "facil"))
            else:
                self.start_profile(latest)
        return self.profile

    def cheat_unlock_all(self) -> None:
        """Desbloqueia todas as fases com 3 estrelas (macete do menu)."""
        from data.worlds import WORLD_COUNT, all_phase_ids

        self.ensure_profile()
        pid = self.profile["id"]
        for phase in all_phase_ids():
            self.save.complete_phase(pid, phase, 3, 1.0)
        state = dict(self.profile.get("story") or {})
        state["seen_prologue"] = True
        state["cleared"] = list(range(1, WORLD_COUNT + 1))
        state["arrivals_seen"] = list(range(1, WORLD_COUNT + 1))
        state["transitions_seen"] = list(range(1, WORLD_COUNT))
        self.save.save_story(pid, state)
        self.reload_profile()

    def cheat_show_ending(self) -> None:
        """Mostra o final completo (macete do menu)."""
        self.ensure_profile()
        self.play_ending()

    def after_results(self):
        """Depois do resultado: segue no mapa ou abre a cena do próximo mundo."""
        result = self.last_result or {}
        world = (result.get("phase") or {}).get("world", 1)
        self.reload_profile()
        if not self.profile:
            self.goto("title")
            return
        if not self.save.world_cleared(self.profile, world) and self.save.world_reached_goal(self.profile, world):
            self.mark_story("cleared", world)
            if world < WORLD_COUNT:
                self.play_transition(world)
            else:
                self.play_ending()
            return
        if self.save.world_done(self.profile, world) and not self.save.world_cleared(self.profile, world):
            self.goto("map", world=world, notice=self.ui_line("replay_world"))
            return
        self.goto("map", world=world)

    def phase_info(self, pid: int) -> dict:
        return phase_info(pid)

    def world_of(self, pid: int) -> int:
        return split_phase(pid)[0]

    # ------------------------------------------------------------ laço
    def quit(self) -> None:
        try:
            self.flush_playtime()
        except Exception:
            log.exception("Não foi possível salvar o tempo jogado")
        self.running = False
        force_kill(0)

    def run(self):
        set_exit_hook(self.flush_playtime)
        install_crash_exit()
        while self.running:
            dt = min(0.05, self.clock.tick(self._target_fps) / 1000)
            self.tick += dt
            self.fade = max(0, self.fade - 700 * dt)
            self.tick_playtime(dt)
            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    self.quit()
                    return
            self.input_state = self.input.poll(events, dt)
            try:
                self.audio.update()
                self.poll_network()
                self.scene.update(dt, self.input_state)
                if not self.running:
                    self.quit()
                    return
                self.scene.draw(self.screen)
            except Exception:
                log.exception("Falha no quadro")
                raise
            if self.fade:
                if self._fade_sheet is None:
                    self._fade_sheet = pygame.Surface((WIDTH, HEIGHT))
                    self._fade_sheet.fill((12, 18, 28))
                self._fade_sheet.set_alpha(int(self.fade))
                self.screen.blit(self._fade_sheet, (0, 0))
            if self.research:
                self._draw_research()
            pygame.display.flip()
        self.quit()

    def _draw_research(self):
        palette = self.palette
        card = pygame.Rect(760, 80, 490, 560)
        panel(self.screen, card, palette["panel"], palette["gold"], 16, 3)
        fps = self.clock.get_fps()
        ram = memory_mb()
        lines = [
            "Painel da pesquisa",
            f"FPS {fps:.0f}",
            f"RAM {ram:.0f} MB" if ram is not None else "RAM n/d",
            f"Semente {self.active_seed}",
            f"Dificuldade {self.adaptive.mode}",
            f"Apoio {self.adaptive.support}",
            f"Áudio {'sim' if self.audio.available else 'não'}",
            f"Controle {self.input.device}",
            self.platform_info.get("maquina", ""),
        ]
        y = 96
        for line in lines:
            face = self.fonts.render(line, 24, palette["ink"])
            self.screen.blit(face, (780, y))
            y += 32
        for skill, score in sorted(self.adaptive.mastery_map().items()):
            if y > 600:
                break
            face = self.fonts.render(f"{skill} {int(score * 100)}%", 20, palette["ink"])
            self.screen.blit(face, (780, y))
            y += 24
