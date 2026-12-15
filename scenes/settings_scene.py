"""Configurações enxutas: dificuldade, som, voz, internet e aventura."""

from __future__ import annotations

import pygame

from core.updater import local_version
from data.speech import PROFILE_RESET, RANKING_RESET
from data.worlds import DIFFICULTIES, DIFFICULTY_LABEL, DIFFICULTY_NOTE
from graphics.art import Backdrop
from ui import theme

# (chave, ícone, rótulo); None separa grupos
ROWS = (
    ("difficulty", "level", "Dificuldade"),
    ("sound", "music", "Música e efeitos"),
    ("voice", "voice", "Vozes"),
    None,
    ("wifi", "wifi", "Internet e Wi-Fi"),
    ("update", "download", "Atualizar o jogo"),
    None,
    ("story", "book", "Ver a história de novo"),
    ("reset", "trash", "Apagar progresso"),
    ("clear_ranking", "trophy", "Zerar ranking"),
    None,
    ("back", "back", "Voltar"),
)
HELP = {
    "sound": "Volume da música de fundo e dos efeitos do jogo.",
    "voice": "Volume das falas da narradora, do Léo e do Papaletras. Em 0% as vozes ficam desligadas.",
    "wifi": "Procure redes Wi-Fi e conecte o aparelho à Internet para receber atualizações.",
    "update": "Confere no GitHub se existe uma versão nova do Letraria e instala sozinho. "
              "O progresso não é apagado.",
    "story": "Assista de novo à história do começo da aventura.",
    "reset": "Apaga as estrelas e fases da última aventura. Não dá para desfazer.",
    "clear_ranking": "Remove todos os nomes do ranking. Não dá para desfazer.",
    "back": "Volta para a tela anterior.",
}
DANGER = {"reset", "clear_ranking"}
LIST = pygame.Rect(64, 128, 640, 520)
INFO = pygame.Rect(736, 128, 480, 520)
ROW_H = 44
ROW_GAP = 6
GROUP_GAP = 14
SLIDER_KEYS = {"sound", "voice"}
STEP = 0.1


class SettingsScene:
    def __init__(self, app, origin="title"):
        self.app = app
        self.origin = origin
        self.keys = [row[0] for row in ROWS if row]
        self.index = 0
        self.armed = None
        self.backdrop = Backdrop("keyart", darken=150)

    def on_enter(self):
        self.app.audio.play_music("title")

    # ------------------------------------------------------------ valores
    def _sound(self) -> float:
        return float(self.app.settings.get("music", 0.55))

    def _voice(self) -> float:
        s = self.app.settings
        return float(s.get("voice", 1.0)) if s.get("narration", True) else 0.0

    def _set_sound(self, value: float) -> None:
        value = round(min(1.0, max(0.0, value)), 2)
        self.app.settings["music"] = value
        self.app.settings["sfx"] = round(min(1.0, value * 1.45), 2)
        self.app.apply_settings()

    def _set_voice(self, value: float) -> None:
        value = round(min(1.0, max(0.0, value)), 2)
        if value > 0:
            self.app.settings["voice"] = value
        self.app.settings["narration"] = value > 0
        self.app.apply_settings()

    # ------------------------------------------------------------ entrada
    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        if inp.up or inp.down:
            self.index = (self.index + (1 if inp.down else -1)) % len(self.keys)
            self.armed = None
            self.app.audio.play_sfx("navigate")
        elif inp.click:
            for index, rect in self._rects():
                if rect.collidepoint(inp.mouse):
                    if index != self.index:
                        self.armed = None
                    self.index = index
                    if self.keys[index] in SLIDER_KEYS:
                        self._slide_to(inp.mouse[0], rect)
                    else:
                        self._activate()
                    break
        elif inp.left or inp.right:
            self._adjust(1 if inp.right else -1)
        elif inp.confirm:
            self._activate()
        elif inp.back:
            self._leave()

    def _slide_to(self, x, rect):
        track = pygame.Rect(rect.right - 220, rect.y, 200, rect.h)
        if track.x - 10 <= x <= track.right + 10:
            value = round((x - track.x) / track.w * 10) / 10
            (self._set_sound if self.keys[self.index] == "sound" else self._set_voice)(value)
            self._persist()

    def _adjust(self, direction: int) -> None:
        key = self.keys[self.index]
        if key == "sound":
            self._set_sound(self._sound() + direction * STEP)
        elif key == "voice":
            self._set_voice(self._voice() + direction * STEP)
        elif key == "difficulty":
            current = DIFFICULTIES.index(self.app.difficulty)
            value = DIFFICULTIES[(current + direction) % len(DIFFICULTIES)]
            self.app.set_difficulty(value)
            self.app.speak(DIFFICULTY_NOTE[value])
        else:
            return
        self._persist()
        self.app.audio.play_sfx("navigate")

    def _activate(self) -> None:
        key = self.keys[self.index]
        here = ("settings", {"origin": self.origin})
        if key in {"sound", "voice", "difficulty"}:
            self._adjust(1)
            return
        self.app.audio.play_sfx("select")
        if key == "wifi":
            self._persist()
            self.app.goto("wifi", back=here)
        elif key == "update":
            self._persist()
            self.app.goto("update", back=here)
        elif key == "story":
            self._persist()
            if self.app.profile is None:
                self.app.start_profile(self.app.save.latest_profile() or self.app.save.create_profile("Jogador"))
            self.app.play_prologue(then=lambda: self.app.goto("settings", origin=self.origin))
        elif key in DANGER:
            if self.armed != key:
                self.armed = key
                return
            self.armed = None
            if key == "reset" and self.app.profile:
                self.app.profile = self.app.save.reset_profile(self.app.profile["id"])
                self.app.start_profile(self.app.profile)
                self.app.speak(PROFILE_RESET)
            elif key == "clear_ranking":
                self.app.save.clear_ranking()
                self.app.speak(RANKING_RESET)
            self._persist()
        elif key == "back":
            self._leave()

    def _persist(self):
        self.app.persist_settings()

    def _leave(self):
        self._persist()
        if self.origin == "map" and self.app.profile:
            self.app.goto("map")
        else:
            self.app.goto("title")

    # ------------------------------------------------------------ desenho
    def _rects(self):
        y = LIST.y + 24
        index = 0
        for row in ROWS:
            if row is None:
                y += GROUP_GAP
                continue
            yield index, pygame.Rect(LIST.x + 20, y, LIST.w - 40, ROW_H)
            y += ROW_H + ROW_GAP
            index += 1

    def _value(self, key):
        net = self.app.net
        if key == "difficulty":
            return DIFFICULTY_LABEL[self.app.difficulty]
        if key == "wifi":
            return {"online": "Conectado", "offline": "Sem Internet", "verificando": "Verificando…"}.get(
                net.state, "Desligado")
        if key == "update":
            info = self.app.update_info
            if info and info.get("newer"):
                return f"Nova: {info['remote']}"
            return f"v{local_version()}"
        if key in DANGER and self.armed == key:
            return "Confirmar?"
        return None

    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        tick = self.app.tick
        theme.header(surface, fonts, "Configurações", "Ajuste o jogo do seu jeito.")
        theme.card(surface, LIST)
        labels = {row[0]: row for row in ROWS if row}
        for index, rect in self._rects():
            key, icon_name, text_ = labels[self.keys[index]]
            focused = index == self.index
            if key == "sound":
                theme.menu_row(surface, fonts, rect, text_, focused, icon_name, ratio=self._sound(), tick=tick, size=22)
            elif key == "voice":
                ratio = self._voice()
                theme.menu_row(surface, fonts, rect, text_, focused, icon_name, ratio=ratio,
                               value="Desligadas" if ratio <= 0 else None, tick=tick, size=22)
            else:
                theme.menu_row(surface, fonts, rect, text_, focused, icon_name, value=self._value(key),
                               danger=key in DANGER, arrows=key == "difficulty", tick=tick, size=22)
        self._draw_info(surface, fonts)
        key = self.keys[self.index]
        if key in SLIDER_KEYS or key == "difficulty":
            hints = [("nav", "Escolher"), ("adjust", "Ajustar"), ("back", "Voltar")]
        else:
            hints = [("nav", "Escolher"), ("confirm", "Abrir" if key in {"wifi", "update", "story"} else "Confirmar"),
                     ("back", "Voltar")]
        theme.footer(surface, fonts, self.app.input.device, hints)

    def _draw_info(self, surface, fonts):
        theme.card(surface, INFO)
        key = self.keys[self.index]
        row = next(r for r in ROWS if r and r[0] == key)
        danger = key in DANGER
        accent = theme.RED if danger else theme.GOLD
        pygame.draw.circle(surface, accent, (INFO.x + 64, INFO.y + 70), 36)
        theme.icon(surface, row[1], (INFO.x + 64, INFO.y + 70), 38, theme.INK)
        theme.label(surface, fonts, row[2], 28, (INFO.x + 116, INFO.y + 70), theme.WHITE, "midleft")
        body = pygame.Rect(INFO.x + 36, INFO.y + 134, INFO.w - 72, 200)
        if key == "difficulty":
            y = body.y
            for level in DIFFICULTIES:
                chosen = level == self.app.difficulty
                box = pygame.Rect(body.x, y, body.w, 92)
                fill = (250, 204, 21, 40) if chosen else (255, 255, 255, 12)
                border = (250, 204, 21, 200) if chosen else (255, 255, 255, 30)
                surface.blit(theme.plate(box.size, fill, 14, border, 2 if chosen else 1), box.topleft)
                theme.label(surface, fonts, DIFFICULTY_LABEL[level], 22, (box.x + 18, box.y + 12),
                            theme.GOLD_SOFT if chosen else theme.TEXT)
                if chosen:
                    theme.icon(surface, "check", (box.right - 26, box.y + 24), 20, theme.GOLD)
                theme.paragraph(surface, fonts, DIFFICULTY_NOTE[level], 16, pygame.Rect(box.x + 18, box.y + 44,
                                box.w - 36, 44), theme.SOFT, max_lines=2)
                y += 104
            return
        y = theme.paragraph(surface, fonts, HELP.get(key, ""), 20, body, theme.SOFT)
        if danger and self.armed == key:
            theme.badge(surface, fonts, "Aperte de novo para confirmar", (body.x, y + 18), (127, 29, 29, 255),
                        theme.WHITE, "topleft", 17, "trash")
        if key == "wifi":
            net = self.app.net
            state = {"online": ("Conectado à Internet", theme.GREEN), "offline": ("Sem Internet", theme.RED)}.get(
                net.state, ("Verificando…", theme.GOLD_SOFT))
            theme.badge(surface, fonts, state[0], (body.x, y + 18), (*state[1], 255), theme.INK, "topleft", 17,
                        "globe")
        if key == "update":
            info = self.app.update_info or {}
            text_ = f"Instalada: {local_version()}"
            if info.get("remote"):
                text_ += f"   ·   GitHub: {info['remote']}"
            theme.label(surface, fonts, text_, 18, (body.x, y + 18), theme.MUTED, bold=False)
