"""Tela inicial: arte-chave, logo LETRARIA, menu principal e avisos do Léo."""

from __future__ import annotations

import math

import pygame

from config import GAME_SUBTITLE, HEIGHT, WIDTH
from core.adaptive_engine import normalize_difficulty
from core.updater import local_version
from data.speech import NET_OFFLINE_ASK, UPDATE_ASK
from data.worlds import DIFFICULTIES, DIFFICULTY_LABEL, DIFFICULTY_NOTE, WORLDS
from graphics.art import Backdrop, load
from graphics.look import draw_leo_plain
from scenes.story_scene import out_cubic
from ui import theme
from ui.widgets import Menu

MENU_BOUNDS = pygame.Rect(64, 300, 380, 350)
_LOGO: pygame.Surface | None = None
_PARTNER_LOGOS: dict[str, pygame.Surface | None] = {}
PARTNER_IFPB_HEIGHT = 80
PARTNER_RFB_HEIGHT = 58
PARTNER_CARD_PAD_X = 16
PARTNER_CARD_PAD_Y = 14
PARTNER_GAP = 10
PLAY_OPTIONS = (
    ("continuar", "Continuar aventura"),
    ("nova", "Nova aventura"),
)
LEVEL_ACCENT = {"facil": theme.GREEN, "intermediario": theme.ORANGE, "dificil": theme.RED}
PROMPT_CARD = pygame.Rect(200, 180, 880, 360)
PROMPT_DELAY = 1.2
CHEAT_GAP = 1.2
CHEAT_CHIME_HOLD = 0.48  # deixa o tinido soar antes de trocar de cena
CHEATS = {
    "zerar": "unlock",
    "final": "ending",
    "portal1": "portal1",
    "portal2": "portal2",
    "portal3": "portal3",
    "portal4": "portal4",
}


def title_logo(width: int = 600, max_height: int = 196) -> pygame.Surface | None:
    """Rosto do jogo: grande o bastante para ser admirado, sem cobrir o menu."""
    global _LOGO
    source = load("logo_letraria")
    if source is None:
        return None
    height = max(1, int(source.get_height() * width / source.get_width()))
    if height > max_height:
        height = max_height
        width = max(1, int(source.get_width() * height / source.get_height()))
    key = (width, height)
    if _LOGO is None or _LOGO.get_size() != key:
        _LOGO = pygame.transform.smoothscale(source, (width, height))
    return _LOGO


def partner_logo(name: str, height: int) -> pygame.Surface | None:
    """Logo institucional (IFPB / RFB) com fundo transparente."""
    key = f"{name}:{height}"
    if key in _PARTNER_LOGOS:
        return _PARTNER_LOGOS[key]
    source = load(name)
    if source is None:
        _PARTNER_LOGOS[key] = None
        return None
    width = max(1, int(source.get_width() * height / source.get_height()))
    sheet = pygame.transform.smoothscale(source, (width, height))
    _PARTNER_LOGOS[key] = sheet
    return sheet


def draw_partner_logos(surface: pygame.Surface) -> None:
    """IFPB acima da RFB, num cartão claro no canto inferior direito."""
    ifpb = partner_logo("logo_ifpb", PARTNER_IFPB_HEIGHT)
    rfb = partner_logo("logo_rfb", PARTNER_RFB_HEIGHT)
    logos = [logo for logo in (ifpb, rfb) if logo is not None]
    if not logos:
        return
    inner_w = max(logo.get_width() for logo in logos)
    inner_h = sum(logo.get_height() for logo in logos) + PARTNER_GAP * (len(logos) - 1)
    card = pygame.Rect(0, 0, inner_w + PARTNER_CARD_PAD_X * 2, inner_h + PARTNER_CARD_PAD_Y * 2)
    card.bottomright = (WIDTH - 28, HEIGHT - 24)
    theme.shadow(surface, card, 18, 6, 90)
    surface.blit(theme.plate(card.size, (255, 255, 255, 236), 18, (226, 232, 240, 255), 1), card.topleft)
    y = card.y + PARTNER_CARD_PAD_Y
    for logo in logos:
        surface.blit(logo, (card.centerx - logo.get_width() // 2, y))
        y += logo.get_height() + PARTNER_GAP


class TitleScene:
    def __init__(self, app):
        self.app = app
        self.time = 0.0
        self.backdrop = Backdrop("keyart")
        self.profile = app.save.latest_profile()
        self.has_progress = bool(
            self.profile and (self.profile["phases"] or self.profile["story"].get("seen_prologue"))
        )
        self.menu = Menu([
            ("jogar", "Jogar"),
            ("progresso", "Progresso"),
            ("ajustes", "Configurações"),
            ("sobre", "Sobre"),
            ("sair", "Sair"),
        ], row_height=62)
        self.choosing = False
        self.choosing_play = False
        self.play_index = 0
        self.resume = False
        self.level = 0
        self.prompt = None  # "offline" | "update"
        self.prompt_focus = 0
        self._cheat = ""
        self._cheat_age = 0.0
        self._cheat_pending = ""
        self._cheat_hold = 0.0

    def on_enter(self):
        self.app.audio.play_music("title")
        self.profile = self.app.save.latest_profile()
        self.has_progress = bool(
            self.profile and (self.profile["phases"] or self.profile["story"].get("seen_prologue"))
        )
        if not self.app.welcomed:
            self.app.welcomed = True
            self.app.speak(self.app.welcome_line(), "leo")

    def _run_cheat(self, action: str) -> None:
        if action == "unlock":
            self.app.cheat_unlock_all()
            self.profile = self.app.profile
            self.has_progress = True
        elif action == "ending":
            self.app.cheat_show_ending()
        elif action.startswith("portal"):
            # só mostra a transição e volta ao menu, sem mexer no progresso
            origin = int(action[-1])
            self.app.goto("portal", origin=origin, target=origin + 1, on_done=lambda: self.app.goto("title"))

    def _feed_cheat(self, dt, inp) -> bool:
        """Lê digitação rápida no menu; devolve True se um macete disparou."""
        if self._cheat_pending:
            self._cheat_hold -= dt
            if self._cheat_hold <= 0:
                action = self._cheat_pending
                self._cheat_pending = ""
                self._run_cheat(action)
            return True
        self._cheat_age += dt
        if self._cheat and self._cheat_age > CHEAT_GAP:
            self._cheat = ""
        chars = getattr(inp, "chars", "") or ""
        if not chars:
            return False
        for glyph in chars:
            self._cheat += glyph
            self._cheat_age = 0.0
            for word, action in CHEATS.items():
                if self._cheat.endswith(word):
                    self._cheat = ""
                    self.app.audio.play_sfx("cheat")
                    if action == "ending" or action.startswith("portal"):
                        # Troca imediata corta o tinido; espera ele soar.
                        self._cheat_pending = action
                        self._cheat_hold = CHEAT_CHIME_HOLD
                    else:
                        self._run_cheat(action)
                    return True
        if len(self._cheat) > 12:
            self._cheat = self._cheat[-12:]
        return False

    # ------------------------------------------------------------ avisos do Léo
    def _maybe_prompt(self) -> None:
        if self.prompt or self.choosing or self.choosing_play or self.time < PROMPT_DELAY or self.app.audio.busy:
            return
        app = self.app
        if app.net.state == "offline" and not app.asked_network:
            app.asked_network = True
            self._open_prompt("offline", NET_OFFLINE_ASK)
        elif (app.update_info or {}).get("newer") and not app.asked_update:
            app.asked_update = True
            self._open_prompt("update", UPDATE_ASK)

    def _open_prompt(self, kind: str, line: str) -> None:
        self.prompt = kind
        self.prompt_focus = 0
        self.app.audio.play_sfx("select")
        self.app.speak(line, "leo")

    def _prompt_buttons(self):
        if self.prompt == "offline":
            return [("yes", "Sim, conectar", "wifi"), ("no", "Agora não", None)]
        return [("yes", "Atualizar agora", "download"), ("no", "Depois", None)]

    def _prompt_rects(self):
        right = PROMPT_CARD.right - 40
        return [pygame.Rect(right - 520, PROMPT_CARD.bottom - 96, 260, 60),
                pygame.Rect(right - 240, PROMPT_CARD.bottom - 96, 240, 60)]

    def _handle_prompt(self, inp) -> None:
        buttons = self._prompt_buttons()
        picked = None
        if inp.left or inp.right:
            self.prompt_focus = (self.prompt_focus + (1 if inp.right else -1)) % len(buttons)
            self.app.audio.play_sfx("navigate")
        if inp.click:
            for index, rect in enumerate(self._prompt_rects()):
                if rect.collidepoint(inp.mouse):
                    picked = buttons[index][0]
        elif inp.confirm:
            picked = buttons[self.prompt_focus][0]
        elif inp.back:
            picked = "no"
        if picked is None:
            return
        kind, self.prompt = self.prompt, None
        self.app.audio.stop_voice()
        self.app.audio.play_sfx("select")
        if picked == "yes" and kind == "offline":
            self.app.goto("wifi", back=("title", {}))
        elif picked == "yes":
            self.app.goto("update", back=("title", {}), start=True)

    # ------------------------------------------------------------ quadro
    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.time += dt
        self.backdrop.update(dt)
        if self.prompt:
            self._handle_prompt(inp)
            return
        if not self.choosing and not self.choosing_play and self._feed_cheat(dt, inp):
            return
        if self.choosing_play:
            self._choose_play(inp)
            return
        if self.choosing:
            self._choose_level(inp)
            return
        self._maybe_prompt()
        if self.prompt:
            return
        choice = self.menu.handle(inp, MENU_BOUNDS)
        if choice == "__nav__":
            self.app.audio.play_sfx("navigate")
        elif choice == "jogar":
            self.app.audio.play_sfx("select")
            if self.has_progress:
                self.choosing_play = True
                self.play_index = 0
                self.app.speak(self.app.ui_line("choose_play") or "Continuar aventura ou nova aventura?", "leo")
            else:
                self._open_levels()
        elif choice == "progresso":
            if self.profile is None:
                from data.speech import PROGRESS_EMPTY

                self.app.speak(PROGRESS_EMPTY)
                return
            self.app.start_profile(self.profile)
            self.app.goto("progress")
        elif choice == "ajustes":
            if self.profile:
                self.app.start_profile(self.profile)
            self.app.goto("settings", origin="title")
        elif choice == "sobre":
            self.app.audio.play_sfx("select")
            self.app.goto("about")
        elif choice == "sair":
            self.app.quit()

    def _open_levels(self, resume: bool = False):
        self.choosing = True
        self.choosing_play = False
        self.resume = resume
        if resume and self.profile is not None:
            self.app.start_profile(self.profile)
        suggested = normalize_difficulty(self.app.settings.get("suggested_difficulty", self.app.difficulty))
        self.level = DIFFICULTIES.index(suggested)
        self.app.speak(self.app.ui_line("choose_difficulty"), "leo")

    def _play_rects(self):
        return [pygame.Rect(340, 262 + index * 112, 600, 96) for index in range(len(PLAY_OPTIONS))]

    def _choose_play(self, inp):
        if inp.back:
            self.choosing_play = False
            return
        moved = False
        if inp.up or inp.left:
            self.play_index = (self.play_index - 1) % len(PLAY_OPTIONS)
            moved = True
        elif inp.down or inp.right:
            self.play_index = (self.play_index + 1) % len(PLAY_OPTIONS)
            moved = True
        if moved:
            self.app.audio.play_sfx("navigate")
            self.app.speak(PLAY_OPTIONS[self.play_index][1], "leo")
        picked = inp.confirm
        if inp.click:
            for index, rect in enumerate(self._play_rects()):
                if rect.collidepoint(inp.mouse):
                    self.play_index = index
                    picked = True
        if not picked:
            return
        self.app.audio.play_sfx("select")
        key = PLAY_OPTIONS[self.play_index][0]
        self.choosing_play = False
        if key == "continuar":
            self.app.start_profile(self.profile)
            self.app.begin_adventure()
        else:
            self._open_levels()

    def _level_rects(self):
        return [pygame.Rect(340, 218 + index * 108, 600, 94) for index in range(len(DIFFICULTIES))]

    def _choose_level(self, inp):
        if inp.back:
            self.choosing = False
            if self.has_progress:
                self.choosing_play = True
            return
        moved = False
        if inp.up or inp.left:
            self.level = (self.level - 1) % len(DIFFICULTIES)
            moved = True
        elif inp.down or inp.right:
            self.level = (self.level + 1) % len(DIFFICULTIES)
            moved = True
        if moved:
            self.app.audio.play_sfx("navigate")
            self.app.speak(DIFFICULTY_NOTE[DIFFICULTIES[self.level]])
        picked = inp.confirm
        if inp.click:
            for index, rect in enumerate(self._level_rects()):
                if rect.collidepoint(inp.mouse):
                    self.level = index
                    picked = True
        if picked:
            self.app.audio.play_sfx("select")
            if self.resume and self.profile is not None:
                self.app.start_profile(self.profile)
                self.app.set_difficulty(DIFFICULTIES[self.level])
            else:
                self.app.new_profile(DIFFICULTIES[self.level])
            self.app.play_prologue()

    # ------------------------------------------------------------ desenho
    def draw(self, surface):
        self.backdrop.draw(surface)
        theme.side_fade(surface, 780, 235)
        theme.bottom_fade(surface, 140, 170)
        fonts = self.app.fonts
        slide = int((1 - out_cubic(min(1.0, self.time / 0.75))) * -70)
        logo = title_logo()
        if logo is not None:
            rect = logo.get_rect(topleft=(44 + slide, 40))
            shadow = logo.copy()
            shadow.fill((0, 0, 0, 90), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(shadow, (rect.x + 4, rect.y + 5))
            surface.blit(logo, rect)
            sub_y = rect.bottom + 6
        else:
            theme.label(surface, fonts, "LETRARIA", 84, (64 + slide, 60), theme.WHITE)
            sub_y = 160
        theme.label(surface, fonts, GAME_SUBTITLE, 22, (70 + slide, sub_y), theme.GOLD_SOFT, bold=False)
        overlay_open = self.choosing or self.choosing_play or self.prompt
        self.menu.draw(surface, fonts, self.app.palette, MENU_BOUNDS.move(slide, 0), self.app.tick)
        self._draw_status(surface, fonts)
        if not overlay_open:
            draw_partner_logos(surface)
            theme.footer(surface, fonts, self.app.input.device, [("nav", "Escolher"), ("confirm", "Confirmar")],
                         align="left", y=HEIGHT - 48)
        if self.choosing_play:
            self._draw_play(surface)
        elif self.choosing:
            self._draw_levels(surface)
        elif self.prompt:
            self._draw_prompt(surface)

    def _draw_status(self, surface, fonts):
        net = self.app.net
        info = self.app.update_info or {}
        version = f"v{local_version()}"
        if info.get("newer"):
            theme.badge(surface, fonts, f"Nova versão {info['remote']} disponível", (WIDTH - 32, 32),
                        (*theme.GOLD, 255), theme.INK, "topright", 16, "download")
        elif net.state == "online":
            theme.badge(surface, fonts, f"Online · {version}", (WIDTH - 32, 32), (6, 78, 59, 220), theme.GREEN,
                        "topright", 16, "globe")
        elif net.state == "offline":
            theme.badge(surface, fonts, f"Sem Internet · {version}", (WIDTH - 32, 32), (69, 10, 10, 220),
                        (254, 202, 202), "topright", 16, "wifi_off")
        elif net.state == "verificando":
            theme.badge(surface, fonts, f"Verificando Internet · {version}", (WIDTH - 32, 32), (15, 23, 42, 200),
                        theme.SOFT, "topright", 16, "globe")
        else:
            theme.badge(surface, fonts, version, (WIDTH - 32, 32), (15, 23, 42, 200), theme.SOFT, "topright", 16)

    def _draw_play(self, surface):
        fonts = self.app.fonts
        theme.modal(surface, fonts, pygame.Rect(300, 140, 680, 400), "O que você quer fazer?", "play")
        world = self.app.save.latest_world(self.profile) if self.profile else 1
        notes = {
            "continuar": f"Volte de onde parou · {WORLDS[world]['name']}",
            "nova": "Comece do zero e escolha a dificuldade",
        }
        icons = {"continuar": "play", "nova": "star"}
        for index, (rect, (key, label)) in enumerate(zip(self._play_rects(), PLAY_OPTIONS)):
            theme.option_card(surface, fonts, rect, label, notes[key], index == self.play_index, icons[key],
                              tick=self.app.tick)
        theme.footer(surface, fonts, self.app.input.device, [("nav", "Escolher"), ("confirm", "Confirmar"),
                                                              ("back", "Voltar")])

    def _draw_levels(self, surface):
        fonts = self.app.fonts
        theme.modal(surface, fonts, pygame.Rect(300, 96, 680, 520), "Como você quer jogar?", "level")
        suggested = normalize_difficulty(self.app.settings.get("suggested_difficulty", "facil"))
        for index, (rect, key) in enumerate(zip(self._level_rects(), DIFFICULTIES)):
            theme.option_card(surface, fonts, rect, DIFFICULTY_LABEL[key], DIFFICULTY_NOTE[key], index == self.level,
                              "level", LEVEL_ACCENT[key], "Recomendado" if key == suggested else None,
                              tick=self.app.tick)
        theme.footer(surface, fonts, self.app.input.device, [("nav", "Escolher"), ("confirm", "Começar"),
                                                              ("back", "Voltar")])

    def _draw_prompt(self, surface):
        fonts = self.app.fonts
        card = PROMPT_CARD
        theme.dim(surface, 170)
        theme.card(surface, card, 28, 242, theme.GOLD)
        stage = pygame.Rect(card.x + 24, card.y + 24, 220, card.h - 48)
        surface.blit(theme.plate(stage.size, (56, 189, 248, 40), 22), stage.topleft)
        sway = math.sin(self.app.tick * 3.0) * 5
        draw_leo_plain(surface, stage.centerx, stage.centery + 110, 210, sway)
        x = stage.right + 36
        theme.label(surface, fonts, "Léo", 20, (x, card.y + 34), theme.GOLD)
        title = "Vamos nos conectar?" if self.prompt == "offline" else "Atualização disponível!"
        theme.label(surface, fonts, title, 32, (x, card.y + 60), theme.WHITE)
        line = NET_OFFLINE_ASK if self.prompt == "offline" else UPDATE_ASK
        if self.prompt == "update":
            info = self.app.update_info or {}
            line = f"{UPDATE_ASK} Versão {info.get('remote', '')} (você tem a {local_version()})."
        theme.paragraph(surface, fonts, line, 22, pygame.Rect(x, card.y + 112, card.right - x - 40, 120),
                        theme.SOFT)
        for index, ((key, text_, icon_name), rect) in enumerate(zip(self._prompt_buttons(), self._prompt_rects())):
            theme.button(surface, fonts, rect, text_, index == self.prompt_focus, icon_name, tick=self.app.tick)
        theme.footer(surface, fonts, self.app.input.device, [("adjust", "Escolher"), ("confirm", "Confirmar"),
                                                              ("back", "Agora não")])
