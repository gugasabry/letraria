"""Teclado na tela para digitar senhas com controle, mouse ou teclado físico."""

from __future__ import annotations

import pygame

from ui import theme

LAYOUTS = {
    "abc": ("1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm@._-"),
    "sym": ("1234567890", "!#$%&*()+=", "?/\\:;'\",<>", "~^[]{}|`"),
}
# (ação, rótulo, largura relativa a uma tecla comum)
SPECIAL = (
    ("shift", "Maiúsc", 1.6),
    ("mode", "?123", 1.4),
    ("space", "Espaço", 2.6),
    ("erase", "Apagar", 1.6),
    ("show", "Mostrar", 1.6),
    ("done", "Conectar", 2.2),
)
MAX_LEN = 63
KEY_H = 54
GAP = 8


class OnScreenKeyboard:
    def __init__(self, title: str = ""):
        self.title = title
        self.text = ""
        self.shift = False
        self.mode = "abc"
        self.show = False
        self.row = 1
        self.col = 0
        self.blink = 0.0
        self._rects: list[list[pygame.Rect]] = []

    # ------------------------------------------------------------ dados
    def rows(self) -> list[list[tuple[str, str, float]]]:
        grid = []
        for line in LAYOUTS[self.mode]:
            row = []
            for ch in line:
                shown = ch.upper() if self.shift and ch.isalpha() else ch
                row.append(("char", shown, 1.0))
            grid.append(row)
        special = []
        for action, text_, width in SPECIAL:
            if action == "mode":
                text_ = "abc" if self.mode == "sym" else "?123"
            elif action == "show":
                text_ = "Ocultar" if self.show else "Mostrar"
            special.append((action, text_, width))
        grid.append(special)
        return grid

    def layout(self, rect: pygame.Rect) -> list[list[pygame.Rect]]:
        unit = (rect.w - GAP * 10) / 11
        out = []
        y = rect.y
        for row in self.rows():
            widths = [unit * w + GAP * (w - 1) for _, _, w in row]
            total = sum(widths) + GAP * (len(row) - 1)
            x = rect.centerx - total / 2
            line = []
            for width in widths:
                line.append(pygame.Rect(int(x), y, int(width), KEY_H))
                x += width + GAP
            out.append(line)
            y += KEY_H + GAP
        self._rects = out
        return out

    @staticmethod
    def height() -> int:
        return 5 * KEY_H + 4 * GAP

    # ------------------------------------------------------------ edição
    def _press(self, action: str, value: str) -> str | None:
        if action == "char":
            if len(self.text) < MAX_LEN:
                self.text += value
            if self.shift and value.isalpha():
                self.shift = False
        elif action == "shift":
            self.shift = not self.shift
        elif action == "mode":
            self.mode = "sym" if self.mode == "abc" else "abc"
        elif action == "space":
            if len(self.text) < MAX_LEN:
                self.text += " "
        elif action == "erase":
            self.text = self.text[:-1]
        elif action == "show":
            self.show = not self.show
        elif action == "done":
            return "done"
        self.blink = 0.0
        return None

    def _move_row(self, delta: int) -> None:
        grid = self.rows()
        old = self._rects[self.row][self.col].centerx if self._rects else None
        self.row = (self.row + delta) % len(grid)
        if old is None or not self._rects:
            self.col = min(self.col, len(grid[self.row]) - 1)
            return
        line = self._rects[self.row]
        self.col = min(range(len(line)), key=lambda i: abs(line[i].centerx - old))

    def handle(self, inp, dt: float = 0.016) -> str | None:
        """Devolve 'done', 'cancel', 'key' (tecla digitada), 'nav' ou None."""
        self.blink += dt
        if inp.text:
            for ch in inp.text:
                if len(self.text) < MAX_LEN:
                    self.text += ch
            self.blink = 0.0
            return "key"
        if inp.erase:
            self.text = self.text[:-1]
            self.blink = 0.0
            return "key"
        if inp.back:
            return "cancel"
        if inp.confirm and inp.device == "teclado":
            return "done"
        if inp.hint:
            self.text = self.text[:-1]
            return "key"
        grid = self.rows()
        if inp.up:
            self._move_row(-1)
            return "nav"
        if inp.down:
            self._move_row(1)
            return "nav"
        if inp.left or inp.right:
            self.col = (self.col + (1 if inp.right else -1)) % len(grid[self.row])
            return "nav"
        if inp.click:
            for r, line in enumerate(self._rects):
                for c, box in enumerate(line):
                    if box.collidepoint(inp.mouse):
                        self.row, self.col = r, c
                        action, value, _ = grid[r][c]
                        return self._press(action, value) or "key"
            return None
        if inp.confirm:
            self.col = min(self.col, len(grid[self.row]) - 1)
            action, value, _ = grid[self.row][self.col]
            return self._press(action, value) or "key"
        return None

    # ------------------------------------------------------------ desenho
    def draw_field(self, surface, fonts, rect: pygame.Rect) -> None:
        surface.blit(theme.plate(rect.size, (2, 6, 23, 230), 14, (250, 204, 21, 200), 2), rect.topleft)
        shown = self.text if self.show else "•" * len(self.text)
        size = theme.fit(fonts, shown or " ", 28, rect.w - 40, bold=True)
        face = fonts.render(shown, size, theme.WHITE) if shown else None
        x = rect.x + 20
        if face:
            surface.blit(face, face.get_rect(midleft=(x, rect.centery)))
            x += face.get_width() + 3
        else:
            theme.label(surface, fonts, "Digite a senha", 22, (x, rect.centery), theme.MUTED, "midleft", bold=False)
        if int(self.blink * 2) % 2 == 0:
            pygame.draw.rect(surface, theme.GOLD, (x, rect.centery - 16, 3, 32))

    def draw(self, surface, fonts, rect: pygame.Rect, tick: float = 0.0) -> None:
        grid = self.rows()
        self.row = min(self.row, len(grid) - 1)
        self.col = min(self.col, len(grid[self.row]) - 1)
        for r, (line, boxes) in enumerate(zip(grid, self.layout(rect))):
            for c, ((action, value, _), box) in enumerate(zip(line, boxes)):
                focused = (r, c) == (self.row, self.col)
                lit = (action == "shift" and self.shift) or (action == "show" and self.show)
                if focused:
                    surface.blit(theme.plate(box.size, (*theme.GOLD, 255), 10), box.topleft)
                    color = theme.INK
                elif action == "done":
                    surface.blit(theme.plate(box.size, (22, 163, 74, 255), 10), box.topleft)
                    color = theme.WHITE
                else:
                    fill = (255, 255, 255, 46) if lit else (255, 255, 255, 20)
                    surface.blit(theme.plate(box.size, fill, 10, (255, 255, 255, 40), 1), box.topleft)
                    color = theme.TEXT
                size = 26 if action == "char" else 18
                theme.label(surface, fonts, value, size, box.center, color, "center")
