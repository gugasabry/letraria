"""Figuras de cada palavra. A pintura com fundo transparente vale; o desenho em código fica de reserva."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pygame

from graphics.kit import Pen

_ART = Path(__file__).resolve().parent.parent / "assets" / "icons"

INK = (42, 36, 34)
WHITE = (255, 252, 246)
CREAM = (255, 236, 204)
RED = (214, 64, 58)
GOLD = (240, 186, 48)
ORANGE = (232, 122, 42)
YELLOW = (246, 206, 64)
GREEN = (58, 150, 78)
LEAF = (86, 170, 72)
TEAL = (36, 140, 150)
BLUE = (58, 126, 196)
NAVY = (36, 58, 102)
BROWN = (150, 96, 52)
DARK = (92, 64, 40)
PINK = (236, 128, 156)
PURPLE = (138, 96, 186)
SKIN = (244, 196, 150)
GRAY = (148, 156, 164)

_CACHE: dict[tuple, pygame.Surface] = {}


def icon_keys() -> set[str]:
    return set(DRAW)


def _slug(key: str) -> str:
    text = unicodedata.normalize("NFD", str(key).casefold())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def icon_file(key: str) -> Path:
    return _ART / f"{_slug(key)}.png"


def blit_icon(surface: pygame.Surface, key: str, rect) -> None:
    rect = pygame.Rect(rect)
    bucket = 140 if rect.w >= 120 else 96 if rect.w >= 72 else 64
    cache_key = (key, bucket)
    tile = _CACHE.get(cache_key)
    if tile is None:
        path = icon_file(key)
        if path.exists():
            photo = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                photo = photo.convert_alpha()
            tile = pygame.transform.smoothscale(photo, (bucket, bucket))
        else:
            tile = pygame.Surface((bucket, bucket), pygame.SRCALPHA)
            margin = max(2, bucket // 12)
            pygame.draw.circle(tile, (255, 248, 236), (bucket // 2, bucket // 2), bucket // 2 - 1)
            DRAW[key](Pen(tile, pygame.Rect(margin, margin, bucket - 2 * margin, bucket - 2 * margin)))
        if len(_CACHE) > 240:
            _CACHE.clear()
        _CACHE[cache_key] = tile
    if tile.get_width() != rect.w or tile.get_height() != rect.h:
        tile = pygame.transform.smoothscale(tile, (max(1, rect.w), max(1, rect.h)))
    surface.blit(tile, rect.topleft)


def clear_icon_cache() -> None:
    _CACHE.clear()


def _eyes(pen: Pen, y=48, gap=12, r=3.2):
    pen.circle(50 - gap, y, r + 1.4, WHITE)
    pen.circle(50 + gap, y, r + 1.4, WHITE)
    pen.circle(50 - gap, y, r * 0.55, INK)
    pen.circle(50 + gap, y, r * 0.55, INK)


def bola(p):
    p.circle(50, 54, 30, RED)
    p.circle(50, 54, 30, WHITE, 3)
    p.polygon([(30, 42), (50, 24), (70, 42), (60, 52), (50, 38), (40, 52)], WHITE)
    p.polygon([(22, 62), (36, 52), (48, 70), (32, 84), (18, 74)], WHITE)
    p.polygon([(78, 62), (64, 52), (52, 70), (68, 84), (82, 74)], WHITE)


def casa(p):
    p.polygon([(8, 78), (8, 46), (50, 16), (92, 46), (92, 78)], CREAM)
    p.polygon([(4, 48), (50, 10), (96, 48), (82, 48), (50, 26), (18, 48)], RED)
    p.rect(40, 52, 20, 26, BROWN, 4)
    p.rect(16, 52, 16, 14, (186, 220, 236), 3)
    p.rect(68, 52, 16, 14, (186, 220, 236), 3)


def pato(p):
    p.ellipse(18, 40, 58, 36, YELLOW)
    p.circle(68, 38, 16, YELLOW)
    p.polygon([(78, 36), (96, 42), (78, 48)], ORANGE)
    p.ellipse(24, 70, 16, 8, ORANGE)
    p.ellipse(48, 72, 16, 8, ORANGE)
    _eyes(p, 36, 0, 2.4)
    p.circle(74, 36, 2.2, INK)


def gato(p):
    p.polygon([(18, 78), (16, 48), (28, 28), (40, 46), (50, 24), (62, 46), (74, 26), (82, 50), (84, 78)], ORANGE)
    p.polygon([(78, 58), (98, 40), (90, 70)], ORANGE)
    p.polygon([(30, 34), (34, 46), (40, 36)], PINK)
    p.polygon([(62, 34), (70, 30), (66, 46)], PINK)
    _eyes(p, 52, 12, 3)
    p.polygon([(46, 60), (50, 64), (54, 60)], PINK)


def mala(p):
    p.rect(16, 36, 68, 46, (64, 108, 168), 10)
    p.rect(34, 22, 32, 18, (64, 108, 168), 8)
    p.rect(46, 28, 8, 16, GOLD, 2)
    p.line((16, 58), (84, 58), GOLD, 3)
    p.rect(44, 52, 12, 10, GOLD, 3)


def faca(p):
    p.polygon([(18, 58), (62, 18), (70, 26), (28, 66)], (214, 224, 230))
    p.line((22, 62), (66, 22), (120, 136, 146), 2)
    p.rect(24, 60, 16, 22, BROWN, 4)
    p.rect(38, 66, 8, 12, GOLD, 2)


def dado(p):
    p.polygon([(22, 30), (58, 18), (86, 34), (50, 48)], WHITE)
    p.polygon([(22, 30), (50, 48), (50, 86), (22, 66)], (220, 226, 232))
    p.polygon([(50, 48), (86, 34), (86, 72), (50, 86)], (186, 196, 206))
    for point in ((36, 40), (44, 36), (58, 58), (68, 52), (36, 62)):
        p.circle(*point, 2.2, INK)


def sapo(p):
    p.ellipse(14, 40, 72, 42, (72, 168, 78))
    p.circle(34, 34, 14, (72, 168, 78))
    p.circle(66, 34, 14, (72, 168, 78))
    p.circle(34, 34, 6, WHITE)
    p.circle(66, 34, 6, WHITE)
    p.circle(34, 35, 3, INK)
    p.circle(66, 35, 3, INK)
    p.ellipse(40, 58, 20, 8, (214, 92, 112))


def vaca(p):
    p.ellipse(16, 40, 62, 36, WHITE)
    p.circle(74, 42, 16, WHITE)
    p.polygon([(64, 28), (70, 12), (76, 30)], CREAM)
    p.polygon([(80, 26), (90, 12), (88, 32)], CREAM)
    p.ellipse(22, 48, 12, 10, (70, 70, 78))
    p.ellipse(40, 56, 14, 12, (70, 70, 78))
    p.rect(28, 72, 6, 14, INK, 2)
    p.rect(58, 72, 6, 14, INK, 2)
    p.circle(80, 44, 2, INK)


def bolo(p):
    p.polygon([(18, 78), (18, 48), (82, 48), (82, 78)], (244, 164, 188))
    p.polygon([(14, 52), (50, 34), (86, 52), (82, 48), (18, 48)], CREAM)
    p.circle(50, 30, 6, RED)
    p.rect(24, 60, 52, 6, WHITE, 2)
    p.circle(34, 66, 3, GOLD)
    p.circle(50, 66, 3, GOLD)
    p.circle(66, 66, 3, GOLD)


def lata(p):
    p.ellipse(28, 18, 44, 16, (180, 188, 196))
    p.rect(28, 26, 44, 52, (214, 220, 226), 2)
    p.ellipse(28, 70, 44, 16, (160, 168, 176))
    p.rect(36, 40, 28, 16, RED, 3)
    p.circle(50, 48, 4, GOLD)


def mapa(p):
    p.polygon([(16, 18), (40, 18), (48, 28), (78, 22), (86, 78), (52, 84), (40, 70), (18, 76)], CREAM)
    p.line((40, 18), (40, 74), (186, 92, 64), 2)
    p.polygon([(48, 40), (62, 36), (66, 50), (52, 54)], GREEN)
    p.circle(58, 44, 2, RED)
    p.line((24, 36), (34, 40), BLUE, 2)


def pipa(p):
    p.polygon([(50, 12), (82, 46), (50, 86), (18, 46)], (236, 92, 86))
    p.polygon([(50, 12), (50, 86), (18, 46)], (196, 64, 70))
    p.line((50, 12), (50, 86), GOLD, 2)
    p.line((18, 46), (82, 46), GOLD, 2)
    p.line((50, 86), (62, 96), INK, 2)
    p.line((62, 92), (74, 98), INK, 2)


def dedo(p):
    p.ellipse(18, 48, 64, 36, SKIN)
    p.rect(46, 16, 22, 48, SKIN, 10)
    p.ellipse(46, 8, 22, 18, (255, 232, 220))
    p.ellipse(50, 10, 14, 8, (255, 214, 210))
    p.line((46, 18), (68, 18), (214, 150, 140), 2)


def foca(p):
    p.ellipse(14, 36, 72, 40, (92, 108, 124))
    p.circle(72, 40, 16, (92, 108, 124))
    p.circle(78, 38, 2.4, INK)
    p.ellipse(18, 62, 18, 10, (72, 86, 102))
    p.ellipse(48, 66, 22, 12, (72, 86, 102))
    p.circle(84, 48, 5, PINK)


def lupa(p):
    p.circle(42, 42, 24, (186, 224, 236))
    p.circle(42, 42, 24, NAVY, 4)
    p.line((60, 60), (86, 86), BROWN, 8)
    p.circle(34, 34, 6, WHITE)


def mesa(p):
    p.polygon([(8, 40), (92, 40), (84, 52), (16, 52)], (186, 122, 64))
    p.rect(18, 52, 8, 30, BROWN, 2)
    p.rect(74, 52, 8, 30, BROWN, 2)
    p.rect(46, 52, 8, 22, BROWN, 2)


def vela(p):
    p.rect(40, 42, 20, 40, CREAM, 4)
    p.polygon([(44, 42), (50, 18), (56, 42)], ORANGE)
    p.circle(50, 24, 4, YELLOW)
    p.ellipse(30, 78, 40, 10, BROWN)


def nota(p):
    p.line((18, 28), (82, 28), INK, 2)
    p.line((18, 40), (82, 40), INK, 2)
    p.line((18, 52), (82, 52), INK, 2)
    p.ellipse(22, 58, 22, 16, NAVY)
    p.rect(40, 18, 6, 48, NAVY, 2)
    p.polygon([(46, 18), (78, 10), (78, 24), (46, 32)], NAVY)


def roda(p):
    p.circle(50, 50, 30, (70, 78, 88))
    p.circle(50, 50, 12, (210, 214, 218))
    p.circle(50, 50, 30, INK, 4)
    for angle in ((50, 20), (80, 50), (50, 80), (20, 50)):
        p.line((50, 50), angle, (210, 214, 218), 3)


def suco(p):
    p.polygon([(32, 18), (40, 82), (60, 82), (68, 18)], (120, 196, 92))
    p.polygon([(34, 22), (42, 78), (58, 78), (66, 22)], (168, 220, 96))
    p.ellipse(30, 14, 40, 12, WHITE)
    p.circle(46, 40, 3, YELLOW)


def tatu(p):
    p.ellipse(18, 40, 64, 32, (164, 124, 78))
    p.circle(76, 48, 12, (164, 124, 78))
    p.rect(28, 44, 10, 16, (120, 86, 52), 3)
    p.rect(42, 42, 10, 18, (120, 86, 52), 3)
    p.rect(56, 44, 10, 16, (120, 86, 52), 3)
    p.circle(80, 46, 2, INK)
    p.ellipse(24, 68, 10, 8, BROWN)


def bico(p):
    p.circle(36, 48, 24, YELLOW)
    p.circle(28, 36, 8, YELLOW)
    p.polygon([(52, 40), (94, 48), (52, 58)], ORANGE)
    p.polygon([(54, 44), (86, 48), (54, 52)], (255, 196, 80))
    p.circle(30, 44, 3, INK)
    p.polygon([(18, 28), (28, 18), (36, 30)], RED)


def cubo(p):
    p.polygon([(24, 34), (50, 18), (76, 34), (50, 50)], (255, 176, 92))
    p.polygon([(24, 34), (50, 50), (50, 84), (24, 68)], (214, 122, 64))
    p.polygon([(50, 50), (76, 34), (76, 68), (50, 84)], (176, 86, 48))


def fita(p):
    p.polygon([(10, 40), (40, 28), (48, 50), (18, 62)], RED)
    p.polygon([(90, 40), (60, 28), (52, 50), (82, 62)], RED)
    p.circle(50, 48, 10, (176, 32, 48))
    p.polygon([(40, 56), (50, 88), (46, 56)], RED)
    p.polygon([(60, 56), (50, 88), (54, 56)], (150, 24, 40))


def luva(p):
    p.ellipse(22, 36, 56, 48, (92, 126, 196))
    p.rect(30, 18, 12, 28, (92, 126, 196), 6)
    p.rect(46, 14, 12, 30, (92, 126, 196), 6)
    p.rect(60, 22, 12, 24, (92, 126, 196), 6)
    p.rect(18, 40, 12, 22, (92, 126, 196), 6)


def pena(p):
    p.polygon([(50, 8), (70, 50), (50, 92), (30, 50)], WHITE)
    p.polygon([(50, 12), (62, 50), (50, 88), (50, 12)], (186, 214, 232))
    p.line((50, 16), (50, 88), BROWN, 2)


def selo(p):
    p.rect(18, 28, 64, 44, CREAM, 6)
    p.circle(50, 50, 14, RED)
    p.polygon([(50, 40), (53, 48), (62, 48), (55, 54), (58, 62), (50, 57), (42, 62), (45, 54), (38, 48), (47, 48)], GOLD)


def tela(p):
    p.rect(14, 16, 72, 52, (186, 220, 236), 6)
    p.rect(14, 16, 72, 52, BROWN, 4)
    p.rect(44, 68, 12, 12, BROWN, 2)
    p.rect(28, 78, 44, 6, BROWN, 2)
    p.circle(34, 36, 6, YELLOW)
    p.polygon([(28, 62), (48, 40), (70, 62)], GREEN)


def vila(p):
    casa(p)
    p.rect(62, 28, 8, 22, BROWN, 2)
    p.polygon([(58, 28), (66, 16), (74, 28)], RED)


def copo(p):
    p.polygon([(30, 22), (38, 78), (62, 78), (70, 22)], (186, 220, 236))
    p.ellipse(30, 16, 40, 14, (220, 240, 246))
    p.line((36, 40), (64, 40), BLUE, 3)


def galo(p):
    p.ellipse(24, 46, 48, 32, ORANGE)
    p.circle(66, 42, 14, ORANGE)
    p.polygon([(74, 36), (92, 42), (74, 48)], GOLD)
    p.polygon([(58, 24), (66, 12), (70, 28)], RED)
    p.polygon([(40, 28), (48, 16), (52, 30)], RED)
    p.line((36, 74), (36, 90), BROWN, 3)
    p.line((52, 76), (52, 90), BROWN, 3)


def lobo(p):
    p.polygon([(16, 70), (22, 48), (34, 36), (48, 48), (62, 28), (78, 48), (86, 74), (18, 78)], (120, 128, 140))
    p.polygon([(70, 58), (96, 36), (84, 66)], (120, 128, 140))
    _eyes(p, 52, 10, 2.4)
    p.polygon([(44, 60), (50, 66), (56, 60)], (80, 86, 96))


def muro(p):
    for row, y in enumerate((20, 40, 60)):
        offset = 10 if row % 2 else 0
        x = 8 - offset
        while x < 90:
            p.rect(x, y, 20, 16, (176, 140, 110), 2)
            x += 22


def pera(p):
    p.circle(50, 58, 24, (168, 196, 64))
    p.circle(58, 40, 14, (168, 196, 64))
    p.line((56, 22), (62, 12), BROWN, 3)
    p.ellipse(60, 14, 12, 8, GREEN)


def rede(p):
    p.polygon([(16, 30), (84, 22), (78, 70), (20, 78)], (96, 170, 196))
    for i in range(4):
        p.line((24, 36 + i * 10), (76, 30 + i * 10), WHITE, 1)
        p.line((28 + i * 12, 28), (24 + i * 12, 74), WHITE, 1)
    p.line((16, 30), (16, 90), BROWN, 4)


def soco(p):
    p.ellipse(16, 34, 62, 44, RED)
    p.ellipse(22, 40, 48, 28, (196, 48, 48))
    p.rect(58, 46, 28, 22, SKIN, 8)
    p.line((28, 48), (52, 48), (150, 30, 30), 3)
    p.circle(36, 46, 4, WHITE)


def bota(p):
    p.polygon([(28, 22), (52, 22), (56, 58), (82, 64), (82, 80), (24, 80), (24, 36)], BROWN)
    p.rect(28, 34, 22, 6, GOLD, 2)


def gelo(p):
    p.polygon([(28, 28), (72, 22), (78, 78), (22, 82)], (186, 220, 236))
    p.polygon([(34, 36), (52, 32), (48, 50), (32, 52)], WHITE)
    p.polygon([(56, 40), (70, 36), (68, 58), (52, 60)], WHITE)
    p.line((40, 34), (36, 74), (220, 240, 248), 2)
    p.line((58, 30), (62, 72), (220, 240, 248), 2)


def ralo(p):
    p.ellipse(8, 28, 84, 28, (176, 186, 196))
    p.circle(50, 58, 22, (90, 98, 108))
    p.circle(50, 58, 22, (40, 46, 52), 3)
    p.line((32, 58), (68, 58), (210, 216, 220), 3)
    p.line((50, 40), (50, 76), (210, 216, 220), 3)
    p.line((36, 46), (64, 70), (210, 216, 220), 2)
    p.line((64, 46), (36, 70), (210, 216, 220), 2)


def sala(p):
    p.rect(8, 16, 84, 68, (255, 232, 206), 4)
    p.rect(14, 22, 28, 22, (186, 220, 236), 3)
    p.line((28, 22), (28, 44), BROWN, 2)
    p.line((14, 33), (42, 33), BROWN, 2)
    p.rect(50, 48, 34, 18, (196, 96, 86), 6)
    p.rect(18, 62, 28, 14, BROWN, 3)
    p.rect(54, 68, 26, 8, (120, 86, 52), 2)


def medo(p):
    p.circle(50, 52, 28, SKIN)
    p.ellipse(22, 24, 56, 18, (90, 60, 40))
    p.polygon([(30, 40), (38, 28), (46, 42)], INK)
    p.polygon([(54, 42), (62, 28), (70, 40)], INK)
    p.circle(40, 50, 4, WHITE)
    p.circle(60, 50, 4, WHITE)
    p.circle(40, 51, 2, INK)
    p.circle(60, 51, 2, INK)
    p.ellipse(42, 64, 16, 12, (196, 90, 96))
    p.circle(74, 36, 4, BLUE)


def papo(p):
    p.ellipse(18, 22, 40, 28, (86, 150, 72))
    p.circle(70, 58, 22, (120, 190, 96))
    p.circle(28, 32, 3, INK)
    p.polygon([(48, 30), (70, 36), (48, 42)], (214, 120, 48))
    p.ellipse(62, 70, 28, 12, (70, 130, 64))


def topo(p):
    p.polygon([(6, 84), (34, 36), (50, 58), (72, 14), (96, 84)], (96, 140, 168))
    p.polygon([(64, 14), (80, 14), (74, 28)], WHITE)
    p.line((72, 14), (72, 2), BROWN, 2)
    p.polygon([(72, 4), (88, 8), (72, 14)], RED)
    p.line((8, 84), (94, 84), GREEN, 5)


def cena(p):
    p.rect(12, 22, 76, 58, (255, 214, 140), 4)
    p.polygon([(8, 18), (28, 22), (24, 78), (8, 80)], RED)
    p.polygon([(92, 18), (72, 22), (76, 78), (92, 80)], RED)
    p.circle(40, 48, 8, SKIN)
    p.rect(34, 56, 12, 16, TEAL, 3)
    p.circle(62, 46, 8, SKIN)
    p.rect(56, 54, 12, 18, (236, 112, 132), 3)


def cola(p):
    p.polygon([(40, 16), (60, 16), (64, 36), (36, 36)], BLUE)
    p.rect(38, 36, 24, 36, WHITE, 4)
    p.polygon([(42, 72), (50, 90), (58, 72)], (186, 220, 246))
    p.rect(44, 22, 12, 6, RED, 2)


def solo(p):
    p.rect(6, 28, 88, 52, (120, 86, 48), 4)
    p.rect(6, 28, 88, 16, (86, 160, 72), 2)
    for x in (18, 34, 50, 66, 82):
        p.line((x, 44), (x - 4, 28), (46, 120, 58), 2)
    p.ellipse(40, 58, 18, 8, (90, 60, 36))
    p.circle(70, 62, 4, (196, 92, 70))


def uva(p):
    for point in ((50, 36), (38, 48), (62, 48), (32, 62), (50, 62), (68, 62), (42, 76), (58, 76)):
        p.circle(*point, 8, (110, 64, 150))
    p.line((50, 28), (58, 14), BROWN, 3)
    p.ellipse(56, 12, 14, 8, GREEN)


def asa(p):
    p.polygon([(12, 58), (86, 18), (78, 42), (92, 62), (48, 70), (18, 78)], WHITE)
    p.line((20, 62), (78, 28), (150, 176, 196), 2)
    p.line((24, 68), (70, 40), (150, 176, 196), 2)
    p.line((30, 74), (60, 52), (150, 176, 196), 2)
    p.circle(16, 64, 6, YELLOW)


def pata(p):
    p.ellipse(22, 58, 56, 22, ORANGE)
    p.polygon([(24, 62), (18, 28), (30, 58)], ORANGE)
    p.polygon([(40, 60), (38, 18), (50, 58)], ORANGE)
    p.polygon([(56, 62), (64, 26), (70, 60)], ORANGE)
    p.line((20, 70), (76, 70), (214, 140, 60), 3)


def pico(p):
    p.polygon([(10, 84), (50, 12), (90, 84)], (120, 136, 156))
    p.polygon([(50, 12), (64, 28), (50, 24)], WHITE)
    p.polygon([(18, 84), (82, 84), (70, 92), (30, 92)], GREEN)


def cera(p):
    p.ellipse(28, 58, 44, 22, (246, 206, 120))
    p.rect(46, 22, 8, 40, GOLD, 2)
    p.circle(50, 20, 5, ORANGE)


def sede(p):
    p.polygon([(58, 16), (78, 48), (58, 86), (40, 48)], BLUE)
    p.circle(62, 40, 3, WHITE)
    p.circle(28, 40, 12, SKIN)
    p.rect(20, 52, 16, 22, TEAL, 4)
    p.polygon([(36, 46), (52, 40), (36, 54)], (186, 220, 236))


def tampa(p):
    p.rect(22, 40, 56, 36, (196, 132, 64), 4)
    p.ellipse(16, 28, 68, 22, (214, 160, 80))
    p.ellipse(22, 32, 56, 12, (236, 196, 120))
    p.rect(70, 34, 10, 8, BROWN, 2)


def macaco(p):
    p.circle(50, 48, 22, (140, 92, 52))
    p.circle(28, 58, 10, (140, 92, 52))
    p.circle(72, 58, 10, (140, 92, 52))
    p.circle(22, 78, 8, (140, 92, 52))
    p.ellipse(34, 40, 32, 26, SKIN)
    _eyes(p, 48, 7, 2.4)
    p.circle(50, 56, 2, INK)


def cavalo(p):
    p.ellipse(20, 46, 54, 28, (150, 96, 52))
    p.polygon([(62, 48), (78, 28), (88, 30), (84, 52), (74, 58)], (150, 96, 52))
    p.polygon([(70, 30), (66, 14), (80, 26)], (92, 60, 36))
    p.rect(28, 70, 6, 16, (92, 60, 36), 2)
    p.rect(58, 70, 6, 16, (92, 60, 36), 2)
    p.circle(80, 36, 2, INK)


def janela(p):
    p.rect(22, 16, 56, 64, (120, 78, 48), 6)
    p.rect(28, 22, 20, 24, (186, 220, 236), 3)
    p.rect(52, 22, 20, 24, (186, 220, 236), 3)
    p.rect(28, 50, 20, 24, (186, 220, 236), 3)
    p.rect(52, 50, 20, 24, (186, 220, 236), 3)
    p.line((50, 22), (50, 74), BROWN, 3)
    p.line((28, 48), (72, 48), BROWN, 3)


def panela(p):
    p.ellipse(18, 40, 64, 36, (180, 188, 196))
    p.ellipse(24, 36, 52, 16, (90, 98, 108))
    p.rect(8, 48, 14, 8, (140, 148, 156), 3)
    p.rect(78, 48, 14, 8, (140, 148, 156), 3)
    p.line((40, 28), (60, 18), BROWN, 3)


def pipoca(p):
    p.rect(30, 48, 40, 32, RED, 6)
    p.line((30, 58), (70, 58), WHITE, 3)
    for point in ((36, 40), (50, 28), (64, 38), (44, 22), (58, 18)):
        p.circle(*point, 8, CREAM)


def boneca(p):
    p.circle(50, 28, 14, SKIN)
    p.polygon([(28, 48), (72, 48), (80, 86), (20, 86)], PINK)
    p.rect(18, 52, 12, 28, SKIN, 6)
    p.rect(70, 52, 12, 28, SKIN, 6)
    _eyes(p, 28, 5, 2)
    p.polygon([(40, 16), (50, 8), (60, 16), (50, 20)], RED)


def tomate(p):
    p.circle(50, 56, 26, RED)
    p.ellipse(40, 24, 20, 12, GREEN)
    p.line((50, 30), (50, 18), GREEN, 3)
    p.circle(40, 50, 3, (255, 180, 170))


def banana(p):
    p.polygon([(22, 30), (70, 18), (84, 36), (40, 78), (24, 60)], YELLOW)
    p.polygon([(30, 36), (68, 26), (74, 40), (38, 66)], (230, 190, 50))
    p.line((26, 34), (22, 22), BROWN, 3)


def menino(p):
    p.circle(50, 24, 14, SKIN)
    p.ellipse(36, 12, 28, 12, BROWN)
    p.rect(34, 40, 32, 28, TEAL, 6)
    p.rect(22, 44, 12, 26, SKIN, 6)
    p.rect(66, 44, 12, 26, SKIN, 6)
    p.rect(38, 68, 10, 20, NAVY, 3)
    p.rect(54, 68, 10, 20, NAVY, 3)
    _eyes(p, 24, 5, 2)


def menina(p):
    p.circle(50, 26, 14, SKIN)
    p.ellipse(30, 16, 40, 18, (120, 72, 48))
    p.polygon([(30, 44), (70, 44), (78, 86), (22, 86)], (236, 112, 132))
    p.circle(78, 22, 5, PINK)
    _eyes(p, 26, 5, 2)


def sapato(p):
    p.polygon([(18, 58), (48, 50), (62, 36), (70, 36), (78, 58), (84, 70), (16, 72)], (92, 64, 150))
    p.line((40, 64), (70, 60), GOLD, 2)


def abelha(p):
    p.ellipse(28, 36, 44, 30, YELLOW)
    p.rect(36, 42, 6, 18, INK, 1)
    p.rect(50, 40, 6, 22, INK, 1)
    p.ellipse(22, 28, 22, 14, (186, 220, 246))
    p.ellipse(52, 24, 26, 16, (186, 220, 246))
    p.circle(64, 46, 8, INK)
    p.circle(70, 44, 2, WHITE)
    p.line((66, 36), (74, 22), INK, 2)


def aviao(p):
    p.polygon([(8, 52), (78, 40), (92, 48), (78, 56), (18, 62)], (220, 230, 236))
    p.polygon([(36, 48), (58, 18), (64, 48)], (180, 196, 210))
    p.polygon([(34, 56), (62, 78), (58, 56)], (180, 196, 210))
    p.circle(84, 48, 4, BLUE)


def anel(p):
    p.circle(50, 54, 22, GOLD)
    p.circle(50, 54, 12, (255, 248, 230))
    p.polygon([(50, 18), (58, 36), (42, 36)], (120, 210, 220))


def arvore(p):
    p.rect(44, 58, 12, 28, BROWN, 3)
    p.circle(50, 40, 24, GREEN)
    p.circle(34, 48, 16, (46, 130, 70))
    p.circle(66, 48, 16, (70, 160, 80))
    p.circle(58, 30, 6, (255, 140, 160))


def abacaxi(p):
    p.ellipse(30, 36, 40, 52, (214, 164, 48))
    for y in (46, 58, 70):
        p.line((34, y), (66, y), (176, 120, 32), 2)
    p.polygon([(40, 36), (50, 12), (60, 36)], GREEN)
    p.polygon([(34, 34), (46, 16), (50, 36)], (40, 130, 70))


def elefante(p):
    p.ellipse(16, 40, 60, 40, (150, 166, 184))
    p.circle(70, 40, 16, (150, 166, 184))
    p.rect(74, 48, 8, 28, (150, 166, 184), 4)
    p.ellipse(18, 28, 16, 14, (150, 166, 184))
    p.circle(76, 38, 2, INK)
    p.rect(28, 74, 8, 12, (120, 132, 150), 2)
    p.rect(50, 74, 8, 12, (120, 132, 150), 2)


def estrela(p):
    p.polygon([(50, 8), (60, 38), (92, 38), (66, 58), (76, 90), (50, 70), (24, 90), (34, 58), (8, 38), (40, 38)], GOLD)
    p.circle(50, 50, 6, WHITE)


def escada(p):
    p.line((28, 88), (28, 16), BROWN, 6)
    p.line((72, 88), (72, 16), BROWN, 6)
    for y in (24, 40, 56, 72):
        p.line((28, y), (72, y), (196, 140, 80), 5)


def espelho(p):
    p.ellipse(18, 8, 64, 76, GOLD)
    p.ellipse(26, 16, 48, 60, (214, 236, 244))
    p.circle(46, 40, 5, PINK)
    p.rect(46, 78, 8, 12, BROWN, 2)


def escola(p):
    p.rect(12, 40, 76, 42, CREAM, 4)
    p.polygon([(8, 42), (50, 16), (92, 42)], RED)
    p.rect(42, 56, 16, 26, BROWN, 3)
    p.rect(62, 22, 8, 20, CREAM, 2)
    p.polygon([(58, 22), (66, 10), (74, 22)], GOLD)


def igreja(p):
    p.rect(28, 48, 44, 36, CREAM, 3)
    p.polygon([(24, 50), (50, 22), (76, 50)], (120, 78, 48))
    p.rect(46, 18, 8, 16, BROWN, 2)
    p.line((50, 8), (50, 18), BROWN, 2)
    p.line((46, 12), (54, 12), BROWN, 2)
    p.rect(44, 64, 12, 20, BROWN, 3)
    p.circle(40, 60, 4, (186, 220, 236))
    p.circle(60, 60, 4, (186, 220, 236))


def ilha(p):
    p.ellipse(8, 58, 84, 22, BLUE)
    p.ellipse(24, 48, 52, 20, (214, 186, 96))
    p.rect(46, 30, 6, 20, BROWN, 2)
    p.circle(49, 28, 10, GREEN)


def ima(p):
    p.polygon([(22, 28), (40, 28), (40, 62), (30, 78), (22, 62)], RED)
    p.polygon([(60, 28), (78, 28), (78, 62), (70, 78), (60, 62)], BLUE)
    p.rect(40, 62, 20, 12, (180, 184, 188), 2)
    p.rect(22, 22, 18, 8, (230, 80, 70), 2)
    p.rect(60, 22, 18, 8, (80, 120, 210), 2)


def ovo(p):
    p.ellipse(28, 18, 44, 64, CREAM)
    p.ellipse(36, 28, 16, 22, WHITE)


def olho(p):
    p.ellipse(6, 28, 88, 44, WHITE)
    p.circle(50, 50, 16, (64, 150, 190))
    p.circle(50, 50, 8, INK)
    p.circle(56, 44, 3, WHITE)
    p.polygon([(8, 36), (50, 22), (92, 36), (50, 32)], SKIN)


def orelha(p):
    p.ellipse(18, 28, 36, 48, SKIN)
    p.ellipse(22, 8, 48, 78, SKIN)
    p.ellipse(36, 22, 22, 48, (236, 170, 150))
    p.ellipse(42, 36, 10, 22, (196, 120, 110))
    p.circle(30, 36, 2, INK)


def onibus(p):
    p.rect(10, 28, 80, 42, YELLOW, 8)
    p.rect(16, 36, 18, 14, (186, 220, 236), 3)
    p.rect(40, 36, 18, 14, (186, 220, 236), 3)
    p.rect(64, 36, 18, 14, (186, 220, 236), 3)
    p.circle(28, 74, 8, INK)
    p.circle(72, 74, 8, INK)
    p.rect(18, 54, 16, 10, (80, 90, 40), 2)


def unha(p):
    p.ellipse(8, 36, 48, 40, SKIN)
    p.rect(36, 14, 28, 58, SKIN, 12)
    p.ellipse(38, 6, 24, 22, (255, 236, 230))
    p.ellipse(42, 8, 16, 12, (255, 214, 214))
    p.line((38, 20), (62, 20), (214, 150, 146), 2)
    p.ellipse(40, 10, 8, 6, WHITE)


def urso(p):
    p.circle(50, 54, 24, (140, 96, 58))
    p.circle(28, 32, 10, (140, 96, 58))
    p.circle(72, 32, 10, (140, 96, 58))
    p.ellipse(36, 48, 28, 22, (214, 170, 120))
    _eyes(p, 50, 8, 2.4)
    p.circle(50, 58, 3, INK)


def livro(p):
    p.polygon([(18, 20), (50, 28), (50, 82), (18, 74)], (176, 48, 52))
    p.polygon([(82, 20), (50, 28), (50, 82), (82, 74)], (140, 36, 48))
    p.line((50, 28), (50, 82), CREAM, 2)
    p.line((28, 40), (44, 44), CREAM, 2)
    p.line((56, 44), (74, 40), CREAM, 2)


def leite(p):
    p.rect(34, 28, 32, 48, WHITE, 6)
    p.polygon([(34, 28), (50, 14), (66, 28)], WHITE)
    p.rect(40, 48, 20, 10, BLUE, 2)
    p.rect(46, 18, 8, 8, (200, 220, 236), 2)


def agua(p):
    p.ellipse(10, 58, 80, 22, BLUE)
    p.polygon([(30, 58), (40, 24), (50, 58)], (120, 190, 230))
    p.polygon([(50, 58), (64, 30), (74, 58)], (90, 160, 214))
    p.circle(42, 36, 3, WHITE)


def campo(p):
    p.ellipse(6, 50, 88, 30, (86, 170, 78))
    p.circle(78, 28, 12, GOLD)
    for x in (24, 40, 56, 70):
        p.line((x, 62), (x, 40), (46, 130, 60), 2)
        p.circle(x, 38, 3, (80, 160, 70))


def chave(p):
    p.circle(36, 36, 16, GOLD)
    p.circle(36, 36, 7, CREAM)
    p.rect(48, 32, 36, 8, GOLD, 2)
    p.rect(70, 40, 6, 12, GOLD, 2)
    p.rect(60, 40, 6, 8, GOLD, 2)


def praia(p):
    p.ellipse(4, 58, 92, 24, (214, 186, 110))
    p.ellipse(0, 46, 100, 20, BLUE)
    p.circle(76, 24, 10, GOLD)
    p.polygon([(18, 70), (28, 48), (34, 70)], BROWN)


def brinco(p):
    p.ellipse(28, 8, 36, 56, SKIN)
    p.ellipse(36, 20, 16, 28, (236, 180, 160))
    p.circle(46, 58, 6, GOLD)
    p.line((46, 64), (46, 74), GOLD, 2)
    p.circle(46, 82, 8, (120, 210, 214))


def flor(p):
    for point in ((50, 28), (32, 46), (40, 68), (60, 68), (68, 46)):
        p.circle(*point, 12, (236, 96, 120))
    p.circle(50, 50, 8, GOLD)
    p.line((50, 62), (50, 90), GREEN, 3)
    p.ellipse(52, 70, 16, 8, LEAF)


def maos(p):
    p.ellipse(6, 34, 40, 48, SKIN)
    p.ellipse(54, 34, 40, 48, SKIN)
    for x in (12, 22, 32):
        p.rect(x, 12, 8, 28, SKIN, 4)
    for x in (60, 70, 80):
        p.rect(x, 12, 8, 28, SKIN, 4)
    p.ellipse(8, 8, 8, 10, (255, 220, 214))
    p.ellipse(22, 6, 8, 10, (255, 220, 214))
    p.ellipse(64, 6, 8, 10, (255, 220, 214))
    p.ellipse(78, 6, 8, 10, (255, 220, 214))


def ponte(p):
    p.polygon([(8, 62), (28, 40), (72, 40), (92, 62), (92, 72), (8, 72)], BROWN)
    p.line((28, 40), (28, 78), BROWN, 4)
    p.line((72, 40), (72, 78), BROWN, 4)
    p.ellipse(8, 66, 84, 16, BLUE)


def porta(p):
    p.rect(28, 16, 44, 70, (150, 96, 52), 8)
    p.rect(34, 24, 32, 54, (120, 74, 40), 6)
    p.circle(58, 52, 3, GOLD)
    p.polygon([(24, 16), (50, 4), (76, 16)], RED)


def fogo(p):
    p.polygon([(50, 8), (78, 48), (68, 48), (80, 78), (50, 92), (20, 78), (32, 48), (22, 48)], ORANGE)
    p.polygon([(50, 28), (64, 58), (50, 80), (36, 58)], YELLOW)
    p.polygon([(50, 48), (56, 64), (50, 74), (44, 64)], WHITE)


def cama(p):
    p.rect(14, 48, 72, 24, (120, 150, 196), 6)
    p.rect(16, 36, 22, 16, WHITE, 4)
    p.rect(12, 40, 8, 36, BROWN, 3)
    p.rect(78, 44, 8, 32, BROWN, 3)
    p.line((14, 70), (86, 70), BROWN, 4)


def sol(p):
    p.circle(50, 50, 18, GOLD)
    for point in ((50, 16), (50, 84), (16, 50), (84, 50), (26, 26), (74, 26), (26, 74), (74, 74)):
        p.circle(*point, 5, ORANGE)


def lua(p):
    p.circle(54, 50, 26, (244, 220, 140))
    p.circle(68, 40, 20, (186, 206, 150))
    p.circle(42, 40, 3, (210, 170, 80))
    p.circle(48, 56, 2, (210, 170, 80))


def mar(p):
    p.ellipse(0, 40, 100, 22, (70, 150, 200))
    p.ellipse(-4, 54, 108, 20, (48, 120, 180))
    p.ellipse(0, 68, 100, 18, (30, 96, 160))
    p.circle(70, 24, 8, GOLD)


def pao(p):
    p.ellipse(12, 36, 76, 40, (214, 150, 72))
    p.ellipse(20, 42, 60, 22, (236, 190, 110))
    p.line((30, 48), (40, 58), (176, 110, 48), 2)
    p.line((48, 46), (58, 60), (176, 110, 48), 2)


def mel(p):
    p.polygon([(34, 22), (66, 22), (74, 78), (26, 78)], GOLD)
    p.ellipse(30, 16, 40, 16, (236, 176, 48))
    p.rect(42, 36, 16, 8, (176, 110, 30), 2)
    p.circle(50, 58, 6, (255, 214, 90))


def rio(p):
    p.polygon([(0, 30), (100, 48), (100, 78), (0, 64)], (64, 150, 196))
    p.polygon([(0, 40), (100, 58), (100, 68), (0, 52)], (140, 206, 230))
    p.ellipse(8, 70, 30, 16, GREEN)
    p.ellipse(64, 24, 28, 14, GREEN)


def ninho(p):
    p.ellipse(16, 48, 68, 32, (150, 104, 52))
    p.ellipse(24, 44, 52, 18, (120, 82, 40))
    p.ellipse(30, 36, 16, 20, CREAM)
    p.ellipse(50, 34, 16, 20, (255, 232, 210))
    p.circle(36, 44, 2, INK)


def navio(p):
    p.polygon([(10, 62), (20, 48), (80, 48), (92, 62)], BROWN)
    p.polygon([(16, 70), (84, 70), (74, 80), (26, 80)], (36, 64, 48))
    p.line((50, 48), (50, 16), BROWN, 3)
    p.polygon([(50, 18), (74, 34), (50, 34)], CREAM)
    p.ellipse(8, 64, 84, 12, BLUE)


def fada(p):
    p.circle(50, 36, 12, SKIN)
    p.polygon([(38, 48), (62, 48), (70, 82), (30, 82)], (170, 140, 230))
    p.ellipse(8, 40, 28, 22, (210, 230, 255))
    p.ellipse(64, 40, 28, 22, (210, 230, 255))
    p.polygon([(42, 18), (50, 6), (58, 18)], GOLD)
    _eyes(p, 36, 4, 1.8)


DRAW = {
    "bola": bola,
    "casa": casa,
    "pato": pato,
    "gato": gato,
    "mala": mala,
    "faca": faca,
    "dado": dado,
    "sapo": sapo,
    "vaca": vaca,
    "bolo": bolo,
    "lata": lata,
    "mapa": mapa,
    "pipa": pipa,
    "dedo": dedo,
    "foca": foca,
    "lupa": lupa,
    "mesa": mesa,
    "vela": vela,
    "nota": nota,
    "roda": roda,
    "suco": suco,
    "tatu": tatu,
    "bico": bico,
    "cubo": cubo,
    "fita": fita,
    "luva": luva,
    "pena": pena,
    "selo": selo,
    "tela": tela,
    "vila": vila,
    "copo": copo,
    "galo": galo,
    "lobo": lobo,
    "muro": muro,
    "pera": pera,
    "rede": rede,
    "soco": soco,
    "bota": bota,
    "gelo": gelo,
    "ralo": ralo,
    "sala": sala,
    "medo": medo,
    "papo": papo,
    "topo": topo,
    "cena": cena,
    "cola": cola,
    "solo": solo,
    "uva": uva,
    "asa": asa,
    "pata": pata,
    "pico": pico,
    "cera": cera,
    "sede": sede,
    "tampa": tampa,
    "macaco": macaco,
    "cavalo": cavalo,
    "janela": janela,
    "panela": panela,
    "pipoca": pipoca,
    "boneca": boneca,
    "tomate": tomate,
    "banana": banana,
    "menino": menino,
    "menina": menina,
    "sapato": sapato,
    "abelha": abelha,
    "avião": aviao,
    "anel": anel,
    "árvore": arvore,
    "abacaxi": abacaxi,
    "elefante": elefante,
    "estrela": estrela,
    "escada": escada,
    "espelho": espelho,
    "escola": escola,
    "igreja": igreja,
    "ilha": ilha,
    "imã": ima,
    "ovo": ovo,
    "olho": olho,
    "orelha": orelha,
    "ônibus": onibus,
    "unha": unha,
    "urso": urso,
    "livro": livro,
    "leite": leite,
    "água": agua,
    "campo": campo,
    "chave": chave,
    "praia": praia,
    "brinco": brinco,
    "flor": flor,
    "mãos": maos,
    "ponte": ponte,
    "porta": porta,
    "fogo": fogo,
    "cama": cama,
    "sol": sol,
    "lua": lua,
    "mar": mar,
    "pão": pao,
    "mel": mel,
    "rio": rio,
    "ninho": ninho,
    "navio": navio,
    "fada": fada,
}
