"""Ranking estilo arcade: iniciais de 3 letras, estrelas e tempo até zerar."""

from __future__ import annotations

import pygame

from data.speech import RANKING_PROMPT, RANKING_SAVED
from graphics.art import Backdrop
from graphics.look import GOLD, WHITE, text
from ui import theme

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def format_time(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    return f"{minutes:02d}:{secs:02d}"


class RankingScene:
    def __init__(
        self,
        app,
        stars: int | None = None,
        seconds: int | None = None,
        enter: bool = True,
        origin: str = "title",
    ):
        self.app = app
        self.origin = origin if origin in {"title", "progress"} else "title"
        self.backdrop = Backdrop("story_final", darken=140)
        profile = app.profile
        self.stars = int(stars if stars is not None else (app.save.total_stars(profile) if profile else 0))
        self.seconds = int(
            seconds if seconds is not None else (app.save.adventure_seconds(profile) if profile else 0)
        )
        self.mode = "entry" if enter else "board"
        self.letters = [0, 0, 0]
        self.slot = 0
        self.blink = 0.0
        self.board = app.save.ranking_board()
        self.highlight_id = None

    def on_enter(self):
        self.app.audio.play_music("victory")
        if self.mode == "entry":
            self.app.speak(RANKING_PROMPT, "narradora")

    def _initials(self) -> str:
        return "".join(ALPHABET[index] for index in self.letters)

    def _nudge(self, delta: int) -> None:
        self.letters[self.slot] = (self.letters[self.slot] + delta) % len(ALPHABET)
        self.app.audio.play_sfx("navigate")
        self.blink = 0.0

    def _advance(self) -> None:
        if self.slot < 2:
            self.slot += 1
            self.app.audio.play_sfx("select")
            self.blink = 0.0
            return
        self._submit()

    def _submit(self) -> None:
        entry_id = self.app.save.add_ranking(self._initials(), self.stars, self.seconds)
        self.board = self.app.save.ranking_board()
        self.highlight_id = entry_id
        self.mode = "board"
        self.app.audio.play_sfx("fanfare")
        self.app.speak(RANKING_SAVED, "leo")

    def _leave(self) -> None:
        self.app.goto(self.origin)

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        self.blink += dt
        if self.mode == "board":
            if inp.confirm or inp.back or inp.click:
                self.app.audio.play_sfx("select")
                self._leave()
            return

        chars = getattr(inp, "chars", "") or ""
        for glyph in chars:
            letter = glyph.upper()
            if letter in ALPHABET:
                self.letters[self.slot] = ALPHABET.index(letter)
                self.app.audio.play_sfx("navigate")
                self._advance()

        if inp.up:
            self._nudge(1)
        elif inp.down:
            self._nudge(-1)
        elif inp.left:
            self.slot = (self.slot - 1) % 3
            self.app.audio.play_sfx("navigate")
            self.blink = 0.0
        elif inp.right:
            self.slot = (self.slot + 1) % 3
            self.app.audio.play_sfx("navigate")
            self.blink = 0.0
        elif inp.confirm or (inp.click and self._entry_rect().collidepoint(inp.mouse)):
            self._advance()
        elif inp.back:
            if self.slot > 0:
                self.slot -= 1
                self.app.audio.play_sfx("navigate")
            else:
                self.mode = "board"
                self.board = self.app.save.ranking_board()
                self.app.audio.play_sfx("select")

    def _entry_rect(self) -> pygame.Rect:
        return pygame.Rect(390, 250, 500, 120)

    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        card = pygame.Rect(180, 36, 920, 624)
        theme.card(surface, card, 26, 236, GOLD)
        theme.icon(surface, "trophy", (card.centerx, 82), 44, GOLD)
        text(surface, fonts, "Ranking dos leitores", 36, (card.centerx, 110), WHITE, None, "midtop")
        chip = theme.badge(surface, fonts, f"{self.stars} estrelas", (card.centerx - 8, 160), (*GOLD, 255), theme.INK,
                           "topright", 17, "star")
        theme.badge(surface, fonts, f"Tempo {format_time(self.seconds)}", (card.centerx + 8, chip.y),
                    (255, 255, 255, 34), WHITE, "topleft", 17)
        if self.mode == "entry":
            self._draw_entry(surface, fonts, card)
            hints = [("adjust", "Letra"), ("nav", "Trocar"), ("confirm", "Próxima")]
        else:
            self._draw_board(surface, fonts, card)
            hints = [("confirm", "Voltar")]
        theme.footer(surface, fonts, self.app.input.device, hints)

    def _draw_entry(self, surface, fonts, card):
        text(surface, fonts, "Digite 3 letras do seu nome", 24, (card.centerx, 210), WHITE, None, "midtop")
        box = self._entry_rect()
        surface.blit(theme.plate(box.size, (2, 6, 23, 230), 18, (*GOLD, 220), 2), box.topleft)
        for index, letter_i in enumerate(self.letters):
            x = box.x + 90 + index * 140
            focused = index == self.slot and (int(self.blink * 3) % 2 == 0)
            color = GOLD if focused else WHITE
            text(surface, fonts, ALPHABET[letter_i], 72, (x, box.centery), color, None, "center")
            if focused:
                pygame.draw.line(surface, GOLD, (x - 28, box.bottom - 22), (x + 28, box.bottom - 22), 3)

    def _draw_board(self, surface, fonts, card):
        if not self.board:
            text(surface, fonts, "Ainda não há nomes no ranking.", 24, (card.centerx, 360), (203, 213, 225), None, "center")
            return
        y = 214
        medals = {1: GOLD, 2: (203, 213, 225), 3: (217, 119, 6)}
        theme.label(surface, fonts, "POSIÇÃO", 14, (290, y), theme.MUTED)
        theme.label(surface, fonts, "NOME", 14, (380, y), theme.MUTED)
        theme.label(surface, fonts, "ESTRELAS", 14, (580, y), theme.MUTED)
        theme.label(surface, fonts, "TEMPO", 14, (820, y), theme.MUTED)
        y += 26
        for place, row in enumerate(self.board, start=1):
            mine = self.highlight_id is not None and row["id"] == self.highlight_id
            line = pygame.Rect(260, y, 760, 36)
            fill = (250, 204, 21, 60) if mine else ((255, 255, 255, 18) if place % 2 else (255, 255, 255, 8))
            surface.blit(theme.plate(line.size, fill, 10, (*GOLD, 255) if mine else None, 2), line.topleft)
            tint = GOLD if mine else WHITE
            if place in medals:
                pygame.draw.circle(surface, medals[place], (line.x + 44, line.centery), 14)
                theme.label(surface, fonts, str(place), 16, (line.x + 44, line.centery), theme.INK, "center")
            else:
                theme.label(surface, fonts, f"{place:02d}", 18, (line.x + 44, line.centery), theme.SOFT, "center")
            text(surface, fonts, row["initials"], 24, (line.x + 120, line.centery), tint, None, "midleft")
            theme.icon(surface, "star", (line.x + 330, line.centery), 18, GOLD)
            text(surface, fonts, str(row["stars"]), 22, (line.x + 346, line.centery), tint, None, "midleft")
            text(surface, fonts, format_time(row["seconds"]), 22, (line.x + 560, line.centery), tint, None, "midleft")
            y += 40
