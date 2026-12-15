"""Tela Sobre: lê e exibe o arquivo desenvolvedores.md."""

from __future__ import annotations

import re
from pathlib import Path

import pygame

from config import HEIGHT, WIDTH
from graphics.art import Backdrop, load
from graphics.look import GOLD, WHITE, text
from ui import theme

ROOT = Path(__file__).resolve().parents[1]
ABOUT_FILE = ROOT / "desenvolvedores.md"
BACK_BUTTON = pygame.Rect(WIDTH // 2 - 140, HEIGHT - 82, 280, 54)


def load_about_lines() -> list[tuple[str, str]]:
    """Devolve (estilo, texto) a partir do Markdown simples."""
    if not ABOUT_FILE.exists():
        return [("body", "Arquivo desenvolvedores.md não encontrado.")]
    raw = ABOUT_FILE.read_text(encoding="utf-8")
    rows: list[tuple[str, str]] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            rows.append(("gap", ""))
            continue
        if stripped.startswith("# "):
            rows.append(("h1", stripped[2:].strip()))
        elif stripped.startswith("## "):
            rows.append(("h2", stripped[3:].strip()))
        elif stripped.startswith("- "):
            rows.append(("bullet", stripped[2:].strip()))
        else:
            rows.append(("body", _plain(stripped)))
    return rows


def _plain(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return text


class AboutScene:
    def __init__(self, app):
        self.app = app
        self.backdrop = Backdrop("keyart", darken=160)
        self.rows = load_about_lines()
        self.scroll = 0.0
        self.max_scroll = 0.0
        self._scaled_logo = None

    def on_enter(self):
        self.app.audio.play_music("title")
        self.scroll = 0.0

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        if inp.up:
            self.scroll = max(0.0, self.scroll - 48)
        elif inp.down:
            self.scroll = min(self.max_scroll, self.scroll + 48)
        if inp.back or inp.confirm or (inp.click and BACK_BUTTON.collidepoint(inp.mouse)):
            if inp.confirm or inp.back or inp.click:
                self.app.audio.play_sfx("select")
                self.app.goto("title")

    def _logo(self):
        if self._scaled_logo is None:
            logo = load("logo_letraria")
            if logo is not None:
                width = min(480, logo.get_width())
                height = int(logo.get_height() * width / logo.get_width())
                self._scaled_logo = pygame.transform.smoothscale(logo, (width, height))
        return self._scaled_logo

    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        card = pygame.Rect(140, 32, 1000, HEIGHT - 132)
        theme.card(surface, card, 26, 236, GOLD)
        scaled = self._logo()
        y = card.y + 28 - self.scroll
        if scaled is not None:
            height = scaled.get_height()
            surface.set_clip(card.inflate(-8, -8))
            surface.blit(scaled, scaled.get_rect(midtop=(card.centerx, int(y))))
            y += height + 18
        else:
            text(surface, fonts, "Sobre o Letraria", 40, (card.centerx, y), WHITE, None, "midtop")
            y += 56
        content_top = y
        for kind, content in self.rows:
            if kind == "gap":
                y += 14
                continue
            if kind == "h1":
                size, color, pad = 34, GOLD, 18
            elif kind == "h2":
                size, color, pad = 26, (254, 240, 138), 14
            elif kind == "bullet":
                size, color, pad = 22, WHITE, 8
                content = "•  " + content
            else:
                size, color, pad = 22, (226, 232, 240), 8
            width = card.w - 80
            lines = fonts.wrap(content, size, width) if content else [""]
            for line in lines:
                if card.y + 16 < y + size < card.bottom - 16:
                    text(surface, fonts, line, size, (card.x + 40, y), color, None, "topleft")
                y += size + 6
            y += pad
        surface.set_clip(None)
        self.max_scroll = max(0.0, y - content_top - (card.h - 160))
        theme.button(surface, fonts, BACK_BUTTON, "Voltar", True, "back", tick=self.app.tick)
        if self.max_scroll > 0:
            theme.footer(surface, fonts, self.app.input.device, [("nav", "Rolar")], align="left", y=BACK_BUTTON.y + 12)
