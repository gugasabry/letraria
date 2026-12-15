"""Persistência local, desbloqueio e recuperação de arquivo danificado."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.save_manager import SaveManager


class SaveTests(unittest.TestCase):
    def test_ciclo_de_progresso(self):
        with TemporaryDirectory() as folder:
            save = SaveManager(Path(folder))
            profile = save.create_profile("Ana")
            self.assertTrue(save.unlocked(profile, 1))
            self.assertFalse(save.unlocked(profile, 2))
            save.complete_phase(profile["id"], 1, 3, 1.0)
            save.record_event(profile["id"], {
                "phase_id": 1,
                "skill": "vogais",
                "correct": True,
                "response_time": 2.5,
                "hints": 0,
                "support": 0,
                "mode": "adaptativo",
            })
            loaded = save.profile(profile["id"])
            self.assertTrue(save.unlocked(loaded, 2))
            self.assertEqual(loaded["phases"][1]["stars"], 3)
            self.assertEqual(loaded["skills"]["vogais"]["correct"], 1)
            paths = save.export_summary(profile["id"])
            self.assertTrue(paths["json"].exists())
            self.assertTrue(paths["csv"].exists())
            self.assertNotIn("Ana", paths["json"].read_text(encoding="utf-8"))

    def test_reinicio_nao_apaga_outro_perfil(self):
        with TemporaryDirectory() as folder:
            save = SaveManager(Path(folder))
            demo = save.ensure_demo()
            other = save.create_profile("Visitante")
            save.complete_phase(other["id"], 1, 2, 0.8)
            save.ensure_demo()
            self.assertEqual(save.profile(other["id"])["phases"][1]["stars"], 2)
            self.assertEqual(save.profile(demo["id"])["phases"], {})

    def test_arquivo_danificado_e_recriado(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "progresso.sqlite3"
            path.write_text("isso nao e sqlite", encoding="utf-8")
            save = SaveManager(Path(folder))
            profile = save.create_profile("Novo")
            self.assertEqual(profile["nickname"], "Novo")
            self.assertTrue(any(Path(folder).glob("*.bak-*")))


if __name__ == "__main__":
    unittest.main()
