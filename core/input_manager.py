"""Teclado, mouse e joystick USB com detecção do dispositivo ativo."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from config import DEADZONE, NAV_REPEAT_DELAY, NAV_REPEAT_RATE

CONFIRM_KEYS = {pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER}
HINT_KEYS = {pygame.K_h, pygame.K_F1}
# Dentro das fases (referência PlayStation): Z = Quadrado corre, X = gracinha do Léo,
# C = Triângulo explica o objetivo, V = Bola pede dica.
TIP_KEYS = {pygame.K_v}
EXPLAIN_KEYS = {pygame.K_c}
LISTEN_KEYS = {pygame.K_l}
TAB_KEYS = {pygame.K_q: -1, pygame.K_PAGEUP: -1, pygame.K_e: 1, pygame.K_PAGEDOWN: 1}
PAUSE_KEYS = {pygame.K_ESCAPE, pygame.K_BACKSPACE}
FULLSCREEN_KEYS = {pygame.K_F11}
TELEMETRY_KEYS = {pygame.K_F9}
COMFORT_KEYS = {pygame.K_F10}

# Controles USB sem mapeamento do SDL (referência PlayStation):
# Sony no Linux (PS3/PS4): 0=X, 1=Bola, 2=Triângulo, 3=Quadrado.
# Clones genéricos ("USB Gamepad"): 0=Triângulo, 1=Bola, 2=X, 3=Quadrado.
# O nome do aparelho diz qual dos dois é. Quadrado (3) só corre.
# 4=L1, 5=R1, 6=Select/Back, 7=Start (em muitos pads 9 também é Start).
# D-pad em botões quando o aparelho não expõe hat: 13–16 no PS3, 11–14 no layout do SDL.
# Importante: NÃO misturar Start com confirmar — em vários USB o Start é o botão 9.
SONY_FACE = {0: "confirm", 1: "tip", 2: "explain"}
GENERIC_FACE = {0: "explain", 1: "tip", 2: "confirm"}
SONY_NAMES = ("sony", "playstation", "wireless controller", "dualshock", "dualsense", "ps3", "ps4", "ps5")
BACK_BUTTONS = {6}
PAUSE_BUTTONS = {7, 8, 9, 10}
HINT_BUTTONS = {5}
LISTEN_BUTTONS = {4}
RUN_BUTTON = 3
DPAD_BUTTONS = {11: (0, -1), 12: (0, 1), 13: (-1, 0), 14: (1, 0)}
PS3_DPAD_BUTTONS = {13: (0, -1), 14: (0, 1), 15: (-1, 0), 16: (1, 0)}
EMOTE_KEYS = {pygame.K_x}
RUN_KEYS = (pygame.K_z, pygame.K_LSHIFT, pygame.K_RSHIFT)


def is_sony(name: str) -> bool:
    lowered = (name or "").lower()
    return any(mark in lowered for mark in SONY_NAMES)


def dpad_buttons(joy) -> dict[int, tuple[int, int]]:
    """Botões de direção deste controle (vazio quando o direcional vem como hat)."""
    try:
        if joy.get_numhats():
            return {}
        count = joy.get_numbuttons()
    except (pygame.error, AttributeError):
        return {}
    if count >= 17:
        return PS3_DPAD_BUTTONS
    if count >= 15:
        return DPAD_BUTTONS
    return {}


def action_for_button(button: int, dpad: dict | None = None, sony: bool = False) -> str | None:
    dpad = DPAD_BUTTONS if dpad is None else dpad
    if button in dpad:
        dx, dy = dpad[button]
        if dy < 0:
            return "up"
        if dy > 0:
            return "down"
        if dx < 0:
            return "left"
        return "right"
    if button == RUN_BUTTON:
        return None
    # Pausa primeiro: evita Start (às vezes 9) ser tratado como confirmação.
    if button in PAUSE_BUTTONS:
        return "pause"
    face = SONY_FACE if sony else GENERIC_FACE
    if button in face:
        return face[button]
    if button in BACK_BUTTONS:
        return "back"
    if button in HINT_BUTTONS:
        return "hint"
    if button in LISTEN_BUTTONS:
        return "listen"
    return None


def action_for_controller_button(button: int) -> str | None:
    """Mapeamento semântico SDL (Start = pausa, A = confirma)."""
    if button == pygame.CONTROLLER_BUTTON_START:
        return "pause"
    if button == pygame.CONTROLLER_BUTTON_BACK:
        return "back"
    if button == pygame.CONTROLLER_BUTTON_A:
        return "confirm"
    if button == pygame.CONTROLLER_BUTTON_B:
        return "tip"
    # CONTROLLER_BUTTON_X é o Quadrado: só corre.
    if button == pygame.CONTROLLER_BUTTON_Y:
        return "explain"
    if button == pygame.CONTROLLER_BUTTON_LEFTSHOULDER:
        return "listen"
    if button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
        return "hint"
    if button == pygame.CONTROLLER_BUTTON_DPAD_UP:
        return "up"
    if button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
        return "down"
    if button == pygame.CONTROLLER_BUTTON_DPAD_LEFT:
        return "left"
    if button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT:
        return "right"
    return None


@dataclass
class InputState:
    held_x: float = 0.0
    held_y: float = 0.0
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    confirm: bool = False
    confirm_held: bool = False
    back: bool = False
    hint: bool = False
    listen: bool = False
    tab: int = 0
    pause: bool = False
    fullscreen: bool = False
    telemetry: bool = False
    comfort: bool = False
    click: bool = False
    mouse: tuple[int, int] = (0, 0)
    pointer: tuple[float, float] = (640, 360)
    device: str = "teclado"
    joystick_name: str = ""
    chars: str = ""
    text: str = ""
    erase: bool = False
    run: bool = False
    emote: bool = False
    tip: bool = False
    explain: bool = False


class InputManager:
    def __init__(self):
        self.joysticks: list[pygame.joystick.Joystick] = []
        self.controllers: list = []
        self.device = "teclado"
        self.joystick_name = ""
        self.pointer = [640.0, 360.0]
        self._nav_hold = 0.0
        self._nav_dir = (0, 0)
        self.available = True
        self.refresh_joysticks()

    def refresh_joysticks(self) -> None:
        self.joysticks = []
        self.controllers = []
        try:
            if not pygame.get_init():
                return
            if not pygame.joystick.get_init():
                pygame.joystick.init()
            try:
                if hasattr(pygame, "controller") and not pygame.controller.get_init():
                    pygame.controller.init()
            except Exception:
                pass
            for index in range(pygame.joystick.get_count()):
                joy = pygame.joystick.Joystick(index)
                joy.init()
                self.joysticks.append(joy)
                # GameController: Start/A/B pelo nome semântico, não pelo número cru.
                try:
                    if hasattr(pygame, "controller") and pygame.controller.is_controller(index):
                        pad = pygame.controller.Controller(index)
                        pad.init()
                        self.controllers.append(pad)
                except Exception:
                    pass
            if self.joysticks and self.device != "controle":
                self.joystick_name = self.joysticks[0].get_name()
            self.available = True
        except pygame.error:
            self.joysticks = []
            self.controllers = []
            self.available = False

    def _apply_action(self, state: InputState, action: str | None) -> None:
        if action == "confirm":
            state.confirm = True
        elif action == "back":
            state.back = True
        elif action == "pause":
            state.pause = True
            state.confirm = False  # Start nunca confirma opção
        elif action == "hint":
            state.hint = True
        elif action == "tip":
            # Bola: volta nos menus e pede dica dentro da fase
            state.back = True
            state.tip = True
        elif action == "explain":
            state.explain = True
        elif action == "listen":
            state.listen = True
        elif action == "up":
            state.up = True
        elif action == "down":
            state.down = True
        elif action == "left":
            state.left = True
        elif action == "right":
            state.right = True

    def _read_stick(self, joy) -> tuple[float, float, int, int]:
        axis_x = 0.0
        axis_y = 0.0
        hat_x = 0
        hat_y = 0
        try:
            if joy.get_numaxes() >= 1:
                raw_x = joy.get_axis(0)
                if abs(raw_x) > DEADZONE:
                    axis_x = raw_x
            if joy.get_numaxes() >= 2:
                raw_y = joy.get_axis(1)
                if abs(raw_y) > DEADZONE:
                    axis_y = raw_y
            if joy.get_numhats():
                hat_x, hat_y_raw = joy.get_hat(0)
                hat_y = -hat_y_raw
            count = joy.get_numbuttons()
            for button, (dx, dy) in dpad_buttons(joy).items():
                if button < count and joy.get_button(button):
                    if dx:
                        hat_x = dx
                    if dy:
                        hat_y = dy
        except pygame.error:
            pass
        return axis_x, axis_y, hat_x, hat_y

    @staticmethod
    def _read_pad(pad) -> tuple[float, float, int, int]:
        """Controle conhecido pelo SDL: direcional e analógico pelos nomes, não pelos números."""
        axis_x = axis_y = 0.0
        hat_x = hat_y = 0
        try:
            raw_x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
            raw_y = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
            axis_x = raw_x if abs(raw_x) > DEADZONE else 0.0
            axis_y = raw_y if abs(raw_y) > DEADZONE else 0.0
            hat_x = int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT)) - int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT))
            hat_y = int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_DOWN)) - int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_UP))
        except (pygame.error, AttributeError):
            pass
        return axis_x, axis_y, hat_x, hat_y

    def _joystick(self, instance_id):
        for joy in self.joysticks:
            try:
                if joy.get_instance_id() == instance_id:
                    return joy
            except pygame.error:
                continue
        return self.joysticks[0] if self.joysticks else None

    def _run_held(self) -> bool:
        """Quadrado segurado: pelo nome semântico quando o SDL conhece o controle."""
        try:
            if self.controllers:
                return any(pad.get_button(pygame.CONTROLLER_BUTTON_X) for pad in self.controllers)
            return any(joy.get_numbuttons() > RUN_BUTTON and joy.get_button(RUN_BUTTON) for joy in self.joysticks)
        except pygame.error:
            return False

    def poll(self, events: list, dt: float = 0.016) -> InputState:
        state = InputState(device=self.device, joystick_name=self.joystick_name)
        keys = pygame.key.get_pressed() if pygame.get_init() else []
        keyboard_x = 0.0
        keyboard_y = 0.0
        if keys:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                keyboard_x -= 1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                keyboard_x += 1
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                keyboard_y -= 1
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                keyboard_y += 1
            state.confirm_held = bool(keys[pygame.K_RETURN] or keys[pygame.K_SPACE])
            state.run = any(keys[key] for key in RUN_KEYS)
        state.run = state.run or self._run_held()

        axis_x = 0.0
        axis_y = 0.0
        hat_x = 0
        hat_y = 0
        joy_confirm = False
        # Controle conhecido pelo SDL: só a API semântica (os números crus variam de driver para driver).
        for pad in list(self.controllers):
            jx, jy, hx, hy = self._read_pad(pad)
            if abs(jx) > abs(axis_x):
                axis_x = jx
            if abs(jy) > abs(axis_y):
                axis_y = jy
            hat_x, hat_y = hx or hat_x, hy or hat_y
            try:
                joy_confirm = joy_confirm or bool(pad.get_button(pygame.CONTROLLER_BUTTON_A))
            except pygame.error:
                pass
        for joy in [] if self.controllers else list(self.joysticks):
            try:
                jx, jy, hx, hy = self._read_stick(joy)
                if abs(jx) > abs(axis_x):
                    axis_x = jx
                if abs(jy) > abs(axis_y):
                    axis_y = jy
                if hx:
                    hat_x = hx
                if hy:
                    hat_y = hy
                dpad = dpad_buttons(joy)
                for button in range(min(joy.get_numbuttons(), 17)):
                    if joy.get_button(button) and action_for_button(button, dpad, is_sony(joy.get_name())) == "confirm":
                        joy_confirm = True
                        break
            except pygame.error:
                continue

        state.held_x = axis_x or float(hat_x) or keyboard_x
        state.held_y = axis_y or float(hat_y) or keyboard_y
        if abs(state.held_x) < 0.2:
            state.held_x = 0.0
        if abs(state.held_y) < 0.2:
            state.held_y = 0.0

        digital_x = 0
        digital_y = 0
        if state.held_x < -DEADZONE or hat_x < 0 or keyboard_x < 0:
            digital_x = -1
        elif state.held_x > DEADZONE or hat_x > 0 or keyboard_x > 0:
            digital_x = 1
        if state.held_y < -DEADZONE or hat_y < 0 or keyboard_y < 0:
            digital_y = -1
        elif state.held_y > DEADZONE or hat_y > 0 or keyboard_y > 0:
            digital_y = 1

        if (digital_x, digital_y) != (0, 0):
            if (digital_x, digital_y) != self._nav_dir:
                self._nav_dir = (digital_x, digital_y)
                self._nav_hold = 0.0
                state.left = digital_x < 0
                state.right = digital_x > 0
                state.up = digital_y < 0
                state.down = digital_y > 0
            else:
                self._nav_hold += dt
                if self._nav_hold >= NAV_REPEAT_DELAY:
                    self._nav_hold = NAV_REPEAT_DELAY - NAV_REPEAT_RATE
                    state.left = digital_x < 0
                    state.right = digital_x > 0
                    state.up = digital_y < 0
                    state.down = digital_y > 0
        else:
            self._nav_dir = (0, 0)
            self._nav_hold = 0.0

        for event in events:
            if event.type == pygame.JOYDEVICEADDED or event.type == pygame.JOYDEVICEREMOVED:
                self.refresh_joysticks()
                if self.joysticks:
                    self.device = "controle"
                    self.joystick_name = self.joysticks[0].get_name()
                else:
                    self.joystick_name = ""
                    if self.device == "controle":
                        self.device = "teclado"
            elif event.type == pygame.KEYDOWN:
                self.device = "teclado"
                glyph = (event.unicode or "").lower()
                # letras e números: os macetes do menu usam os dois (portal1, zerar)
                if len(glyph) == 1 and (glyph.isalpha() or glyph.isdigit()):
                    state.chars += glyph
                if event.unicode and event.unicode.isprintable():
                    state.text += event.unicode
                if event.key == pygame.K_BACKSPACE:
                    state.erase = True
                if event.key in EMOTE_KEYS:
                    state.emote = True
                if event.key in TIP_KEYS:
                    state.tip = True
                if event.key in EXPLAIN_KEYS:
                    state.explain = True
                if event.key in CONFIRM_KEYS:
                    state.confirm = True
                elif event.key in HINT_KEYS:
                    state.hint = True
                elif event.key in LISTEN_KEYS:
                    state.listen = True
                elif event.key in TAB_KEYS:
                    state.tab = TAB_KEYS[event.key]
                elif event.key in PAUSE_KEYS:
                    state.pause = True
                    state.back = True
                elif event.key in FULLSCREEN_KEYS:
                    state.fullscreen = True
                elif event.key in TELEMETRY_KEYS:
                    state.telemetry = True
                elif event.key in COMFORT_KEYS:
                    state.comfort = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.device = "mouse"
                state.click = True
                state.mouse = event.pos
                self.pointer = [float(event.pos[0]), float(event.pos[1])]
            elif event.type == pygame.MOUSEMOTION:
                if event.rel != (0, 0):
                    self.device = "mouse"
                state.mouse = event.pos
                self.pointer = [float(event.pos[0]), float(event.pos[1])]
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                self.device = "controle"
                self._apply_action(state, action_for_controller_button(event.button))
            elif event.type == pygame.JOYBUTTONDOWN:
                self.device = "controle"
                if self.joysticks:
                    self.joystick_name = self.joysticks[0].get_name()
                # Com controle do SDL o mesmo aperto já veio como CONTROLLERBUTTONDOWN.
                if not self.controllers:
                    joy = self._joystick(getattr(event, "instance_id", None))
                    sony = is_sony(joy.get_name()) if joy is not None else False
                    self._apply_action(state, action_for_button(event.button, dpad_buttons(joy), sony))
            elif event.type in {pygame.JOYAXISMOTION, pygame.JOYHATMOTION, getattr(pygame, "CONTROLLERAXISMOTION", -1)}:
                self.device = "controle"

        # Start/pausa ganha de confirmar no mesmo quadro.
        if state.pause:
            state.confirm = False
        state.confirm_held = (state.confirm_held or joy_confirm) and not state.pause
        if self.device != "mouse":
            speed = 640.0
            self.pointer[0] = min(1270.0, max(10.0, self.pointer[0] + state.held_x * speed * dt))
            self.pointer[1] = min(710.0, max(10.0, self.pointer[1] + state.held_y * speed * dt))
        state.pointer = (self.pointer[0], self.pointer[1])
        state.mouse = (int(state.mouse[0] or self.pointer[0]), int(state.mouse[1] or self.pointer[1]))
        state.device = self.device
        state.joystick_name = self.joystick_name
        return state

    def control_caption(self) -> str:
        if self.device == "controle":
            name = self.joystick_name or "controle USB"
            return (f"{name}: direcional move   X confirma   Quadrado corre   "
                    "Triângulo explica   Bola dica   Start pausa")
        if self.device == "mouse":
            return "Mouse aponta   Clique confirma   C explica   V dica   Esc pausa"
        return "Setas movem   Enter confirma   Z corre   X Léo   C explica   V dica   Esc pausa"
