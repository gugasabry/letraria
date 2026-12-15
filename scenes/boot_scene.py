"""Abertura moderna: letras orbitam, o nome explode com brilho e o Léo aparece.

Na primeira execução com narração, prepara as vozes do jogo em segundo plano.
"""

from __future__ import annotations

import math
import os
import threading

import pygame

from config import GAME_SUBTITLE, HEIGHT, WIDTH, is_constrained
from core.voice import catalog_lines, missing_lines, preload_catalog, priority_lines, voice_root
from graphics.art import Backdrop, load, veil
from graphics.look import BEIGE, GOLD, INK, WHITE, draw_leo_plain, mix, text
from scenes.story_scene import out_back, out_cubic

MIN_TIME = 3.6
MAX_WAIT = 45.0
SKIP_AFTER = 3.0
GREETING_WAIT = 14.0  # tempo máximo a mais esperando a saudação terminar
ORBIT = "AEIOUBLM"
LOGO_W = 620
LOGO_Y = 292
SUBTITLE_Y = 440
LEO_FEET = 668
LEO_HEIGHT = 168
_BOOT_LOGO: pygame.Surface | None = None


def _boot_logo(width: int) -> pygame.Surface | None:
    global _BOOT_LOGO
    source = load("logo_letraria")
    if source is None:
        return None
    height = max(1, int(source.get_height() * width / source.get_width()))
    key = (width, height)
    if _BOOT_LOGO is None or _BOOT_LOGO.get_size() != key:
        _BOOT_LOGO = pygame.transform.smoothscale(source, (width, height))
    return _BOOT_LOGO


class BootScene:
    def __init__(self, app):
        self.app = app
        self.time = 0.0
        self.skip = False
        self.first_run = False
        self.done = 0
        self.total = 1
        self.priority_ready = True
        self.greeted = False
        self._stop = threading.Event()
        self.backdrop = Backdrop("keyart", darken=0, pan=False)

    def on_enter(self):
        self.app.audio.play_music("title")
        if not self.app.settings.get("narration", True) or not voice_needed():
            return
        root = voice_root()
        self.first_run = True
        self.priority_ready = not missing_lines(root, priority_lines())
        everything = catalog_lines()
        self.total = len(everything)
        self.done = self.total - len(missing_lines(root, everything))
        threading.Thread(target=self._work, name="letraria-vozes", daemon=True).start()

    def _work(self):
        root = voice_root()
        start = self.done

        def tick(done, _total):
            self.done = start + done

        preload_catalog(root, self._stop, tick, lines=priority_lines())
        self.priority_ready = True
        start = self.done
        preload_catalog(root, self._stop, tick)

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.time += dt
        self.backdrop.update(dt)
        # Léo aparece e cumprimenta conforme a hora do sistema.
        if not self.greeted and self.time >= 2.55:
            self.greeted = True
            self.app.welcomed = True
            self.app.speak(self.app.welcome_line(), "leo")
        if self.first_run and self.time > SKIP_AFTER and (inp.confirm or inp.click or inp.back):
            self.skip = True
        ready = self.priority_ready or self.skip or self.time > MAX_WAIT
        # Só vai ao menu quando a saudação terminar (evita cortar o áudio).
        greeting_done = (not self.app.audio.busy) or self.time > MIN_TIME + GREETING_WAIT
        if self.time > MIN_TIME and ready and greeting_done:
            self.app.goto("title", keep_voice=True)

    def draw(self, surface):
        t = self.time
        fonts = self.app.fonts
        # logo e frase no centro; o Léo fica abaixo, inteiro e sem cobrir o texto
        cx, cy = WIDTH // 2, LOGO_Y
        self.backdrop.draw(surface)
        dark = min(210, int(40 + t * 70))
        surface.blit(veil((8, 12, 28, dark)), (0, 0))
        if not is_constrained():
            _dust(surface, t)
            _rings(surface, cx, cy, t)
        gather = out_cubic(min(1.0, t / 1.15))
        burst = out_back(max(0.0, min(1.0, (t - 1.05) / 0.5)))
        for index, letter in enumerate(ORBIT):
            angle = t * 1.55 + index * math.tau / len(ORBIT)
            radius = (150 - gather * 110) * (1.0 - burst * 0.9) + 16
            lx = cx + math.cos(angle) * radius
            ly = cy + math.sin(angle) * radius * 0.58
            tone = mix(WHITE, GOLD, 0.25 + 0.45 * ((math.sin(angle) + 1) * 0.5))
            size = int(28 + 12 * math.sin(t * 3.2 + index) + burst * 10)
            if gather > 0.04:
                text(surface, fonts, letter, size, (lx, ly), tone, INK if size > 34 else None, "center")
        if t > 0.9:
            _bloom(surface, cx, cy, int(50 + burst * 210), min(1.0, burst + 0.15))
        if t > 1.05:
            pop = out_back(min(1.0, (t - 1.05) / 0.42))
            logo = _boot_logo(int(LOGO_W * (0.88 + 0.12 * pop)))
            if logo is not None:
                face = logo if pop >= 0.98 else logo.copy()
                if pop < 0.98:
                    face.set_alpha(int(255 * pop))
                surface.blit(face, face.get_rect(center=(cx, cy - int((1 - pop) * 40))))
            else:
                text(surface, fonts, "LETRARIA", int(98 * (0.72 + 0.28 * pop)),
                     (cx, cy), WHITE, INK, "center")
        if t > 1.9 and not is_constrained():
            shine = ((t - 1.9) * 1.35) % 1.5
            if shine < 1.0:
                band = pygame.Rect(int(cx - 380 + shine * 760), cy - 90, 64, 170)
                glow = pygame.Surface((band.w, band.h), pygame.SRCALPHA)
                for x in range(band.w):
                    a = int(90 * (1 - abs(x - band.w / 2) / (band.w / 2)))
                    pygame.draw.line(glow, (255, 255, 255, a), (x, 0), (x, band.h))
                surface.blit(glow, band.topleft)
        if t > 2.05:
            fade = out_cubic(min(1.0, (t - 2.05) / 0.45))
            rise = int((1 - fade) * 18)
            text(surface, fonts, GAME_SUBTITLE, 30, (cx, SUBTITLE_Y + rise),
                 mix(BEIGE, WHITE, 1 - fade * 0.15), INK, "center")
        if t > 2.4:
            self._draw_leo(surface, cx, t - 2.4)
        if self.first_run:
            bar = pygame.Rect(390, 688, 500, 12)
            pygame.draw.rect(surface, (30, 41, 59), bar, border_radius=8)
            ratio = min(1.0, self.done / max(1, self.total))
            pygame.draw.rect(surface, (16, 185, 129), (bar.x, bar.y, max(12, int(bar.w * ratio)), bar.h), border_radius=8)
            pygame.draw.rect(surface, (254, 243, 199), bar, 2, border_radius=8)
            text(surface, fonts, f"Preparando as vozes... {self.done} de {self.total}", 16, (cx, 708), WHITE, None, "center")

    def _draw_leo(self, surface, cx, age):
        """Léo pula de baixo, aterrissa amassando de leve e acena balançando o corpo."""
        jump = min(1.0, age / 0.6)
        # arco de salto: sobe acima do ponto final e desce nele
        arc = 1 - (1 - jump) ** 2
        feet = LEO_FEET + (1 - arc) * 260 - math.sin(jump * math.pi) * 40
        land = age - 0.6
        squash = 0.0
        if land > 0:
            squash = math.exp(-land * 7) * math.sin(land * 22) * 0.08
        # altura em degraus de 4 px: poucos redimensionamentos para a TV Box
        height = LEO_HEIGHT - round(squash * LEO_HEIGHT / 4) * 4
        sway = 0.0
        if land > 0.25:
            sway = math.sin((land - 0.25) * 4.2) * 7 * min(1.0, (land - 0.25) / 0.4)
        draw_leo_plain(surface, cx, feet, height, sway, shadow=jump >= 1.0)


def voice_needed() -> bool:
    if os.environ.get("SDL_AUDIODRIVER") == "dummy" or os.environ.get("LETRARIA_OFFLINE") == "1":
        return False
    return bool(missing_lines(voice_root()))


def _dust(surface, t):
    for i in range(28):
        x = (i * 97 + t * (22 + i % 6)) % WIDTH
        y = (i * 53 + math.sin(t * 1.2 + i) * 14) % HEIGHT
        pygame.draw.circle(surface, (255, 255, 255), (int(x), int(y)), 1 + i % 2)


def _rings(surface, cx, cy, t):
    pulse = 0.5 + 0.5 * math.sin(t * 2.2)
    for ring in range(3):
        radius = int(70 + ring * 55 + pulse * 18)
        alpha = max(20, int(70 - ring * 18))
        sheet = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(sheet, (*GOLD, alpha), (radius + 2, radius + 2), radius, 2)
        surface.blit(sheet, (cx - radius - 2, cy - radius - 2))


def _bloom(surface, cx, cy, radius, strength):
    if strength <= 0.05:
        return
    if is_constrained():
        pygame.draw.circle(surface, mix(GOLD, WHITE, 0.55), (cx, cy), max(10, int(radius * 0.2 * strength)))
        return
    glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for ring in range(radius, 0, -8):
        a = int(100 * strength * (ring / radius) ** 2)
        pygame.draw.circle(glow, (250, 204, 21, a), (radius, radius), ring)
    surface.blit(glow, (cx - radius, cy - radius))
    pygame.draw.circle(surface, (254, 240, 138), (cx, cy), max(8, int(20 * strength)))
