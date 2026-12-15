"""Mapa de cada mundo: dez fases numa trilha, abas dos mundos e meta de estrelas."""

from __future__ import annotations

import math

import pygame

from config import HEIGHT, WIDTH
from data import speech as S
from data.worlds import SLOTS, WORLD_COUNT, WORLDS, phase_id, phase_info
from graphics.art import Backdrop, draw_papaletras
from graphics.leo_rig import LeoRig
from graphics.papaletras import shared_puppet
from graphics.look import GOLD, INK, WHITE, draw_hero, draw_map_node, mix, overlay, round_box, text
from ui.widgets import Menu

NODES = [
    (150, 560), (320, 488), (500, 560), (680, 488), (860, 560),
    (1080, 470), (980, 296), (780, 250), (580, 300), (380, 236),
]


def _spline(nodes, steps=12):
    points = []
    padded = [nodes[0]] + list(nodes) + [nodes[-1]]
    for index in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[index - 1], padded[index], padded[index + 1], padded[index + 2]
        for step in range(steps):
            t = step / steps
            t2, t3 = t * t, t * t * t
            points.append(tuple(
                0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in range(2)
            ))
    points.append(nodes[-1])
    return points


PATH_STEPS = 12
PATH = _spline(NODES, PATH_STEPS)


def _arc_table(points) -> list[float]:
    total, table = 0.0, [0.0]
    for a, b in zip(points, points[1:]):
        total += math.hypot(b[0] - a[0], b[1] - a[1])
        table.append(total)
    return table


ARC = _arc_table(PATH)
NODE_ARC = [ARC[index * PATH_STEPS] for index in range(len(NODES))]
# Para onde cada direção leva, em todos os mundos (a trilha sobe na fase 6 e volta para a esquerda).
MOVES = {
    1: {"right": 2},
    2: {"left": 1, "right": 3},
    3: {"left": 2, "right": 4},
    4: {"left": 3, "right": 5},
    5: {"left": 4, "right": 6},
    6: {"left": 5, "down": 5, "up": 7},
    7: {"left": 8, "right": 6, "down": 6},
    8: {"left": 9, "right": 7},
    9: {"left": 10, "right": 8},
    10: {"right": 9},
}
WALK_SPEED = 250.0   # px/s na trilha
WALK_ACCEL = 950.0   # arranque e freada


def _arc_point(dist: float) -> tuple[float, float]:
    dist = max(0.0, min(ARC[-1], dist))
    low, high = 0, len(ARC) - 1
    while high - low > 1:
        mid = (low + high) // 2
        if ARC[mid] <= dist:
            low = mid
        else:
            high = mid
    span = ARC[high] - ARC[low] or 1.0
    t = (dist - ARC[low]) / span
    return (PATH[low][0] + (PATH[high][0] - PATH[low][0]) * t,
            PATH[low][1] + (PATH[high][1] - PATH[low][1]) * t)
PAPA_HEIGHT = 158
PAPA_WALK_HEIGHT = 146
PAPA_DELAY = 0.45
PAPA_SECONDS_PER_NODE = 1.55  # passo natural pela trilha


def papaletras_stand(slot: int) -> tuple[float, float, bool]:
    """Onde o Papaletras espera ao lado da fase: do lado oposto ao caminho que o Léo vem."""
    x, y = NODES[slot - 1]
    before = NODES[slot - 2][0] if slot > 1 else x - 1
    side = 1 if before <= x else -1
    return x + side * 92, y + 40, side < 0


def _path_point(position: float) -> tuple[float, float]:
    index = max(0.0, min(len(PATH) - 1.0, position))
    low = int(index)
    high = min(len(PATH) - 1, low + 1)
    frac = index - low
    return (PATH[low][0] + (PATH[high][0] - PATH[low][0]) * frac,
            PATH[low][1] + (PATH[high][1] - PATH[low][1]) * frac)


class PapaletrasWalker:
    """Leva o Papaletras caminhando pela trilha até a próxima fase trancada."""

    def __init__(self, start: int, target: int):
        self.start = start
        self.target = target
        self.time = -PAPA_DELAY
        self.length = max(1, target - start) * PAPA_SECONDS_PER_NODE
        self.x, self.y, self.flip = papaletras_stand(start)
        self.prev_x, self.prev_y = self.x, self.y
        self.moved = 0.0

    @property
    def done(self) -> bool:
        return self.time >= self.length

    def update(self, dt: float) -> float:
        """Atualiza e devolve quantos pixels andou neste frame (para o ciclo de passo)."""
        self.prev_x, self.prev_y = self.x, self.y
        self.time = min(self.length, self.time + dt)
        self.x, self.y, self.flip, _walk = self.pose()
        if self.time <= 0:
            self.moved = 0.0
            return 0.0
        dx, dy = self.x - self.prev_x, self.y - self.prev_y
        self.moved = math.hypot(dx, dy)
        return self.moved

    def pose(self) -> tuple[float, float, bool, float | None]:
        if self.time <= 0:
            x, y, flip = papaletras_stand(self.start)
            return x, y, flip, None
        t = max(0.0, min(1.0, self.time / self.length))
        sx, sy, _ = papaletras_stand(self.start)
        tx, ty, flip_end = papaletras_stand(self.target)
        a = (self.start - 1) * PATH_STEPS
        b = (self.target - 1) * PATH_STEPS
        px, py = _path_point(a + (b - a) * t)
        ax, ay = NODES[self.start - 1]
        bx, by = NODES[self.target - 1]
        ox = (sx - ax) + ((tx - bx) - (sx - ax)) * t
        oy = (sy - ay) + ((ty - by) - (sy - ay)) * t
        ahead = _path_point(a + (b - a) * min(1.0, t + 0.012))
        heading = ahead[0] - px
        flip = flip_end if self.done or abs(heading) < 0.5 else heading > 0
        # walk phase derivado da distância acumulada (preenchido no update do mapa)
        walk = None if self.done else 0.0
        return px + ox, py + oy, flip, walk


class MapScene:
    def __init__(self, app, world: int | None = None, notice: str = "", slot: int | None = None):
        self.app = app
        self.world = world or app.save.latest_world(app.profile)
        self.index = 0
        self.start_slot = slot
        self.notice = notice
        self.notice_time = 5.0 if notice else 0.0
        self.backdrop = Backdrop(f"map_{self.world}", darken=10)
        self.hero = list(NODES[0])
        self.dist = 0.0
        self.speed = 0.0
        self.queued: str | None = None
        self.rig = LeoRig(self.world)
        self.papa: PapaletrasWalker | None = None
        self.paused = False
        self.pause_menu = Menu([
            ("continuar", "Continuar"),
            ("ajustes", "Configurações"),
            ("menu", "Voltar ao menu"),
        ])

    def on_enter(self):
        self.app.reload_profile()
        self.paused = False
        self._enter_world(self.world, speak=not self.notice)
        if self.notice:
            self.app.speak(self.notice, "leo")

    def _enter_world(self, world: int, speak: bool = True):
        self.world = world
        self.backdrop.set(f"map_{world}")
        self.app.audio.play_music(WORLDS[world]["music"])
        unlocked = [slot for slot in range(1, SLOTS + 1) if self._open(slot)]
        pending = [slot for slot in unlocked if not self._row(slot).get("completed")]
        self.index = ((pending[0] if pending else (unlocked[-1] if unlocked else 1)) - 1)
        # voltando de uma fase, o Léo fica em cima dela
        if self.start_slot and self._open(self.start_slot):
            self.index = self.start_slot - 1
        self.start_slot = None
        self.hero = [NODES[self.index][0], NODES[self.index][1] - 20]
        self.dist = NODE_ARC[self.index]
        self.speed = 0.0
        self.queued = None
        self.rig = LeoRig(world)
        self._place_papaletras()
        if speak:
            self.app.speak(S.say(WORLDS[world]["name"] + ".", S.MAP_PICK))

    def papaletras_slot(self) -> int | None:
        """A próxima fase trancada; com todas abertas, ele espera na fase 10 até o mundo ser vencido."""
        if self.app.save.world_cleared(self.app.profile, self.world):
            return None
        locked = [slot for slot in range(1, SLOTS + 1) if not self._open(slot)]
        return locked[0] if locked else SLOTS

    def _place_papaletras(self) -> None:
        slot = self.papaletras_slot()
        if slot is None:
            self.papa = None
            return
        before = self.app.papaletras_spot.get(self.world)
        start = before if before is not None and before < slot else slot
        self.papa = PapaletrasWalker(start, slot)
        if start == slot:
            self.papa.time = self.papa.length
            puppet = getattr(self.app, "papa", None)
            if puppet is not None:
                puppet.set_phase("wait")
                puppet.force("idle")
        self.app.papaletras_spot[self.world] = slot

    def _pid(self, slot: int) -> int:
        return phase_id(self.world, slot)

    def _row(self, slot: int) -> dict:
        return self.app.profile["phases"].get(self._pid(slot), {})

    def _open(self, slot: int) -> bool:
        return self.app.save.unlocked(self.app.profile, self._pid(slot))

    def _say_phase(self):
        self.app.speak(phase_info(self._pid(self.index + 1))["title"] + ".")

    def update(self, dt, inp):
        self.app.handle_global(inp)
        self.backdrop.update(dt)
        self.notice_time = max(0.0, self.notice_time - dt)
        walking = False
        moved = 0.0
        if self.papa is not None and not self.papa.done:
            moved = self.papa.update(dt)
            walking = self.papa.time > 0
        puppet = getattr(self.app, "papa", None) or shared_puppet()
        if walking:
            puppet.set_phase("walk")
        else:
            if puppet.phase != "wait":
                puppet.set_phase("wait")
        # Mira sempre no Léo (corpo), nunca no nó da fase.
        leo_aim = (self.hero[0], self.hero[1] - 10)
        puppet.aim = leo_aim
        puppet.update(dt, walking=walking, distance_delta=moved)
        if self.paused:
            self._paused(inp)
            return
        if inp.pause:
            self.paused = True
            self.pause_menu.index = 0
            self.app.audio.play_sfx("pause")
            return
        if inp.back:
            self.app.goto("title")
            return
        if inp.tab or inp.hint or inp.listen:
            self._switch_world(inp.tab or (1 if inp.hint else -1))
            return
        direction = ("left" if inp.left else "right" if inp.right else
                     "up" if inp.up else "down" if inp.down else None)
        if direction:
            # andando: guarda o próximo passo (segurar a seta atravessa várias fases)
            if self._walking():
                self.queued = direction
            else:
                self._step(direction)
        elif inp.click:
            for world, rect in self._tabs():
                if rect.collidepoint(inp.mouse):
                    self._switch_world(world - self.world)
                    return
            for index, (x, y) in enumerate(NODES):
                if (inp.mouse[0] - x) ** 2 + (inp.mouse[1] - y) ** 2 < 50 ** 2:
                    if index != self.index:
                        self._move_to(index)
                    else:
                        self._enter()
                    return
            if self._enter_rect().collidepoint(inp.mouse):
                self._enter()
        elif inp.confirm:
            if self._walking():
                self.queued = "enter"
            else:
                self._enter()
        self._walk(dt)

    def _walking(self) -> bool:
        return abs(NODE_ARC[self.index] - self.dist) > 0.5

    def _step(self, direction: str) -> None:
        target = MOVES[self.index + 1].get(direction)
        if target is not None:
            self._move_to(target - 1)

    def _walk(self, dt: float) -> None:
        """Anda pela trilha curva: arranca, mantém o passo e freia chegando na fase."""
        gap = NODE_ARC[self.index] - self.dist
        if abs(gap) > 0.5:
            # com o próximo passo já pedido, não freia: emenda uma fase na outra
            cap = WALK_SPEED if self.queued in MOVES[self.index + 1] else min(
                WALK_SPEED, math.sqrt(2 * WALK_ACCEL * abs(gap)) + 24)
            self.speed = min(cap, self.speed + WALK_ACCEL * dt)
            self.dist += math.copysign(min(abs(gap), self.speed * dt), gap)
        if abs(NODE_ARC[self.index] - self.dist) <= 0.5:
            self.dist = NODE_ARC[self.index]
            queued, self.queued = self.queued, None
            if queued == "enter":
                self.speed = 0.0
                self._enter()
            elif queued:
                self._step(queued)
            if not self._walking():
                self.speed = 0.0
        x, y = _arc_point(self.dist)
        self.hero = [x, y - 20]

    def _paused(self, inp) -> None:
        choice = self.pause_menu.handle(inp, pygame.Rect(420, 260, 440, 220))
        if choice == "__nav__":
            self.app.audio.play_sfx("navigate")
        elif choice == "continuar" or inp.back or inp.pause:
            self.paused = False
            self.app.audio.play_sfx("select")
        elif choice == "ajustes":
            self.app.audio.play_sfx("select")
            self.app.goto("settings", origin="map")
        elif choice == "menu":
            self.app.audio.play_sfx("select")
            self.app.goto("title")

    def _move_to(self, index: int) -> None:
        """Só deixa o Léo ir até fases abertas; fases trancadas bloqueiam o movimento."""
        index = max(0, min(SLOTS - 1, index))
        if index == self.index:
            return
        if not self._open(index + 1):
            self.app.audio.play_sfx("wrong")
            self.notice = self.app.ui_line("phase_locked")
            self.notice_time = 2.2
            self.app.speak(self.notice, "leo")
            return
        self.index = index
        self.app.audio.play_sfx("navigate")
        self._say_phase()

    def _switch_world(self, step: int):
        world = self.world + step
        if step == 0 or not 1 <= world <= WORLD_COUNT:
            return
        if not self.app.save.world_unlocked(self.app.profile, world):
            self.app.audio.play_sfx("wrong")
            self.notice = self.app.ui_line("world_locked")
            self.notice_time = 3.0
            self.app.speak(self.notice, "leo")
            return
        self.app.audio.play_sfx("transition")
        self._enter_world(world)

    def _enter(self):
        slot = self.index + 1
        if self._open(slot):
            self.app.audio.play_sfx("select")
            self.app.goto("phase", phase_id=self._pid(slot))
        else:
            self.notice = self.app.ui_line("phase_locked")
            self.notice_time = 2.6
            self.app.audio.play_sfx("wrong")
            self.app.speak(self.notice, "leo")

    def _tabs(self):
        return [(world, pygame.Rect(470 + (world - 1) * 104, 14, 96, 50)) for world in range(1, WORLD_COUNT + 1)]

    def _enter_rect(self):
        return pygame.Rect(820, 640, 300, 60)

    def draw(self, surface):
        fonts = self.app.fonts
        self.backdrop.draw(surface)
        color = WORLDS[self.world]["color"]
        pygame.draw.lines(surface, (40, 24, 10), False, [(x, y + 8) for x, y in PATH], 24)
        pygame.draw.lines(surface, mix(color, INK, 0.35), False, PATH, 18)
        pygame.draw.lines(surface, mix(color, WHITE, 0.55), False, PATH, 6)
        for index, (x, y) in enumerate(NODES):
            slot = index + 1
            row = self._row(slot)
            stars = int(row.get("stars", 0)) if row.get("completed") else 0
            info = phase_info(self._pid(slot))
            draw_map_node(surface, fonts, x, y, slot, info["label"], stars, index == self.index, self._open(slot), self.app.tick)
        actors = []
        if self.papa is not None:
            px, py, flip, walk = self.papa.pose()
            actors.append((py, "papa", (px, py, flip, walk)))
        actors.append((self.hero[1] + 10, "leo", (self.hero[0], self.hero[1] - 46)))
        for _, kind, payload in sorted(actors, key=lambda actor: actor[0]):
            if kind == "papa":
                px, py, flip, walk = payload
                puppet = getattr(self.app, "papa", None) or shared_puppet()
                walking = puppet.phase == "walk" and not (self.papa is not None and self.papa.done)
                height = PAPA_WALK_HEIGHT if walking else PAPA_HEIGHT
                # Sem `walk=` fixo: o puppet escolhe o frame pela distância / ação.
                draw_papaletras(
                    surface, px, py, height, self.app.tick, flip=flip, walk=None, shadow=True,
                    fonts=fonts, puppet=puppet, aim_at=(self.hero[0], self.hero[1] - 10),
                )
            else:
                hx, hy = payload
                draw_hero(surface, hx, hy, self.app.tick, scale=0.8, facing=self.rig.facing, world=self.world,
                          rig=self.rig)
        self._top_bar(surface)
        self._bottom_bar(surface)
        if self.notice_time and self.notice:
            lines = fonts.wrap(self.notice, 22, 760)
            box = pygame.Rect(240, 96, 800, 24 + 30 * len(lines))
            round_box(surface, box, (15, 23, 42), GOLD, 16, 3)
            for number, line in enumerate(lines):
                text(surface, fonts, line, 22, (box.centerx, box.y + 12 + number * 30), WHITE, None, "midtop")
        if self.paused:
            self._draw_pause(surface)

    def _draw_pause(self, surface) -> None:
        from ui.theme import footer, modal

        modal(surface, self.app.fonts, pygame.Rect(380, 150, 520, 380), "Pausa", subtitle=WORLDS[self.world]["name"])
        self.pause_menu.draw(surface, self.app.fonts, self.app.palette, pygame.Rect(420, 260, 440, 220), self.app.tick)
        footer(surface, self.app.fonts, self.app.input.device, [("nav", "Escolher"), ("confirm", "Confirmar"),
                                                                ("back", "Continuar")])

    def _top_bar(self, surface):
        fonts = self.app.fonts
        bar = pygame.Rect(16, 12, 440, 70)
        round_box(surface, bar, (15, 23, 42), WORLDS[self.world]["color"], 18, 3)
        text(surface, fonts, f"MUNDO {self.world}", 18, (34, 20), (254, 240, 138), None, "topleft")
        text(surface, fonts, WORLDS[self.world]["name"], 26, (34, 42), WHITE, None, "topleft")
        for world, rect in self._tabs():
            open_ = self.app.save.world_unlocked(self.app.profile, world)
            active = world == self.world
            fill = WORLDS[world]["color"] if open_ else (71, 85, 105)
            round_box(surface, rect, mix(fill, INK, 0.2 if active else 0.45), GOLD if active else WHITE, 14, 3 if active else 1)
            if open_:
                text(surface, fonts, str(world), 24, rect.center, WHITE, None, "center")
            else:
                body = pygame.Rect(0, 0, 22, 16)
                body.midtop = (rect.centerx, rect.centery - 2)
                pygame.draw.arc(surface, WHITE, pygame.Rect(body.x + 4, body.y - 12, 14, 22), 0, math.pi, 3)
                pygame.draw.rect(surface, WHITE, body, border_radius=3)
            if self.app.save.world_cleared(self.app.profile, world):
                pygame.draw.circle(surface, GOLD, (rect.right - 10, rect.y + 10), 7)
        stars = self.app.save.world_stars(self.app.profile, self.world)
        goal = self.app.save.star_goal(self.app.profile)
        box = pygame.Rect(1000, 12, 210, 70)
        round_box(surface, box, (15, 23, 42), GOLD, 18, 3)
        text(surface, fonts, f"★ {stars} / 30", 26, (box.centerx, box.y + 8), GOLD, None, "midtop")
        text(surface, fonts, f"Meta {goal}", 18, (box.centerx, box.y + 42), WHITE, None, "midtop")

    def _bottom_bar(self, surface):
        fonts = self.app.fonts
        info = phase_info(self._pid(self.index + 1))
        bar = pygame.Rect(16, 640, 790, 64)
        round_box(surface, bar, (15, 23, 42), WORLDS[self.world]["color"], 18, 3)
        text(surface, fonts, f"Fase {info['slot']} · {info['title']}", 26, (34, bar.centery), WHITE, None, "midleft")
        rect = self._enter_rect()
        open_ = self._open(self.index + 1)
        fill = (22, 163, 74) if open_ else (100, 116, 139)
        pulse = int(abs(math.sin(self.app.tick * 3)) * 4) if open_ else 0
        round_box(surface, rect.inflate(pulse, pulse), fill, GOLD if open_ else WHITE, 20, 3)
        text(surface, fonts, "JOGAR" if open_ else "TRANCADA", 28, rect.center, WHITE, INK, "center")
