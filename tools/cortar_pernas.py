"""Separa o Léo parado (leo_w<N>_stand.png) em corpo + duas pernas para a animação por partes.

Uso: python tools/cortar_pernas.py
Gera assets/art/leo_w<N>_body.png, leo_w<N>_leg_a.png, leo_w<N>_leg_b.png e
assets/art/leo_parts.json com o quadril de cada perna (coordenadas do stand).
A perna "a" é a da esquerda da imagem (o Léo desenhado olha para a esquerda).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "art"
# a perna desenhada continua por trás do corpo: girando, o topo nunca descola
OVERLAP = 0.55


def _feet(mask: pygame.mask.Mask, top: int):
    """Componentes abaixo da linha `top` que chegam ao chão (os pés)."""
    w, h = mask.get_size()
    region = pygame.mask.Mask((w, h))
    region.draw(mask, (0, 0))
    region.erase(pygame.mask.Mask((w, top), fill=True), (0, 0))
    floor = int(h * 0.9)
    legs = []
    for part in region.connected_components(minimum=30):
        rects = part.get_bounding_rects()
        if rects and max(r.bottom for r in rects) >= floor:
            legs.append(part)
    return legs


def cut(world: int) -> dict:
    stand = pygame.image.load(str(ART / f"leo_w{world}_stand.png")).convert_alpha()
    w, h = stand.get_size()
    mask = pygame.mask.from_surface(stand, 100)
    # sobe a linha de corte enquanto as duas pernas continuam separadas
    hip = h - 1
    for top in range(h - 8, h // 2, -1):
        if len(_feet(mask, top)) >= 2:
            hip = top
        elif hip < h - 1:
            break
    parts = sorted(_feet(mask, hip), key=lambda m: m.count(), reverse=True)
    if len(parts) < 2:
        raise SystemExit(f"mundo {world}: não achei duas pernas")
    legs = sorted(parts[:2], key=lambda m: m.centroid()[0])
    # pedaços soltos (chamas do propulsor, sola) vão junto com a perna mais próxima
    for extra in parts[2:]:
        near = min(legs, key=lambda m: abs(m.centroid()[0] - extra.centroid()[0]))
        near.draw(extra, (0, 0))
    body = stand.copy()
    info = {"size": [w, h], "hip_y": hip, "legs": []}
    faint = pygame.mask.from_surface(stand, 1)
    below = pygame.mask.Mask((w, h))
    below.draw(pygame.mask.Mask((w, h - hip), fill=True), (0, hip))
    for name, leg in zip("ab", legs):
        # a borda de baixo do corpo encosta na perna: fica só a largura da canela
        shin = [x for x in range(w) for y in range(hip + 12, hip + 24) if leg.get_at((x, y))]
        lane = pygame.mask.Mask((w, h))
        lane.draw(pygame.mask.Mask((max(shin) - min(shin) + 9, h), fill=True), (min(shin) - 4, 0))
        lane.draw(pygame.mask.Mask((w, max(0, h - hip - 30)), fill=True), (0, hip + 30))
        leg = leg.overlap_mask(lane, (0, 0))
        # borda suavizada (alfa baixo) também sai do corpo
        grown = pygame.mask.Mask((w, h))
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                grown.draw(leg, (dx, dy))
        leg = grown.overlap_mask(faint, (0, 0)).overlap_mask(below, (0, 0)).overlap_mask(lane, (0, 0))
        box = leg.get_bounding_rects()[0].unionall(leg.get_bounding_rects())
        cut_leg = pygame.Surface(box.size, pygame.SRCALPHA)
        for y in range(box.top, box.bottom):
            for x in range(box.left, box.right):
                if leg.get_at((x, y)):
                    cut_leg.set_at((x - box.left, y - box.top), stand.get_at((x, y)))
                    body.set_at((x, y), (0, 0, 0, 0))
        # prolonga o topo da perna para dentro do corpo (fica escondido atrás dele)
        extra = int(box.height * OVERLAP)
        top_row = cut_leg.subsurface((0, 0, box.width, max(1, box.height // 6))).copy()
        full = pygame.Surface((box.width, box.height + extra), pygame.SRCALPHA)
        full.blit(pygame.transform.scale(top_row, (box.width, extra + 2)), (0, 0))
        full.blit(cut_leg, (0, extra))
        pygame.image.save(full, str(ART / f"leo_w{world}_leg_{name}.png"))
        # quadril: meio do topo visível da perna
        cols = [x for x in range(box.left, box.right) if leg.get_at((x, box.top + 2))]
        hip_x = (min(cols) + max(cols)) / 2 if cols else box.centerx
        info["legs"].append({"name": name, "left": box.left, "top": box.top - extra,
                             "hip": [round(hip_x, 1), box.top], "length": box.height})
    pygame.image.save(body, str(ART / f"leo_w{world}_body.png"))
    return info


def main() -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))
    parts = {}
    for world in range(1, 6):
        parts[str(world)] = cut(world)
        legs = parts[str(world)]["legs"]
        print(f"mundo {world}: quadril y={parts[str(world)]['hip_y']}",
              [(leg["hip"], leg["length"]) for leg in legs])
    (ART / "leo_parts.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
