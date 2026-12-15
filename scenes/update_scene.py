"""Atualização do jogo: confere a versão no GitHub, baixa, instala e reinicia."""

from __future__ import annotations

import threading

import pygame

from core import updater
from core.network import Job
from data.speech import UPDATE_DONE, UPDATE_LATEST
from graphics.art import Backdrop
from ui import theme

CARD = pygame.Rect(290, 150, 700, 420)
RESTART_AFTER = 3.5


class UpdateScene:
    def __init__(self, app, back=("title", {}), start=False):
        self.app = app
        self.back = back
        self.start_now = start
        self.backdrop = Backdrop("keyart", darken=150)
        self.state = "checking"
        self.job: Job | None = None
        self.info: dict = {}
        self.error = ""
        self.phase = ""
        self.done = 0
        self.total = 0
        self.focus = 0
        self.time = 0.0
        self.finish_age = 0.0
        self.new_version = ""
        self._stop = threading.Event()

    def on_enter(self):
        self.app.audio.play_music("title")
        info = self.app.update_info
        if self.start_now and info and info.get("newer"):
            self.info = info
            self._begin()
        else:
            self._check()

    # ------------------------------------------------------------ ações
    def _check(self):
        self.state = "checking"
        self.job = Job(updater.check)

    def _begin(self):
        self.state = "working"
        self.phase = "baixando"
        self.done = self.total = 0
        self._stop.clear()
        self.job = Job(updater.run_update, self._progress, self._stop)

    def _progress(self, phase, done, total):
        self.phase, self.done, self.total = phase, done, total

    def _leave(self):
        self._stop.set()
        name, kwargs = self.back
        self.app.goto(name, **kwargs)

    def _buttons(self):
        if self.state == "available":
            return [("update", "Atualizar agora", "download"), ("later", "Agora não", None)]
        if self.state == "offline":
            return [("wifi", "Conectar ao Wi-Fi", "wifi"), ("later", "Voltar", None)]
        if self.state == "error":
            return [("retry", "Tentar de novo", "refresh"), ("later", "Voltar", None)]
        if self.state == "latest":
            return [("later", "Voltar", "back")]
        return []

    def _button_rects(self):
        buttons = self._buttons()
        width = 280 if len(buttons) > 1 else 300
        total = width * len(buttons) + 24 * (len(buttons) - 1)
        x = CARD.centerx - total // 2
        return [pygame.Rect(x + i * (width + 24), CARD.bottom - 92, width, 60) for i in range(len(buttons))]

    def _press(self, key):
        self.app.audio.play_sfx("select")
        if key == "update":
            self._begin()
        elif key == "retry":
            self._check()
        elif key == "wifi":
            self.app.goto("wifi", back=("update", {"back": self.back}))
        else:
            self._leave()

    # ------------------------------------------------------------ quadro
    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        self.time += dt
        if self.state == "checking":
            self._poll_check(inp)
            return
        if self.state == "working":
            self._poll_work(inp)
            return
        if self.state == "finished":
            self.finish_age += dt
            if self.finish_age > RESTART_AFTER:
                self.app.flush_playtime()
                updater.restart()
            return
        buttons = self._buttons()
        if inp.back:
            self._leave()
            return
        if inp.left or inp.right:
            self.focus = (self.focus + (1 if inp.right else -1)) % len(buttons)
            self.app.audio.play_sfx("navigate")
        if inp.click:
            for index, rect in enumerate(self._button_rects()):
                if rect.collidepoint(inp.mouse):
                    self._press(buttons[index][0])
                    return
        elif inp.confirm:
            self._press(buttons[min(self.focus, len(buttons) - 1)][0])

    def _poll_check(self, inp):
        if inp.back:
            self._leave()
            return
        if not self.job or not self.job.done:
            return
        job, self.job = self.job, None
        self.focus = 0
        if job.error:
            self.state = "offline" if not self.app.net.online else "error"
            self.error = "Não foi possível falar com o GitHub." if self.state == "error" else ""
            return
        self.info = job.result
        self.app.update_info = job.result
        if self.info.get("newer"):
            self.state = "available"
        else:
            self.state = "latest"
            self.app.speak(UPDATE_LATEST, "leo")

    def _poll_work(self, inp):
        if inp.back and self.phase == "baixando":
            self._stop.set()
        if not self.job or not self.job.done:
            return
        job, self.job = self.job, None
        self.focus = 0
        if job.error:
            self.state = "error"
            self.error = str(job.error) if isinstance(job.error, updater.UpdateError) else \
                "O download falhou. Confira a Internet e tente de novo."
            self.app.audio.play_sfx("wrong")
            return
        self.new_version = job.result
        self.state = "finished"
        self.finish_age = 0.0
        self.app.audio.play_sfx("fanfare")
        self.app.speak(UPDATE_DONE, "leo")

    # ------------------------------------------------------------ desenho
    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        theme.header(surface, fonts, "Atualizar o jogo", f"Repositório github.com/{updater.UPDATE_REPO}")
        theme.card(surface, CARD, 26, 236, theme.GOLD)
        cx = CARD.centerx
        local = updater.local_version()
        if self.state == "checking":
            theme.spinner(surface, (cx, CARD.y + 150), 26, self.time)
            theme.label(surface, fonts, "Procurando versão nova…", 26, (cx, CARD.y + 210), theme.WHITE, "midtop")
        elif self.state == "working":
            self._draw_work(surface, fonts)
        elif self.state == "finished":
            pygame.draw.circle(surface, theme.GREEN, (cx, CARD.y + 120), 46)
            theme.icon(surface, "check", (cx, CARD.y + 120), 50, theme.INK)
            theme.label(surface, fonts, f"Versão {self.new_version} instalada!", 30, (cx, CARD.y + 190),
                        theme.WHITE, "midtop")
            left = max(0, int(RESTART_AFTER - self.finish_age) + 1)
            theme.label(surface, fonts, f"O jogo vai reiniciar em {left}…", 20, (cx, CARD.y + 240),
                        theme.SOFT, "midtop", bold=False)
        else:
            self._draw_message(surface, fonts, cx, local)
        buttons = self._buttons()
        for index, ((key, text_, icon_name), rect) in enumerate(zip(buttons, self._button_rects())):
            theme.button(surface, fonts, rect, text_, index == self.focus, icon_name, tick=self.app.tick)
        hints = [("adjust", "Escolher"), ("confirm", "Confirmar"), ("back", "Voltar")] if buttons else \
            ([("back", "Cancelar")] if self.state == "working" and self.phase == "baixando" else [])
        if hints:
            theme.footer(surface, fonts, self.app.input.device, hints)

    def _draw_message(self, surface, fonts, cx, local):
        y = CARD.y + 50
        if self.state == "available":
            icon_name, color = "download", theme.GOLD
            title = "Nova versão disponível!"
            body = f"Você tem a versão {local}. No GitHub já existe a {self.info.get('remote')}."
            note = "Seu progresso e o ranking continuam salvos."
        elif self.state == "latest":
            icon_name, color = "check", theme.GREEN
            title = "Tudo em dia!"
            body = f"Você já tem a versão mais nova ({local})."
            note = ""
        elif self.state == "offline":
            icon_name, color = "wifi_off", theme.RED
            title = "Sem Internet"
            body = "Para procurar atualizações, conecte o aparelho a uma rede Wi-Fi."
            note = ""
        else:
            icon_name, color = "close", theme.RED
            title = "Não deu certo"
            body = self.error or "Algo deu errado na atualização."
            note = "Nada foi perdido. O jogo continua funcionando."
        pygame.draw.circle(surface, color, (cx, y + 50), 44)
        theme.icon(surface, icon_name, (cx, y + 50), 46, theme.INK)
        theme.label(surface, fonts, title, 30, (cx, y + 112), theme.WHITE, "midtop")
        text_rect = pygame.Rect(CARD.x + 70, y + 160, CARD.w - 140, 80)
        lines = fonts.wrap(body, 21, text_rect.w, False)
        ty = text_rect.y
        for line in lines[:2]:
            theme.label(surface, fonts, line, 21, (cx, ty), theme.SOFT, "midtop", bold=False)
            ty += 28
        if note:
            theme.label(surface, fonts, note, 17, (cx, ty + 6), theme.MUTED, "midtop", bold=False)

    def _draw_work(self, surface, fonts):
        cx = CARD.centerx
        theme.icon(surface, "download", (cx, CARD.y + 100), 56, theme.GOLD)
        if self.phase == "baixando":
            title = "Baixando a versão nova…"
            mb = self.done / (1024 * 1024)
            if self.total:
                ratio = self.done / self.total
                detail = f"{mb:.1f} de {self.total / (1024 * 1024):.1f} MB"
            else:
                ratio = (self.time * 0.15) % 1.0
                detail = f"{mb:.1f} MB recebidos"
        else:
            title = "Instalando os arquivos…"
            ratio = self.done / self.total if self.total else 0.0
            detail = f"{self.done} de {self.total} arquivos"
        theme.label(surface, fonts, title, 28, (cx, CARD.y + 160), theme.WHITE, "midtop")
        theme.progress_bar(surface, pygame.Rect(CARD.x + 80, CARD.y + 230, CARD.w - 160, 16), ratio, theme.GOLD)
        theme.label(surface, fonts, detail, 19, (cx, CARD.y + 262), theme.SOFT, "midtop", bold=False)
        theme.label(surface, fonts, "Não desligue o aparelho.", 18, (cx, CARD.y + 310), theme.GOLD_SOFT, "midtop")
