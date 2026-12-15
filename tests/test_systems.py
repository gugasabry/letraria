"""Áudio pode falhar sem encerrar o jogo. Entrada funciona sem controle."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.audio_engine import AudioEngine
from core.input_manager import PS3_DPAD_BUTTONS, RUN_KEYS, InputManager, InputState, action_for_button, is_sony


class MusicTests(unittest.TestCase):
    def test_cada_fase_tem_musica_propria(self):
        import numpy as np

        from core.audio_engine import SR, THEME_VOICES, THEMES, compose_track

        kinds = [
            "portal", "river", "trail", "atelier", "bridge",
            "forge", "clearing", "station", "market", "castle",
        ]
        for kind in kinds:
            self.assertIn(kind, THEMES)
        voices = {THEME_VOICES[kind] for kind in kinds}
        self.assertGreaterEqual(len(voices), 5)
        tracks = {kind: compose_track(kind, 0) for kind in kinds}
        self.assertEqual(len({track.tobytes() for track in tracks.values()}), len(kinds))
        self.assertNotEqual(compose_track("portal", 0).tobytes(), compose_track("portal", 1).tobytes())
        self.assertNotEqual(compose_track("portal", 1).tobytes(), compose_track("portal", 2).tobytes())
        for kind, track in tracks.items():
            self.assertGreater(len(track) / SR, 30, kind)

        def spectrum(samples):
            clip = samples[: SR * 8]
            spec = np.abs(np.fft.rfft(clip * np.hanning(len(clip))))
            spec = spec / (float(spec.sum()) + 1e-9)
            return spec

        def cosine(left, right):
            size = min(len(left), len(right))
            a = left[:size]
            b = right[:size]
            return float(np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9))

        specs = {kind: spectrum(track) for kind, track in tracks.items()}
        unlike = (
            ("portal", "forge"),
            ("river", "castle"),
            ("station", "atelier"),
            ("market", "clearing"),
            ("bridge", "trail"),
        )
        for left, right in unlike:
            self.assertLess(cosine(specs[left], specs[right]), 0.93, f"{left} parece {right}")


class AudioTests(unittest.TestCase):
    def test_falha_de_audio_nao_interrompe(self):
        if pygame.mixer.get_init():
            pygame.mixer.quit()

        def broken(*_args, **_kwargs):
            raise RuntimeError("dispositivo ausente")

        engine = AudioEngine()
        self.assertFalse(engine.initialize(broken))
        engine.play_music("vale")
        engine.play_sfx("correct", streak=2)
        engine.speak("olá")
        engine.apply_settings(0.2, 0.2, 0.2, False)
        self.assertFalse(engine.available)
        self.assertIn("ausente", engine.last_error)

    def test_shutdown_encerra_o_mixer(self):
        engine = AudioEngine()
        engine.initialize()
        engine.shutdown()
        self.assertFalse(engine.available)
        self.assertTrue(engine._closed)
        engine.shutdown()


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not pygame.get_init():
            pygame.init()

    def test_sem_joystick(self):
        manager = InputManager()
        manager.joysticks = []
        state = manager.poll([], 0.016)
        self.assertIn(state.device, {"teclado", "mouse", "controle"})
        self.assertFalse(state.confirm)
        self.assertIn("Enter", manager.control_caption())

    def test_mapeamento_usb_do_controle(self):
        # clone genérico: 0=Triângulo, 1=Bola, 2=X
        self.assertEqual(action_for_button(0), "explain")
        self.assertEqual(action_for_button(2), "confirm")
        self.assertEqual(action_for_button(1), "tip")
        # Sony: 0=X, 1=Bola, 2=Triângulo
        self.assertEqual(action_for_button(0, sony=True), "confirm")
        self.assertEqual(action_for_button(1, sony=True), "tip")
        self.assertEqual(action_for_button(2, sony=True), "explain")
        self.assertTrue(is_sony("Sony PLAYSTATION(R)3 Controller"))
        self.assertFalse(is_sony("USB Gamepad"))
        self.assertEqual(action_for_button(6), "back")
        # Quadrado (3 nos controles PlayStation USB) só corre: não confirma nem pede dica
        self.assertIsNone(action_for_button(3))
        self.assertIsNone(action_for_button(3, sony=True))
        self.assertEqual(action_for_button(5), "hint")
        self.assertEqual(action_for_button(4), "listen")
        self.assertEqual(action_for_button(7), "pause")
        self.assertEqual(action_for_button(9), "pause")
        self.assertEqual(action_for_button(11), "up")
        self.assertEqual(action_for_button(12), "down")
        self.assertEqual(action_for_button(13), "left")
        self.assertEqual(action_for_button(14), "right")
        self.assertIsNone(action_for_button(20))
        # PS3 no Linux: direcional nos botões 13–16 (o 13 é para cima, não esquerda)
        self.assertEqual(action_for_button(13, PS3_DPAD_BUTTONS), "up")
        self.assertEqual(action_for_button(14, PS3_DPAD_BUTTONS), "down")
        self.assertEqual(action_for_button(15, PS3_DPAD_BUTTONS), "left")
        self.assertEqual(action_for_button(16, PS3_DPAD_BUTTONS), "right")
        state = InputState()
        self.assertFalse(state.listen)
        manager = InputManager()
        manager._apply_action(state, "tip")
        self.assertTrue(state.tip and state.back)
        self.assertFalse(state.hint)
        manager.device = "controle"
        manager.joystick_name = "USB Gamepad"
        self.assertIn("X confirma", manager.control_caption())
        self.assertIn("Quadrado corre", manager.control_caption())
        self.assertIn("Start pausa", manager.control_caption())
        self.assertIn("Triângulo explica", manager.control_caption())
        self.assertIn("Bola dica", manager.control_caption())

    def test_teclas_dentro_da_fase(self):
        import pygame

        manager = InputManager()
        manager.joysticks = []
        manager.controllers = []
        keys = {pygame.K_x: "emote", pygame.K_c: "explain", pygame.K_v: "tip"}
        for key, flag in keys.items():
            state = manager.poll([pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0)], 0.016)
            self.assertTrue(getattr(state, flag), flag)
            self.assertFalse(state.confirm)
        self.assertIn(pygame.K_z, RUN_KEYS)

    def test_quadrado_segurado_corre_e_cima_funciona_junto(self):
        class FakePS3:
            pressed = {3, 13}

            def get_numaxes(self):
                return 2

            def get_axis(self, index):
                return 0.0

            def get_numhats(self):
                return 0

            def get_numbuttons(self):
                return 17

            def get_button(self, index):
                return index in self.pressed

            def get_name(self):
                return "Sony PLAYSTATION(R)3 Controller"

        manager = InputManager()
        manager.controllers = []
        manager.joysticks = [FakePS3()]
        state = manager.poll([], 0.016)
        self.assertTrue(state.run)
        self.assertLess(state.held_y, 0)
        self.assertEqual(state.held_x, 0)
        self.assertFalse(state.confirm_held)


if __name__ == "__main__":
    unittest.main()
