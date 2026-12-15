"""Fluxo do jogo: história, dificuldades, estrelas, mundos e mecânicas."""

from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from core.app import GameApp
from core.input_manager import InputState
from data.worlds import SLOTS, phase_id


class FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._data = TemporaryDirectory()
        cls._previous = os.environ.get("LETRARIA_DATA_DIR")
        os.environ["LETRARIA_DATA_DIR"] = cls._data.name
        cls.app = GameApp()
        cls.app.settings["narration"] = False
        cls.app.audio.narration = False

    @classmethod
    def tearDownClass(cls):
        cls.app.audio.shutdown()
        if cls._previous is None:
            os.environ.pop("LETRARIA_DATA_DIR", None)
        else:
            os.environ["LETRARIA_DATA_DIR"] = cls._previous
        cls._data.cleanup()

    def setUp(self):
        self.app.new_profile("facil")
        self.app.settings["narration"] = False

    # ----- utilidades
    def step(self, inp=None, frames=1, dt=0.05):
        for _ in range(frames):
            self.app.input_state = inp or InputState()
            self.app.scene.update(dt, self.app.input_state)

    def finish_story(self, limit=400):
        start = self.app.scene
        for _ in range(limit):
            if self.app.scene_name not in ("story", "portal"):
                return
            self.step(InputState(confirm=True))
            self.step(frames=3)
            if self.app.scene_name == "portal":
                self.app.scene.time = self.app.scene.LENGTH
        self.fail(f"história presa em {self.app.scene_name} (início {start})")

    def win(self, pid, misses=0):
        self.app.goto("phase", phase_id=pid)
        phase = self.app.scene
        for _ in range(misses):
            phase.miss()
        guard = 0
        while not phase.victory and guard < 20:
            phase.debug_solve()
            self.step()
            guard += 1
        self.assertTrue(phase.victory)
        return phase

    def clear_world(self, world, misses=0):
        for slot in range(1, SLOTS + 1):
            self.win(phase_id(world, slot), misses)
        self.app.show_results(self.app.scene._payload())
        self.app.after_results()

    # ----- história e menus
    def test_nova_aventura_escolhe_dificuldade_e_abre_o_prologo(self):
        self.app.goto("title")
        scene = self.app.scene
        keys = [key for key, _label in scene.menu.options]
        self.assertNotIn("nova", keys)
        scene.menu.index = keys.index("jogar")
        self.step(InputState(confirm=True))
        self.assertTrue(scene.choosing)
        self.assertEqual(scene.level, 0)
        self.step(InputState(down=True))
        self.step(InputState(confirm=True))
        self.assertEqual(self.app.scene_name, "story")
        self.assertEqual(self.app.difficulty, "intermediario")
        self.finish_story()
        self.assertEqual(self.app.scene_name, "map")
        self.assertTrue(self.app.story_state()["seen_prologue"])

    def test_jogar_com_perfil_antigo_mantem_o_progresso(self):
        self.win(1)
        old = self.app.profile["id"]
        self.app.goto("title")
        scene = self.app.scene
        keys = [key for key, _label in scene.menu.options]
        scene.menu.index = keys.index("jogar")
        self.step(InputState(confirm=True))
        self.assertTrue(scene.choosing_play)
        self.assertEqual(scene.play_index, 0)  # Continuar aventura
        self.step(InputState(confirm=True))
        self.assertEqual(self.app.profile["id"], old)
        self.assertTrue(self.app.save.unlocked(self.app.profile, 2))
        self.assertIn(self.app.scene_name, {"map", "story"})

    def test_prologo_avanca_sem_escolha(self):
        self.app.play_prologue()
        scene = self.app.scene
        self.assertFalse(any(panel.get("choices") for panel in scene.panels))
        scene._show(0)
        scene.visible = scene.total
        before = scene.index
        # Avanço só com botão — não é automático.
        self.step(InputState(confirm=True))
        self.assertEqual(scene.index, before + 1)

    def test_voltar_pula_a_historia(self):
        self.app.play_prologue()
        self.step(InputState(back=True))
        self.assertEqual(self.app.scene_name, "map")

    # ----- dificuldades
    def test_dicas_por_dificuldade(self):
        self.app.set_difficulty("facil")
        phase = self.win_ready(1)
        self.assertFalse(phase.show_answer_hint())
        phase.miss()
        self.assertTrue(phase.show_answer_hint())

        self.app.set_difficulty("intermediario")
        phase = self.win_ready(1)
        phase.miss()
        self.assertFalse(phase.show_answer_hint())
        phase.miss()
        self.assertTrue(phase.show_answer_hint())
        phase.give_hint()
        phase.give_hint()
        self.assertEqual(phase.hints, 1)

        self.app.set_difficulty("dificil")
        phase = self.win_ready(1)
        for _ in range(4):
            phase.miss()
        phase.give_hint()
        self.assertFalse(phase.show_answer_hint())
        self.assertEqual(phase.hints, 0)
        self.assertNotIn("ajuda", [key for key, _label in phase.pause_menu.options])

    def test_facil_erro_repetido_nunca_vira_acerto(self):
        """Fase 3 (trilha): no fácil, errar de novo só repete a dica, nunca escolhe a certa sozinho."""
        self.app.set_difficulty("facil")
        self.app.adaptive.support = 4
        phase = self.win_ready(3)
        phase.arm = 0
        wrong = next(index for index, card in enumerate(phase.mechanic.cards) if card["id"] != phase.challenge["answer"])
        for attempt in range(5):
            phase.mechanic.picker.focus = wrong
            self.step(InputState(confirm=True))
            self.step(frames=12)
            with self.subTest(attempt=attempt):
                self.assertEqual(phase.round_misses, attempt + 1)
                self.assertEqual(phase.correct, 0)
                self.assertEqual(phase.celebrate, 0)
                self.assertEqual(phase.index, 0)
                self.assertTrue(phase.show_answer_hint())

    def win_ready(self, pid):
        self.app.goto("phase", phase_id=pid)
        return self.app.scene

    def test_estrelas_por_erros(self):
        self.app.set_difficulty("facil")
        self.assertEqual(self.win(1, misses=1).stars(), 3)
        self.assertEqual(self.win(1, misses=3).stars(), 2)
        self.app.set_difficulty("dificil")
        self.assertEqual(self.win(1, misses=1).stars(), 2)
        self.assertEqual(self.win(1, misses=4).stars(), 1)

    # ----- mundos
    def test_fases_e_mundos_bloqueados(self):
        save, profile = self.app.save, self.app.profile
        self.assertTrue(save.unlocked(profile, 1))
        self.assertFalse(save.unlocked(profile, 2))
        self.assertFalse(save.world_unlocked(profile, 2))
        self.win(1)
        self.assertTrue(save.unlocked(self.app.profile, 2))

    def test_mundo_abaixo_da_meta_pede_para_jogar_de_novo(self):
        self.app.set_difficulty("facil")
        self.clear_world(1, misses=3)
        self.assertEqual(self.app.scene_name, "map")
        self.assertFalse(self.app.save.world_cleared(self.app.profile, 1))
        self.assertFalse(self.app.save.world_unlocked(self.app.profile, 2))
        self.assertEqual(self.app.scene.notice, self.app.ui_line("replay_world"))

    def test_mundo_na_meta_abre_transicao_e_proximo_mundo(self):
        self.app.set_difficulty("facil")
        self.clear_world(1)
        self.assertEqual(self.app.scene_name, "story")
        self.assertIn(1, self.app.story_state()["cleared"])
        self.finish_story()
        self.assertEqual(self.app.scene_name, "map")
        self.assertEqual(self.app.scene.world, 2)
        self.assertTrue(self.app.save.world_unlocked(self.app.profile, 2))
        self.assertIn(1, self.app.story_state()["transitions_seen"])
        self.assertIn(2, self.app.story_state()["arrivals_seen"])

    def test_mapa_nao_anda_para_fase_trancada(self):
        self.app.goto("map", world=1)
        scene = self.app.scene
        self.assertEqual(scene.index, 0)
        scene._move_to(1)
        self.assertEqual(scene.index, 0)
        self.assertTrue(scene.notice_time > 0)

    def test_mapa_segue_as_direcoes_de_cada_fase(self):
        from scenes.overworld_scene import NODE_ARC

        for slot in range(1, SLOTS + 1):
            self.win(phase_id(1, slot))
        self.app.goto("map", world=1)
        scene = self.app.scene
        scene.index, scene.dist = 0, NODE_ARC[0]

        def press(direction):
            self.step(InputState(**{direction: True}))
            for _ in range(120):
                if not scene._walking():
                    break
                self.step()
            return scene.index + 1

        route = [("left", 1), ("up", 1), ("right", 2), ("left", 1), ("right", 2), ("right", 3), ("right", 4),
                 ("right", 5), ("right", 6), ("right", 6), ("up", 7), ("down", 6), ("up", 7), ("left", 8),
                 ("left", 9), ("left", 10), ("left", 10), ("up", 10), ("right", 9), ("right", 8), ("right", 7),
                 ("right", 6), ("left", 5), ("right", 6), ("down", 5), ("left", 4)]
        for direction, expected in route:
            with self.subTest(direction=direction, expected=expected):
                self.assertEqual(press(direction), expected)

    def test_mapa_leo_anda_pela_trilha_e_vira_para_o_lado_que_anda(self):
        import pygame

        from scenes.overworld_scene import NODE_ARC

        self.win(phase_id(1, 1))
        self.app.goto("map", world=1)
        scene = self.app.scene
        scene.index, scene.dist = 0, NODE_ARC[0]
        canvas = pygame.Surface((1280, 720))
        self.step(InputState(right=True))
        start = scene.hero[0]
        xs = []
        for _ in range(40):
            self.step(dt=1 / 30)
            self.app.tick += 1 / 30
            scene.draw(canvas)
            xs.append(scene.hero[0])
        self.assertEqual(scene.index, 1)
        self.assertGreater(len(set(round(x) for x in xs)), 10, "o Léo deve andar aos poucos, não teleportar")
        self.assertTrue(all(b >= a - 0.01 for a, b in zip([start] + xs, xs)))
        self.assertEqual(scene.rig.facing, 1)
        self.step(InputState(left=True))
        for _ in range(40):
            self.step(dt=1 / 30)
            self.app.tick += 1 / 30
            scene.draw(canvas)
        self.assertEqual(scene.index, 0)
        self.assertEqual(scene.rig.facing, -1)

    def test_fase_livre_quadrado_corre_e_x_faz_gracinha(self):
        import pygame

        canvas = pygame.Surface((1280, 720))

        def walk(run):
            self.app.goto("phase", phase_id=phase_id(1, 1))
            phase = self.app.scene
            mechanic = phase.mechanic
            start = mechanic.motion.x
            for _ in range(12):
                self.step(InputState(held_x=1.0, run=run), dt=1 / 30)
            return mechanic.motion.x - start

        self.assertGreater(walk(True), walk(False) * 1.3)
        self.app.goto("phase", phase_id=phase_id(1, 1))
        phase = self.app.scene
        self.step(InputState(emote=True))
        self.assertIsNotNone(phase.mechanic.rig.emote_name)
        phase.mechanic.rig.emote_name = None
        phase.mechanic.rig.shift = 0.0
        self.assertEqual(phase.mechanic.rig.emote("cambalhota"), "cambalhota")
        x = phase.mechanic.motion.x
        drawn = []
        for _ in range(4):
            self.step(InputState(held_x=1.0), dt=1 / 30)
            self.app.tick += 1 / 30
            phase.draw(canvas)
        self.assertAlmostEqual(phase.mechanic.motion.x, x, delta=1.0, msg="no ar o Léo não anda")
        for _ in range(40):
            self.step(dt=1 / 30)
            self.app.tick += 1 / 30
            phase.draw(canvas)
            rig = phase.mechanic.rig
            drawn.append(rig.x + rig._pose(1.0)[6])
        self.assertIsNone(phase.mechanic.rig.emote_name)
        side = 1 if drawn[-1] >= drawn[0] else -1
        for before, after in zip(drawn, drawn[1:]):
            self.assertGreaterEqual((after - before) * side, -1.0, "nenhum quadro do Léo volta para trás")
        self.assertGreater(phase.mechanic.motion.x, x + 40, "a cambalhota leva o Léo para a frente")

    def test_tracado_estrelas_dentro_da_letra_e_varinha_completa(self):
        import math

        for world in (1, 2, 3, 4):
            self.app.goto("phase", phase_id=phase_id(world, 4))
            phase = self.app.scene
            self.step(frames=12)
            mechanic = phase.mechanic
            self.assertEqual(phase.challenge["kind"], "trace")
            for path, cum, marks in mechanic.paths:
                for mark in marks:
                    x, y = mechanic._at(path, cum, mark)
                    local = (int(x) - mechanic.board.x, int(y) - mechanic.board.y)
                    self.assertGreater(mechanic.guide.get_at(local).a, 0, f"estrela fora da letra {phase.challenge['answer']}")
                gaps = [b - a for a, b in zip(marks, marks[1:])]
                if gaps:
                    self.assertLess(max(gaps), 60, "estrelas próximas umas das outras")
            # o controle leva a varinha de estrela em estrela até o fim
            for _ in range(2000):
                if phase.correct:
                    break
                path, cum, marks = mechanic.paths[mechanic.stroke]
                tx, ty = mechanic._at(path, cum, marks[mechanic.step + 1])
                dx, dy = tx - mechanic.cursor[0], ty - mechanic.cursor[1]
                size = math.hypot(dx, dy) or 1
                self.step(InputState(held_x=dx / size, held_y=dy / size), dt=1 / 60)
            self.assertEqual(phase.correct, 1, f"mundo {world}")

    def test_escada_aceita_so_palavras_que_existem(self):
        from scenes.phases.mechanics import LETTERS

        self.app.goto("phase", phase_id=phase_id(5, 4))
        phase = self.app.scene
        self.step(frames=12)
        mechanic = phase.mechanic
        self.assertEqual(phase.challenge["kind"], "ladder")

        def change(index, letter):
            while mechanic.focus != index:
                self.step(InputState(right=True))
            self.step(frames=20)
            self.step(InputState(confirm=True))
            self.step(frames=8)
            self.assertIsNotNone(mechanic.wheel, "a roleta abre quando o Léo chega na letra")
            mechanic.pick = LETTERS.index(letter)
            self.step(InputState(confirm=True))

        change(0, "X")
        self.assertEqual(phase.round_misses, 1, "XAPA, XOLA... não existem")
        self.assertEqual(mechanic.word, phase.challenge["source"])
        hints = phase.hints
        self.step(InputState(tip=True, back=True))
        self.assertIsNone(mechanic.wheel, "com a roleta aberta, a Bola só fecha")
        self.assertEqual(phase.hints, hints)
        # botão Desfazer depois da última letra
        first = phase.challenge["path"][1]
        index = next(i for i, (a, b) in enumerate(zip(mechanic.word, first)) if a != b)
        change(index, first[index])
        self.assertEqual(mechanic.word, first)
        while mechanic.focus != len(mechanic.word):
            self.step(InputState(right=True))
        self.step(frames=10)
        self.step(InputState(confirm=True))
        self.assertEqual(mechanic.word, phase.challenge["source"])
        self.assertIsNone(mechanic.wheel)
        for before, after in zip(phase.challenge["path"], phase.challenge["path"][1:]):
            index = next(i for i, (a, b) in enumerate(zip(before, after)) if a != b)
            change(index, after[index])
            if after != phase.challenge["target"]:
                self.assertEqual(mechanic.word, after)
        self.assertEqual(phase.correct, 1)

    def test_mapa_troca_de_mundo_so_se_aberto(self):
        self.app.goto("map", world=1)
        self.step(InputState(tab=1))
        self.assertEqual(self.app.scene.world, 1)
        self.app.mark_story("cleared", 1)
        self.app.goto("map", world=1)
        self.step(InputState(tab=1))
        self.assertEqual(self.app.scene.world, 2)

    # ----- mecânicas e pausa
    def test_todas_as_fases_terminam(self):
        for world in range(1, 6):
            for slot in range(1, SLOTS + 1):
                with self.subTest(world=world, slot=slot):
                    self.win(phase_id(world, slot))

    def test_pausa_e_retorno_ao_mapa(self):
        phase = self.win_ready(4)
        self.step(InputState(pause=True))
        self.assertTrue(phase.paused)
        self.step(InputState(back=True))
        self.assertFalse(phase.paused)
        self.step(InputState(pause=True))
        keys = [key for key, _label in phase.pause_menu.options]
        phase.pause_menu.index = keys.index("sair")
        self.step(InputState(confirm=True))
        self.assertEqual(self.app.scene_name, "map")

    def test_portais_desenham_e_comandos_do_menu(self):
        import pygame

        canvas = pygame.Surface((1280, 720))
        for origin in range(1, 5):
            with self.subTest(origin=origin):
                self.app.goto("title")
                self.app.scene.time = 5
                # passa pelo teclado de verdade: o número precisa chegar em chars
                for char in f"portal{origin}":
                    event = pygame.event.Event(pygame.KEYDOWN, key=ord(char), mod=0, unicode=char, scancode=0)
                    self.step(self.app.input.poll([event], 0.05))
                self.step(frames=12)
                self.assertEqual(self.app.scene_name, "portal")
                portal = self.app.scene
                self.assertEqual((portal.origin, portal.target), (origin, origin + 1))
                while self.app.scene is portal and portal.time < portal.LENGTH - 0.1:
                    self.step(dt=1 / 10)
                    portal.draw(canvas)
                self.step(InputState(confirm=True))
                self.assertEqual(self.app.scene_name, "title")

    def test_voltar_ao_mapa_deixa_o_leo_na_fase_jogada(self):
        for slot in range(1, 5):
            self.win(phase_id(1, slot))
        self.app.goto("map", world=1)
        self.assertEqual(self.app.scene.index, 4, "sem origem: primeira fase pendente")
        phase = self.win_ready(phase_id(1, 2))
        self.step(InputState(pause=True))
        keys = [key for key, _label in phase.pause_menu.options]
        phase.pause_menu.index = keys.index("sair")
        self.step(InputState(confirm=True))
        self.assertEqual(self.app.scene_name, "map")
        self.assertEqual(self.app.scene.index, 1)

    def test_triangulo_explica_e_bola_da_dica(self):
        spoken = []
        original = self.app.speak
        self.app.speak = lambda line, *args, **kwargs: spoken.append(line)
        try:
            phase = self.win_ready(phase_id(3, 6))
            self.step(frames=12)
            spoken.clear()
            self.step(InputState(explain=True))
            self.assertTrue(spoken and "Oficina do Iglu" in spoken[-1])
            self.assertIn("consoante com uma vogal", spoken[-1])
            hints = phase.hints
            self.step(InputState(tip=True, back=True))
            self.assertEqual(phase.hints, hints + 1)
            self.assertFalse(phase.paused)
        finally:
            self.app.speak = original

    def test_oficina_mostra_tracinhos(self):
        import pygame

        canvas = pygame.Surface((1280, 720))
        shown = []
        from scenes.phases import mechanics

        original = mechanics.text
        mechanics.text = lambda surface, fonts, value, *args, **kwargs: shown.append(value) or original(
            surface, fonts, value, *args, **kwargs)
        try:
            for world in range(1, 6):
                phase = self.win_ready(phase_id(world, 6))
                self.step(frames=3)
                shown.clear()
                phase.draw(canvas)
                self.assertFalse(any(value == "?" or "?" in str(value)[:3] for value in shown))
                self.assertTrue(any(str(value).startswith("_") for value in shown), f"mundo {world}")
        finally:
            mechanics.text = original

    def test_navegacao_de_cenas(self):
        for name in ("title", "settings", "progress", "map", "ranking"):
            if name == "ranking":
                self.app.goto(name, enter=False)
            else:
                self.app.goto(name)
            self.assertEqual(self.app.scene_name, name)
            self.step()
            self.app.scene.draw(self.app.screen)


if __name__ == "__main__":
    unittest.main()
