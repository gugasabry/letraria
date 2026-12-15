"""Internet e Wi-Fi: procura redes, pede a senha no teclado da tela e conecta."""

from __future__ import annotations

import pygame

from core.network import Job, wifi
from core.updater import local_version
from data.speech import WIFI_CONNECTED
from graphics.art import Backdrop
from ui import theme
from ui.keyboard import OnScreenKeyboard

STATUS_CARD = pygame.Rect(64, 128, 360, 500)
LIST_CARD = pygame.Rect(448, 128, 768, 500)
ROW_H = 58
ROW_GAP = 8
VISIBLE = 6
AUTO_RETURN = 2.8


class WifiScene:
    def __init__(self, app, back=("title", {})):
        self.app = app
        self.back = back
        self.backdrop = Backdrop("keyart", darken=150)
        self.state = "scan"
        self.networks = []
        self.index = 0
        self.top = 0
        self.job: Job | None = None
        self.keyboard: OnScreenKeyboard | None = None
        self.target = None
        self.toast = ""
        self.toast_ok = False
        self.toast_age = 0.0
        self.time = 0.0
        self.done_age = 0.0

    def on_enter(self):
        self.app.audio.play_music("title")
        self._scan()

    # ------------------------------------------------------------ ações
    def _scan(self):
        self.state = "scan"
        self.job = Job(wifi().scan)

    def _items(self):
        return [("net", net) for net in self.networks] + [("rescan", None), ("back", None)]

    def _leave(self):
        name, kwargs = self.back
        self.app.goto(name, **kwargs)

    def _choose(self, kind, net):
        self.app.audio.play_sfx("select")
        if kind == "back":
            self._leave()
        elif kind == "rescan":
            self._scan()
        elif net.active:
            self._notice(f"Você já está conectado a {net.ssid}.", True)
        elif net.secure and not net.known:
            self._ask_password(net)
        else:
            self._connect(net, "")

    def _ask_password(self, net):
        self.target = net
        self.keyboard = OnScreenKeyboard(net.ssid)
        self.state = "password"

    def _connect(self, net, password):
        self.target = net
        self.state = "connecting"
        self.job = Job(wifi().connect, net.ssid, password)

    def _notice(self, message, ok=False):
        self.toast = message
        self.toast_ok = ok
        self.toast_age = 0.0

    # ------------------------------------------------------------ quadro
    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        self.time += dt
        self.toast_age += dt
        if self.state == "scan":
            self._poll_scan(inp)
        elif self.state == "connecting":
            self._poll_connect()
        elif self.state == "password":
            self._password(inp, dt)
        elif self.state == "connected":
            self.done_age += dt
            if self.done_age > AUTO_RETURN or inp.confirm or inp.back or inp.click:
                self._leave()
        else:
            self._list(inp)

    def _poll_scan(self, inp):
        if inp.back:
            self._leave()
            return
        if not self.job or not self.job.done:
            return
        if self.job.error:
            self.networks = []
            self._notice(str(self.job.error))
        else:
            self.networks = self.job.result or []
            if not self.networks:
                self._notice("Nenhuma rede encontrada. Tente procurar de novo.")
        self.job = None
        self.state = "list"
        self.index = 0
        self.top = 0

    def _poll_connect(self):
        if not self.job or not self.job.done:
            return
        net = self.target
        if self.job.error:
            self.app.audio.play_sfx("wrong")
            message = str(self.job.error)
            self.job = None
            if net.secure and "Senha" in message:
                self._ask_password(net)
                self._notice(message)
            else:
                self.state = "list"
                self._notice(message)
            return
        self.job = None
        self.state = "connected"
        self.done_age = 0.0
        for item in self.networks:
            item.active = item.ssid == net.ssid
        self.app.audio.play_sfx("reward")
        self.app.speak(WIFI_CONNECTED, "leo")
        self.app.recheck_network()

    def _password(self, inp, dt):
        result = self.keyboard.handle(inp, dt)
        if result == "cancel":
            self.keyboard = None
            self.state = "list"
        elif result == "done":
            if not self.keyboard.text:
                self._notice("Digite a senha da rede.")
                return
            password = self.keyboard.text
            self.keyboard = None
            self._connect(self.target, password)
        elif result == "nav":
            self.app.audio.play_sfx("navigate")

    def _list(self, inp):
        items = self._items()
        self.index = min(self.index, len(items) - 1)
        if inp.back:
            self._leave()
            return
        if inp.up or inp.down:
            self.index = (self.index + (1 if inp.down else -1)) % len(items)
            self.app.audio.play_sfx("navigate")
        if self.index < self.top:
            self.top = self.index
        elif self.index >= self.top + VISIBLE:
            self.top = self.index - VISIBLE + 1
        if inp.click:
            for index, rect in self._row_rects():
                if rect.collidepoint(inp.mouse):
                    self.index = index
                    self._choose(*items[index])
                    return
        elif inp.confirm:
            self._choose(*items[self.index])

    def _row_rects(self):
        items = self._items()
        y = LIST_CARD.y + 76
        for index in range(self.top, min(len(items), self.top + VISIBLE)):
            yield index, pygame.Rect(LIST_CARD.x + 24, y, LIST_CARD.w - 48, ROW_H)
            y += ROW_H + ROW_GAP

    # ------------------------------------------------------------ desenho
    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        theme.header(surface, fonts, "Internet e Wi-Fi", "Conecte o aparelho para receber atualizações do Letraria.")
        self._draw_status(surface, fonts)
        self._draw_list(surface, fonts)
        if self.toast and self.toast_age < 5.0:
            fill = (22, 101, 52, 240) if self.toast_ok else (127, 29, 29, 240)
            theme.badge(surface, fonts, self.toast, (LIST_CARD.centerx, LIST_CARD.bottom + 14), fill, theme.WHITE,
                        "midtop", 18, "check" if self.toast_ok else "close")
        if self.state == "password":
            self._draw_password(surface, fonts)
        elif self.state == "connecting":
            self._draw_wait(surface, fonts, f"Conectando a {self.target.ssid}…")
        elif self.state == "connected":
            self._draw_connected(surface, fonts)
        hints = {
            "password": [("type", "Digitar"), ("confirm", "Conectar"), ("back", "Cancelar")],
            "list": [("nav", "Escolher rede"), ("confirm", "Conectar"), ("back", "Voltar")],
        }.get(self.state, [("back", "Voltar")])
        if self.state == "password" and self.app.input.device == "controle":
            hints = [("confirm", "Tecla"), ("Y", "Apagar"), ("back", "Cancelar")]
        theme.footer(surface, fonts, self.app.input.device, hints)

    def _draw_status(self, surface, fonts):
        theme.card(surface, STATUS_CARD)
        net = self.app.net
        cx = STATUS_CARD.centerx
        if net.state == "online":
            color, title = theme.GREEN, "Conectado à Internet"
        elif net.state == "offline":
            color, title = theme.RED, "Sem Internet"
        else:
            color, title = theme.GOLD_SOFT, "Verificando…"
        pygame.draw.circle(surface, (*color[:3],), (cx, STATUS_CARD.y + 96), 56, 3)
        theme.icon(surface, "globe" if net.state != "offline" else "wifi_off", (cx, STATUS_CARD.y + 96), 60, color)
        theme.label(surface, fonts, title, 24, (cx, STATUS_CARD.y + 172), theme.WHITE, "midtop")
        active = next((n.ssid for n in self.networks if n.active), None)
        theme.label(surface, fonts, f"Rede: {active}" if active else "Nenhuma rede Wi-Fi conectada", 18,
                    (cx, STATUS_CARD.y + 210), theme.SOFT, "midtop", bold=False)
        surface.blit(theme.plate((STATUS_CARD.w - 60, 1), (255, 255, 255, 40), 0),
                     (STATUS_CARD.x + 30, STATUS_CARD.y + 260))
        rows = [("Versão instalada", local_version())]
        info = self.app.update_info
        if info and info.get("remote"):
            rows.append(("Versão no GitHub", info["remote"]))
            rows.append(("Situação", "Nova versão!" if info.get("newer") else "Em dia"))
        elif net.state == "online":
            rows.append(("Atualizações", "verificando…"))
        else:
            rows.append(("Atualizações", "precisa de Internet"))
        y = STATUS_CARD.y + 282
        for key, value in rows:
            theme.label(surface, fonts, key, 17, (STATUS_CARD.x + 32, y), theme.MUTED, bold=False)
            theme.label(surface, fonts, value, 20, (STATUS_CARD.x + 32, y + 22), theme.TEXT)
            y += 62

    def _draw_list(self, surface, fonts):
        theme.card(surface, LIST_CARD)
        theme.label(surface, fonts, "Redes disponíveis", 24, (LIST_CARD.x + 28, LIST_CARD.y + 24), theme.WHITE)
        if self.state == "scan":
            theme.spinner(surface, (LIST_CARD.centerx, LIST_CARD.centery), 22, self.time)
            theme.label(surface, fonts, "Procurando redes Wi-Fi…", 22, (LIST_CARD.centerx, LIST_CARD.centery + 44),
                        theme.SOFT, "midtop", bold=False)
            return
        theme.label(surface, fonts, f"{len(self.networks)} encontrada(s)", 17,
                    (LIST_CARD.right - 28, LIST_CARD.y + 30), theme.MUTED, "topright", bold=False)
        items = self._items()
        active_list = self.state == "list"
        for index, rect in self._row_rects():
            kind, net = items[index]
            focused = active_list and index == self.index
            if kind == "rescan":
                theme.menu_row(surface, fonts, rect, "Procurar redes de novo", focused, "refresh", tick=self.app.tick, size=22)
            elif kind == "back":
                theme.menu_row(surface, fonts, rect, "Voltar", focused, "back", tick=self.app.tick, size=22)
            else:
                tags = []
                if net.active:
                    tags.append("Conectada")
                elif net.known:
                    tags.append("Salva")
                if net.secure:
                    tags.append("Protegida")
                theme.menu_row(surface, fonts, rect, net.ssid, focused, theme.wifi_icon_for(net.signal),
                               value=f"{net.signal}%", note=" · ".join(tags) or "Aberta", tick=self.app.tick, size=22)
                if net.secure:
                    theme.icon(surface, "lock", (rect.right - 92, rect.centery), 18,
                               theme.INK if focused else theme.MUTED)
        if len(items) > VISIBLE:
            track = pygame.Rect(LIST_CARD.right - 12, LIST_CARD.y + 76, 4, VISIBLE * (ROW_H + ROW_GAP) - ROW_GAP)
            pygame.draw.rect(surface, (51, 65, 85), track, border_radius=2)
            size = max(24, int(track.h * VISIBLE / len(items)))
            pos = int((track.h - size) * self.top / max(1, len(items) - VISIBLE))
            pygame.draw.rect(surface, theme.GOLD, (track.x, track.y + pos, 4, size), border_radius=2)

    def _draw_password(self, surface, fonts):
        rect = pygame.Rect(170, 96, 940, 530)
        theme.modal(surface, fonts, rect, f"Senha de {self.target.ssid}", "lock")
        field = pygame.Rect(rect.x + 50, rect.y + 96, rect.w - 100, 64)
        self.keyboard.draw_field(surface, fonts, field)
        keys = pygame.Rect(rect.x + 40, field.bottom + 26, rect.w - 80, OnScreenKeyboard.height())
        self.keyboard.draw(surface, fonts, keys, self.app.tick)

    def _draw_wait(self, surface, fonts, message):
        rect = pygame.Rect(390, 250, 500, 200)
        theme.dim(surface, 150)
        theme.card(surface, rect, 26, 240, theme.GOLD)
        theme.spinner(surface, (rect.centerx, rect.y + 72), 24, self.time)
        theme.label(surface, fonts, message, 22, (rect.centerx, rect.y + 120), theme.WHITE, "midtop")
        theme.label(surface, fonts, "Isso pode levar alguns segundos.", 17, (rect.centerx, rect.y + 152),
                    theme.MUTED, "midtop", bold=False)

    def _draw_connected(self, surface, fonts):
        rect = pygame.Rect(390, 230, 500, 240)
        theme.dim(surface, 150)
        theme.card(surface, rect, 26, 240, theme.GREEN)
        pygame.draw.circle(surface, theme.GREEN, (rect.centerx, rect.y + 76), 40)
        theme.icon(surface, "check", (rect.centerx, rect.y + 76), 44, theme.INK)
        theme.label(surface, fonts, "Conectado!", 30, (rect.centerx, rect.y + 132), theme.WHITE, "midtop")
        theme.label(surface, fonts, f"Rede {self.target.ssid}", 19, (rect.centerx, rect.y + 176), theme.SOFT,
                    "midtop", bold=False)
