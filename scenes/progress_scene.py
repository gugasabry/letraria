"""Resumo do progresso por mundo e exportação para a pesquisa."""

from __future__ import annotations

import pygame

from data.worlds import DIFFICULTY_LABEL, WORLD_COUNT, WORLDS
from graphics.art import Backdrop
from ui import theme

CARD = pygame.Rect(64, 124, 1152, 412)
EXPORT_BUTTON = pygame.Rect(636, 612, 280, 52)
RANKING_BUTTON = pygame.Rect(936, 612, 280, 52)
BUTTONS = (EXPORT_BUTTON, RANKING_BUTTON)


class ProgressScene:
    def __init__(self, app):
        self.app = app
        self.notice = ""
        self.focus = 0
        self.backdrop = Backdrop("story_mundos", darken=150)

    def on_enter(self):
        self.app.audio.play_music("title")
        self.app.reload_profile()

    def _export(self) -> None:
        paths = self.app.save.export_summary(self.app.profile["id"])
        self.notice = f"Resumo salvo em {paths['json'].parent}"
        self.app.audio.play_sfx("reward")

    def _open_ranking(self) -> None:
        self.app.audio.play_sfx("select")
        self.app.goto("ranking", enter=False, origin="progress")

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        if inp.back:
            self.app.goto("title")
            return
        if inp.left or inp.right:
            self.focus = (self.focus + (1 if inp.right else -1)) % len(BUTTONS)
            self.app.audio.play_sfx("navigate")
            return
        if inp.click:
            if EXPORT_BUTTON.collidepoint(inp.mouse):
                self.focus = 0
                self._export()
            elif RANKING_BUTTON.collidepoint(inp.mouse):
                self.focus = 1
                self._open_ranking()
            return
        if inp.confirm:
            if self.focus == 0:
                self._export()
            else:
                self._open_ranking()

    def draw(self, surface):
        self.backdrop.draw(surface)
        fonts = self.app.fonts
        profile = self.app.profile
        goal = self.app.save.star_goal(profile)
        theme.header(surface, fonts, "Progresso da aventura",
                     f"Dificuldade {DIFFICULTY_LABEL[self.app.difficulty]} · meta de {goal} estrelas por mundo")
        total = self.app.save.total_stars(profile)
        theme.badge(surface, fonts, f"{total} de {WORLD_COUNT * 30} estrelas", (CARD.right, 56), (*theme.GOLD, 255),
                    theme.INK, "topright", 18, "star")
        theme.card(surface, CARD)
        y = CARD.y + 16
        for world in range(1, WORLD_COUNT + 1):
            self._draw_world(surface, fonts, world, pygame.Rect(CARD.x + 16, y, CARD.w - 32, 68), goal)
            y += 76
        self._draw_skills(surface, fonts, profile)
        theme.button(surface, fonts, EXPORT_BUTTON, "Exportar resumo", self.focus == 0, "export", tick=self.app.tick)
        theme.button(surface, fonts, RANKING_BUTTON, "Ver ranking", self.focus == 1, "trophy", tick=self.app.tick)
        if self.notice:
            theme.label(surface, fonts, self.notice, 17, (64, EXPORT_BUTTON.centery), theme.GREEN, "midleft",
                        bold=False)
        theme.footer(surface, fonts, self.app.input.device, [("adjust", "Escolher"), ("confirm", "Confirmar"),
                                                              ("back", "Voltar")])

    def _draw_world(self, surface, fonts, world, row, goal):
        save = self.app.save
        profile = self.app.profile
        meta = WORLDS[world]
        stars = save.world_stars(profile, world)
        open_ = save.world_unlocked(profile, world)
        cleared = save.world_cleared(profile, world)
        surface.blit(theme.plate(row.size, (255, 255, 255, 14), 14), row.topleft)
        disc = (row.x + 38, row.centery)
        pygame.draw.circle(surface, meta["color"] if open_ else (71, 85, 105), disc, 22)
        theme.label(surface, fonts, str(world), 22, disc, theme.WHITE, "center")
        theme.label(surface, fonts, meta["name"], 24, (row.x + 76, row.centery - 1), theme.WHITE if open_ else theme.MUTED,
                    "bottomleft")
        theme.label(surface, fonts, meta["unit"].capitalize(), 16, (row.x + 76, row.centery + 3), theme.MUTED, "topleft",
                    bold=False)
        if cleared:
            status, fill, color, icon_name = "Salvo!", (22, 101, 52, 255), theme.WHITE, "check"
        elif open_:
            status, fill, color, icon_name = "Em andamento", (30, 64, 175, 255), theme.WHITE, "play"
        else:
            status, fill, color, icon_name = "Trancado", (51, 65, 85, 255), theme.SOFT, "lock"
        theme.badge(surface, fonts, status, (row.x + 430, row.centery), fill, color, "midleft", 15, icon_name)
        bar = pygame.Rect(row.x + 640, row.centery - 6, 340, 12)
        theme.progress_bar(surface, bar, stars / 30, theme.GOLD)
        mark = bar.x + int(bar.w * goal / 30)
        pygame.draw.line(surface, theme.WHITE, (mark, bar.y - 6), (mark, bar.bottom + 6), 2)
        theme.icon(surface, "star", (row.right - 112, row.centery), 20, theme.GOLD)
        theme.label(surface, fonts, f"{stars}/30", 20, (row.right - 96, row.centery), theme.TEXT, "midleft")

    def _draw_skills(self, surface, fonts, profile):
        skills = profile["skills"]
        width = (CARD.w - 4 * 12) // WORLD_COUNT
        for index, world in enumerate(range(1, WORLD_COUNT + 1)):
            item = skills.get(WORLDS[world]["skill"])
            correct = int(item["correct"]) if item else 0
            total = correct + (int(item["wrong"]) if item else 0)
            box = pygame.Rect(CARD.x + index * (width + 12), CARD.bottom + 14, width, 48)
            surface.blit(theme.plate(box.size, (11, 17, 33, 220), 12, (255, 255, 255, 30), 1), box.topleft)
            theme.label(surface, fonts, WORLDS[world]["unit"].capitalize(), 17, (box.x + 16, box.centery), theme.SOFT,
                        "midleft", bold=False)
            value = f"{int(100 * correct / total)}%" if total else "—"
            theme.label(surface, fonts, value, 20, (box.right - 16, box.centery), theme.WHITE, "midright")
