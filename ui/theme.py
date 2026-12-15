"""Visual das telas de menu: vidro escuro, itens com ícone, cabeçalho e rodapé de comandos.

Tudo que é caro (placas translúcidas, ícones supersampled) fica em cache: no
TV Box cada quadro só faz blits.
"""

from __future__ import annotations

import math

import pygame

from config import HEIGHT, WIDTH

INK = (15, 23, 42)
WHITE = (255, 255, 255)
GOLD = (250, 204, 21)
GOLD_SOFT = (254, 240, 138)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)
SOFT = (203, 213, 225)
TEAL = (45, 212, 191)
GREEN = (74, 222, 128)
RED = (248, 113, 113)
ORANGE = (251, 146, 60)
SKY = (56, 189, 248)
SURFACE = (11, 17, 33)

_PLATES: dict = {}
_ICONS: dict = {}
SS = 3  # supersampling dos ícones


# ------------------------------------------------------------------ placas
def plate(size, fill, radius=16, border=None, width=1) -> pygame.Surface:
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    key = (w, h, fill, radius, border, width)
    sheet = _PLATES.get(key)
    if sheet is None:
        sheet = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(sheet, fill, sheet.get_rect(), border_radius=radius)
        if border:
            pygame.draw.rect(sheet, border, sheet.get_rect(), width=width, border_radius=radius)
        if len(_PLATES) > 260:
            _PLATES.pop(next(iter(_PLATES)))
        _PLATES[key] = sheet
    return sheet


def shadow(surface, rect, radius=24, offset=8, alpha=110):
    surface.blit(plate(rect.inflate(8, 8).size, (0, 0, 0, alpha), radius + 4), rect.move(-4, offset - 4))


def card(surface, rect, radius=24, alpha=232, accent=None):
    """Painel de vidro escuro com borda fina e brilho no topo."""
    rect = pygame.Rect(rect)
    shadow(surface, rect, radius)
    surface.blit(plate(rect.size, (*SURFACE, alpha), radius, (255, 255, 255, 34), 1), rect.topleft)
    surface.blit(plate((rect.w - radius * 2, 1), (255, 255, 255, 46), 0), (rect.x + radius, rect.y + 1))
    if accent:
        surface.blit(plate((rect.w - radius * 2, 3), (*accent, 255), 2), (rect.x + radius, rect.y))


def dim(surface, alpha=175):
    surface.blit(plate((WIDTH, HEIGHT), (6, 10, 22, alpha), 0), (0, 0))


def modal(surface, fonts, rect, title, icon_name=None, subtitle=None, dim_alpha=175):
    """Escurece a tela e abre um cartão com título centralizado."""
    rect = pygame.Rect(rect)
    dim(surface, dim_alpha)
    card(surface, rect, 26, 240, GOLD)
    y = rect.y + 30
    face = fonts.render(title, 34, WHITE)
    width = face.get_width() + (46 if icon_name else 0)
    x = rect.centerx - width // 2
    if icon_name:
        icon(surface, icon_name, (x + 17, y + face.get_height() // 2), 32, GOLD)
        x += 46
    surface.blit(face, (x, y))
    if subtitle:
        label(surface, fonts, subtitle, 19, (rect.centerx, y + 50), MUTED, "midtop", bold=False)
    return rect


def side_fade(surface, width=760, strength=225):
    key = ("fade", width, strength)
    sheet = _PLATES.get(key)
    if sheet is None:
        sheet = pygame.Surface((width, HEIGHT), pygame.SRCALPHA)
        for x in range(width):
            a = int(strength * (1 - x / (width - 1)) ** 1.35)
            pygame.draw.line(sheet, (6, 10, 24, a), (x, 0), (x, HEIGHT))
        _PLATES[key] = sheet
    surface.blit(sheet, (0, 0))


def bottom_fade(surface, height=120, strength=200):
    key = ("bfade", height, strength)
    sheet = _PLATES.get(key)
    if sheet is None:
        sheet = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        for y in range(height):
            a = int(strength * (y / (height - 1)) ** 1.6)
            pygame.draw.line(sheet, (6, 10, 24, a), (0, y), (WIDTH, y))
        _PLATES[key] = sheet
    surface.blit(sheet, (0, HEIGHT - height))


# ------------------------------------------------------------------ texto
def label(surface, fonts, content, size, pos, color=TEXT, align="topleft", bold=True):
    face = fonts.render(content, size, color, None, bold)
    rect = face.get_rect()
    setattr(rect, align, (int(pos[0]), int(pos[1])))
    surface.blit(face, rect)
    return rect


def fit(fonts, content, size, width, bold=True) -> int:
    """Maior tamanho (até `size`) em que o texto cabe na largura."""
    while size > 12 and fonts.get(size, bold).size(content)[0] > width:
        size -= 1
    return size


def paragraph(surface, fonts, content, size, rect, color=SOFT, bold=False, gap=6, max_lines=None):
    y = rect.y
    lines = fonts.wrap(content, size, rect.w, bold)
    if max_lines:
        lines = lines[:max_lines]
    for line in lines:
        label(surface, fonts, line, size, (rect.x, y), color, "topleft", bold)
        y += fonts.get(size, bold).get_linesize() + gap - 4
    return y


def top_fade(surface, height=150, strength=190):
    key = ("tfade", height, strength)
    sheet = _PLATES.get(key)
    if sheet is None:
        sheet = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        for y in range(height):
            a = int(strength * (1 - y / (height - 1)) ** 1.4)
            pygame.draw.line(sheet, (6, 10, 24, a), (0, y), (WIDTH, y))
        _PLATES[key] = sheet
    surface.blit(sheet, (0, 0))


def header(surface, fonts, title, subtitle=None, pos=(64, 40), icon_name=None):
    top_fade(surface)
    bottom_fade(surface, 90, 170)
    x, y = pos
    pygame.draw.rect(surface, GOLD, (x, y + 6, 6, 36), border_radius=3)
    tx = x + 22
    if icon_name:
        icon(surface, icon_name, (tx + 18, y + 24), 34, GOLD_SOFT)
        tx += 50
    label(surface, fonts, title, 38, (tx, y), WHITE)
    if subtitle:
        label(surface, fonts, subtitle, 20, (x + 22, y + 52), MUTED, bold=False)


def badge(surface, fonts, content, pos, fill=(255, 255, 255, 30), color=TEXT, align="topleft",
          size=16, icon_name=None):
    face = fonts.render(content, size, color)
    pad = 12
    extra = size + 6 if icon_name else 0
    rect = pygame.Rect(0, 0, face.get_width() + pad * 2 + extra, face.get_height() + 10)
    setattr(rect, align, (int(pos[0]), int(pos[1])))
    surface.blit(plate(rect.size, fill if len(fill) == 4 else (*fill, 255), rect.h // 2), rect.topleft)
    if icon_name:
        icon(surface, icon_name, (rect.x + pad + size // 2, rect.centery), size, color)
    surface.blit(face, (rect.x + pad + extra, rect.y + 5))
    return rect


# ------------------------------------------------------------------ rodapé
KEYCAPS = {
    "teclado": {"confirm": "Enter", "back": "Esc", "nav": "↑ ↓", "adjust": "← →", "type": "Teclado"},
    "controle": {"confirm": "A", "back": "B", "nav": "↑ ↓", "adjust": "← →", "type": "A"},
    "mouse": {"confirm": "Clique", "back": "Esc", "nav": "Mouse", "adjust": "Clique", "type": "Clique"},
}


def footer(surface, fonts, device, items, align="center", y=None):
    """Dicas de comando com 'teclas' desenhadas; muda conforme o dispositivo ativo."""
    caps = KEYCAPS.get(device, KEYCAPS["teclado"])
    pieces = []
    for action, text_ in items:
        cap = fonts.render(caps.get(action, action), 16, WHITE)
        words = fonts.render(text_, 17, SOFT, None, False)
        pieces.append((cap, words))
    widths = [cap.get_width() + 20 + 8 + words.get_width() for cap, words in pieces]
    total = sum(widths) + 26 * (len(pieces) - 1)
    y = HEIGHT - 44 if y is None else y
    if align == "center":
        x = (WIDTH - total) // 2
    elif align == "right":
        x = WIDTH - 40 - total
    else:
        x = 64
    for (cap, words), width in zip(pieces, widths):
        box = pygame.Rect(x, y, cap.get_width() + 20, 28)
        surface.blit(plate(box.size, (255, 255, 255, 30), 8, (255, 255, 255, 70), 1), box.topleft)
        surface.blit(cap, cap.get_rect(center=box.center))
        surface.blit(words, words.get_rect(midleft=(box.right + 8, box.centery)))
        x += width + 26


# ------------------------------------------------------------------ itens
def menu_row(surface, fonts, rect, text_, focused, icon_name=None, value=None, ratio=None,
             danger=False, arrows=False, note=None, tick=0.0, size=24):
    """Linha de menu: neutra em repouso, dourada quando focada."""
    rect = pygame.Rect(rect)
    radius = min(16, rect.h // 2)
    if focused:
        glow = 3 + int(2 * (1 + math.sin(tick * 4)))
        surface.blit(plate(rect.inflate(glow * 2, glow * 2).size, (250, 204, 21, 46), radius + glow),
                     (rect.x - glow, rect.y - glow))
        surface.blit(plate(rect.size, (*GOLD, 255), radius), rect.topleft)
        surface.blit(plate((rect.w - 2 * radius, rect.h // 2), (255, 255, 255, 40), radius // 2),
                     (rect.x + radius, rect.y + 2))
        fg, sub = INK, (68, 64, 60)
    else:
        surface.blit(plate(rect.size, (255, 255, 255, 18), radius, (255, 255, 255, 26), 1), rect.topleft)
        fg = (254, 202, 202) if danger else TEXT
        sub = MUTED
    x = rect.x + 20
    if icon_name:
        icon(surface, icon_name, (x + 14, rect.centery), 26, fg if focused else (RED if danger else GOLD_SOFT))
        x += 44
    if note:
        label(surface, fonts, text_, size, (x, rect.centery - 2), fg, "bottomleft")
        label(surface, fonts, note, 16, (x, rect.centery + 2), sub, "topleft", bold=False)
    else:
        label(surface, fonts, text_, size, (x, rect.centery), fg, "midleft")
    right = rect.right - 20
    if ratio is not None:
        track = pygame.Rect(right - 200, rect.centery - 4, 200, 8)
        pygame.draw.rect(surface, (0, 0, 0) if focused else (51, 65, 85), track, border_radius=4)
        fill = pygame.Rect(track.x, track.y, max(8, int(track.w * ratio)), track.h)
        pygame.draw.rect(surface, INK if focused else TEAL, fill, border_radius=4)
        knob = (fill.right, track.centery)
        pygame.draw.circle(surface, INK if focused else WHITE, knob, 10)
        pygame.draw.circle(surface, GOLD if focused else TEAL, knob, 6)
        label(surface, fonts, value or f"{int(round(ratio * 100))}%", 20, (track.x - 16, rect.centery), fg, "midright")
    elif value is not None:
        if arrows and focused:
            icon(surface, "chevron_right", (right - 8, rect.centery), 18, fg)
            face = label(surface, fonts, value, 22, (right - 26, rect.centery), fg, "midright")
            icon(surface, "chevron_left", (face.left - 16, rect.centery), 18, fg)
        else:
            label(surface, fonts, value, 22, (right, rect.centery), fg if focused else SOFT, "midright")
    elif focused:
        icon(surface, "chevron_right", (right - 6, rect.centery), 20, fg)
    return rect


def option_card(surface, fonts, rect, title, note, focused, icon_name=None, accent=GOLD, tag=None, tick=0.0):
    """Cartão grande de escolha (jogar, dificuldade)."""
    rect = pygame.Rect(rect)
    if focused:
        glow = 4 + int(2 * (1 + math.sin(tick * 4)))
        surface.blit(plate(rect.inflate(glow * 2, glow * 2).size, (*accent, 60), 22 + glow),
                     (rect.x - glow, rect.y - glow))
        surface.blit(plate(rect.size, (30, 41, 59, 255), 20, (*accent, 255), 3), rect.topleft)
    else:
        surface.blit(plate(rect.size, (255, 255, 255, 16), 20, (255, 255, 255, 30), 1), rect.topleft)
    disc = (rect.x + 52, rect.centery)
    pygame.draw.circle(surface, accent if focused else (51, 65, 85), disc, 30)
    if icon_name:
        icon(surface, icon_name, disc, 30, INK if focused else TEXT)
    x = rect.x + 100
    title_rect = label(surface, fonts, title, 28, (x, rect.centery - 4), WHITE, "bottomleft")
    if tag:
        badge(surface, fonts, tag, (title_rect.right + 12, title_rect.centery), (*accent, 255), INK, "midleft", 15)
    label(surface, fonts, note, 18, (x, rect.centery + 4), SOFT if focused else MUTED, "topleft", bold=False)
    if focused:
        icon(surface, "chevron_right", (rect.right - 30, rect.centery), 22, accent)


def button(surface, fonts, rect, text_, focused, icon_name=None, primary=True, tick=0.0, size=22):
    rect = pygame.Rect(rect)
    radius = rect.h // 2
    if focused:
        glow = 3 + int(2 * (1 + math.sin(tick * 4)))
        surface.blit(plate(rect.inflate(glow * 2, glow * 2).size, (250, 204, 21, 50), radius + glow),
                     (rect.x - glow, rect.y - glow))
        surface.blit(plate(rect.size, (*GOLD, 255), radius), rect.topleft)
        fg = INK
    elif primary:
        surface.blit(plate(rect.size, (255, 255, 255, 34), radius, (255, 255, 255, 70), 1), rect.topleft)
        fg = WHITE
    else:
        surface.blit(plate(rect.size, (255, 255, 255, 12), radius, (255, 255, 255, 40), 1), rect.topleft)
        fg = SOFT
    face = fonts.render(text_, size, fg)
    width = face.get_width() + (34 if icon_name else 0)
    x = rect.centerx - width // 2
    if icon_name:
        icon(surface, icon_name, (x + 11, rect.centery), 22, fg)
        x += 34
    surface.blit(face, face.get_rect(midleft=(x, rect.centery)))
    return rect


def progress_bar(surface, rect, ratio, color=TEAL):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surface, (30, 41, 59), rect, border_radius=rect.h // 2)
    if ratio > 0:
        pygame.draw.rect(surface, color, (rect.x, rect.y, max(rect.h, int(rect.w * min(1.0, ratio))), rect.h),
                         border_radius=rect.h // 2)


def spinner(surface, center, radius, tick, color=GOLD):
    for i in range(10):
        angle = tick * 5 + i * math.tau / 10
        a = 40 + int(215 * i / 9)
        dot = (int(center[0] + math.cos(angle) * radius), int(center[1] + math.sin(angle) * radius))
        surface.blit(plate((10, 10), (*color, a), 5), (dot[0] - 5, dot[1] - 5))


# ------------------------------------------------------------------ ícones
def icon(surface, name, center, size, color):
    key = (name, int(size), tuple(color[:3]))
    sheet = _ICONS.get(key)
    if sheet is None:
        big = pygame.Surface((size * SS, size * SS), pygame.SRCALPHA)
        painter = _PAINTERS.get(name)
        if painter:
            painter(big, size * SS, (*color[:3], 255))
        sheet = pygame.transform.smoothscale(big, (int(size), int(size)))
        if len(_ICONS) > 300:
            _ICONS.pop(next(iter(_ICONS)))
        _ICONS[key] = sheet
    surface.blit(sheet, (int(center[0] - size / 2), int(center[1] - size / 2)))


def _arc(sheet, color, center, radius, width, start, end, steps=36):
    """Arco grosso como polígono (pygame.draw.arc deixa furos)."""
    outer, inner = [], []
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        outer.append((center[0] + math.cos(a) * radius, center[1] - math.sin(a) * radius))
        inner.append((center[0] + math.cos(a) * (radius - width), center[1] - math.sin(a) * (radius - width)))
    pygame.draw.polygon(sheet, color, outer + inner[::-1])


def _line(sheet, color, a, b, width):
    pygame.draw.line(sheet, color, a, b, int(width))
    pygame.draw.circle(sheet, color, (int(a[0]), int(a[1])), int(width // 2))
    pygame.draw.circle(sheet, color, (int(b[0]), int(b[1])), int(width // 2))


CLEAR = (0, 0, 0, 0)


def _play(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.28, n * 0.16), (n * 0.86, n * 0.5), (n * 0.28, n * 0.84)])


def _chart(s, n, c):
    w = n * 0.18
    for i, h in enumerate((0.38, 0.62, 0.86)):
        x = n * 0.12 + i * n * 0.28
        pygame.draw.rect(s, c, (x, n * (0.92 - h), w, n * h), border_radius=int(w * 0.3))


def _gear(s, n, c):
    cx = cy = n / 2
    for i in range(8):
        a = i * math.tau / 8
        pts = []
        for da, r in ((-0.2, 0.3), (-0.13, 0.47), (0.13, 0.47), (0.2, 0.3)):
            pts.append((cx + math.cos(a + da) * n * r, cy + math.sin(a + da) * n * r))
        pygame.draw.polygon(s, c, pts)
    pygame.draw.circle(s, c, (cx, cy), n * 0.34)
    pygame.draw.circle(s, CLEAR, (cx, cy), n * 0.14)


def _info(s, n, c):
    pygame.draw.circle(s, c, (n / 2, n / 2), n * 0.46)
    pygame.draw.circle(s, CLEAR, (n / 2, n / 2), n * 0.36)
    pygame.draw.circle(s, c, (n / 2, n * 0.3), n * 0.06)
    pygame.draw.rect(s, c, (n * 0.45, n * 0.42, n * 0.1, n * 0.32), border_radius=int(n * 0.04))


def _power(s, n, c):
    _arc(s, c, (n / 2, n * 0.54), n * 0.38, n * 0.11, math.radians(-235) + math.tau, math.radians(55) + math.tau)
    _line(s, c, (n / 2, n * 0.1), (n / 2, n * 0.48), n * 0.11)


def _wifi_level(level):
    def paint(s, n, c):
        faint = (*c[:3], 70)
        cx, cy = n / 2, n * 0.84
        pygame.draw.circle(s, c if level >= 1 else faint, (cx, cy), n * 0.08)
        for i, r in enumerate((0.3, 0.52, 0.74)):
            _arc(s, c if level >= i + 2 else faint, (cx, cy), n * r, n * 0.1, math.radians(45), math.radians(135))
    return paint


def _wifi_off(s, n, c):
    _wifi_level(0)(s, n, c)
    _line(s, c, (n * 0.15, n * 0.12), (n * 0.85, n * 0.88), n * 0.09)


def _lock(s, n, c):
    pygame.draw.rect(s, c, (n * 0.18, n * 0.44, n * 0.64, n * 0.48), border_radius=int(n * 0.08))
    _arc(s, c, (n / 2, n * 0.46), n * 0.24, n * 0.09, 0, math.pi)
    pygame.draw.rect(s, c, (n * 0.26, n * 0.3, n * 0.09, n * 0.16))
    pygame.draw.rect(s, c, (n * 0.65, n * 0.3, n * 0.09, n * 0.16))
    pygame.draw.circle(s, CLEAR, (n / 2, n * 0.64), n * 0.06)


def _refresh(s, n, c):
    _arc(s, c, (n / 2, n / 2), n * 0.38, n * 0.1, math.radians(30), math.radians(300))
    tip = (n / 2 + math.cos(math.radians(30)) * n * 0.33, n / 2 - math.sin(math.radians(30)) * n * 0.33)
    pygame.draw.polygon(s, c, [(tip[0] - n * 0.2, tip[1] - n * 0.04), (tip[0] + n * 0.12, tip[1] - n * 0.12),
                              (tip[0] + n * 0.04, tip[1] + n * 0.2)])


def _chevron(direction):
    def paint(s, n, c):
        w = n * 0.14
        if direction > 0:
            _line(s, c, (n * 0.36, n * 0.18), (n * 0.68, n * 0.5), w)
            _line(s, c, (n * 0.68, n * 0.5), (n * 0.36, n * 0.82), w)
        else:
            _line(s, c, (n * 0.64, n * 0.18), (n * 0.32, n * 0.5), w)
            _line(s, c, (n * 0.32, n * 0.5), (n * 0.64, n * 0.82), w)
    return paint


def _back(s, n, c):
    w = n * 0.11
    _line(s, c, (n * 0.16, n * 0.5), (n * 0.84, n * 0.5), w)
    _line(s, c, (n * 0.16, n * 0.5), (n * 0.42, n * 0.24), w)
    _line(s, c, (n * 0.16, n * 0.5), (n * 0.42, n * 0.76), w)


def _book(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.08, n * 0.22), (n * 0.46, n * 0.3), (n * 0.46, n * 0.86), (n * 0.08, n * 0.78)])
    pygame.draw.polygon(s, c, [(n * 0.92, n * 0.22), (n * 0.54, n * 0.3), (n * 0.54, n * 0.86), (n * 0.92, n * 0.78)])


def _trash(s, n, c):
    pygame.draw.rect(s, c, (n * 0.12, n * 0.2, n * 0.76, n * 0.1), border_radius=int(n * 0.04))
    pygame.draw.rect(s, c, (n * 0.38, n * 0.1, n * 0.24, n * 0.12), border_radius=int(n * 0.04))
    pygame.draw.polygon(s, c, [(n * 0.2, n * 0.34), (n * 0.8, n * 0.34), (n * 0.72, n * 0.92), (n * 0.28, n * 0.92)])
    for x in (0.39, 0.5, 0.61):
        pygame.draw.rect(s, CLEAR, (n * x - n * 0.025, n * 0.44, n * 0.05, n * 0.36))


def _trophy(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.24, n * 0.1), (n * 0.76, n * 0.1), (n * 0.7, n * 0.46), (n * 0.5, n * 0.58),
                              (n * 0.3, n * 0.46)])
    _arc(s, c, (n * 0.26, n * 0.28), n * 0.17, n * 0.07, math.radians(90), math.radians(270))
    _arc(s, c, (n * 0.74, n * 0.28), n * 0.17, n * 0.07, math.radians(-90), math.radians(90))
    pygame.draw.rect(s, c, (n * 0.45, n * 0.56, n * 0.1, n * 0.2))
    pygame.draw.rect(s, c, (n * 0.28, n * 0.76, n * 0.44, n * 0.12), border_radius=int(n * 0.04))


def _music(s, n, c):
    pygame.draw.circle(s, c, (n * 0.3, n * 0.76), n * 0.15)
    pygame.draw.circle(s, c, (n * 0.74, n * 0.66), n * 0.15)
    pygame.draw.rect(s, c, (n * 0.37, n * 0.14, n * 0.08, n * 0.62))
    pygame.draw.rect(s, c, (n * 0.81, n * 0.06, n * 0.08, n * 0.6))
    pygame.draw.polygon(s, c, [(n * 0.37, n * 0.14), (n * 0.89, n * 0.06), (n * 0.89, n * 0.22), (n * 0.37, n * 0.3)])


def _voice(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.08, n * 0.36), (n * 0.26, n * 0.36), (n * 0.5, n * 0.14), (n * 0.5, n * 0.86),
                              (n * 0.26, n * 0.64), (n * 0.08, n * 0.64)])
    _arc(s, c, (n * 0.52, n * 0.5), n * 0.2, n * 0.08, math.radians(-50), math.radians(50))
    _arc(s, c, (n * 0.52, n * 0.5), n * 0.38, n * 0.08, math.radians(-50), math.radians(50))


def _download(s, n, c):
    w = n * 0.11
    _line(s, c, (n / 2, n * 0.1), (n / 2, n * 0.62), w)
    _line(s, c, (n / 2, n * 0.64), (n * 0.28, n * 0.42), w)
    _line(s, c, (n / 2, n * 0.64), (n * 0.72, n * 0.42), w)
    _line(s, c, (n * 0.12, n * 0.7), (n * 0.12, n * 0.88), w)
    _line(s, c, (n * 0.12, n * 0.88), (n * 0.88, n * 0.88), w)
    _line(s, c, (n * 0.88, n * 0.88), (n * 0.88, n * 0.7), w)


def _check(s, n, c):
    w = n * 0.14
    _line(s, c, (n * 0.14, n * 0.52), (n * 0.4, n * 0.78), w)
    _line(s, c, (n * 0.4, n * 0.78), (n * 0.88, n * 0.24), w)


def _close(s, n, c):
    w = n * 0.13
    _line(s, c, (n * 0.2, n * 0.2), (n * 0.8, n * 0.8), w)
    _line(s, c, (n * 0.8, n * 0.2), (n * 0.2, n * 0.8), w)


def _star(s, n, c):
    pts = []
    for i in range(10):
        r = n * (0.48 if i % 2 == 0 else 0.2)
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((n / 2 + math.cos(a) * r, n * 0.53 + math.sin(a) * r))
    pygame.draw.polygon(s, c, pts)


def _level(s, n, c):
    for i, h in enumerate((0.3, 0.55, 0.8)):
        x = n * 0.14 + i * n * 0.26
        pygame.draw.rect(s, c, (x, n * (0.9 - h), n * 0.2, n * h), border_radius=int(n * 0.05))


def _export(s, n, c):
    w = n * 0.11
    _line(s, c, (n / 2, n * 0.62), (n / 2, n * 0.1), w)
    _line(s, c, (n / 2, n * 0.1), (n * 0.28, n * 0.32), w)
    _line(s, c, (n / 2, n * 0.1), (n * 0.72, n * 0.32), w)
    _line(s, c, (n * 0.12, n * 0.5), (n * 0.12, n * 0.88), w)
    _line(s, c, (n * 0.12, n * 0.88), (n * 0.88, n * 0.88), w)
    _line(s, c, (n * 0.88, n * 0.88), (n * 0.88, n * 0.5), w)


def _map(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.06, n * 0.2), (n * 0.34, n * 0.1), (n * 0.66, n * 0.2), (n * 0.94, n * 0.1),
                              (n * 0.94, n * 0.8), (n * 0.66, n * 0.9), (n * 0.34, n * 0.8), (n * 0.06, n * 0.9)])
    pygame.draw.line(s, CLEAR, (n * 0.34, n * 0.12), (n * 0.34, n * 0.8), max(1, int(n * 0.05)))
    pygame.draw.line(s, CLEAR, (n * 0.66, n * 0.2), (n * 0.66, n * 0.88), max(1, int(n * 0.05)))


def _home(s, n, c):
    pygame.draw.polygon(s, c, [(n * 0.5, n * 0.08), (n * 0.94, n * 0.48), (n * 0.06, n * 0.48)])
    pygame.draw.rect(s, c, (n * 0.18, n * 0.46, n * 0.64, n * 0.46))
    pygame.draw.rect(s, CLEAR, (n * 0.42, n * 0.64, n * 0.16, n * 0.28))


def _globe(s, n, c):
    pygame.draw.circle(s, c, (n / 2, n / 2), n * 0.44)
    pygame.draw.circle(s, CLEAR, (n / 2, n / 2), n * 0.35)
    pygame.draw.ellipse(s, c, (n * 0.32, n * 0.06, n * 0.36, n * 0.88), max(1, int(n * 0.08)))
    pygame.draw.rect(s, c, (n * 0.08, n * 0.46, n * 0.84, n * 0.08))


_PAINTERS = {
    "play": _play, "chart": _chart, "gear": _gear, "info": _info, "power": _power,
    "wifi": _wifi_level(4), "wifi1": _wifi_level(1), "wifi2": _wifi_level(2), "wifi3": _wifi_level(3),
    "wifi4": _wifi_level(4), "wifi_off": _wifi_off, "lock": _lock, "refresh": _refresh,
    "chevron_right": _chevron(1), "chevron_left": _chevron(-1), "back": _back, "book": _book,
    "trash": _trash, "trophy": _trophy, "music": _music, "voice": _voice, "download": _download,
    "check": _check, "close": _close, "star": _star, "level": _level, "export": _export,
    "map": _map, "home": _home, "globe": _globe,
}


def wifi_icon_for(signal: int) -> str:
    if signal >= 75:
        return "wifi4"
    if signal >= 50:
        return "wifi3"
    if signal >= 25:
        return "wifi2"
    return "wifi1"
