import tempfile
import unittest
import zipfile
from pathlib import Path

from core import updater
from core.network import Network, friendly_error, merge_networks, split_terse


def _zip(path: Path, files: dict[str, bytes], top="letraria-main") -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(f"{top}/{name}", data)
    return path


class VersaoTest(unittest.TestCase):
    def test_compara_versoes(self):
        self.assertTrue(updater.is_newer("1.0.10", "1.0.9"))
        self.assertTrue(updater.is_newer("v2", "1.9.9"))
        self.assertFalse(updater.is_newer("1.0.0", "1.0.0"))
        self.assertFalse(updater.is_newer("1.0", "1.0.1"))

    def test_versao_local_existe(self):
        self.assertNotEqual(updater.parse_version(updater.local_version()), (0, 0, 0))


class InstalacaoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="letraria_upd_"))
        self.root = self.tmp / "jogo"
        self.root.mkdir()
        (self.root / "main.py").write_text("velho", encoding="utf-8")
        (self.root / ".venv").mkdir()
        (self.root / ".venv" / "x.txt").write_text("local", encoding="utf-8")

    def test_instala_por_cima_e_preserva_pastas_locais(self):
        pacote = _zip(self.tmp / "p.zip", {
            "main.py": b"novo",
            "VERSION": b"2.0.0\n",
            "voice/a.mp3": b"mp3",
            ".venv/x.txt": b"nao pode",
            "core/__pycache__/m.pyc": b"lixo",
        })
        versao = updater.install(pacote, self.root)
        self.assertEqual(versao, "2.0.0")
        self.assertEqual((self.root / "main.py").read_text(encoding="utf-8"), "novo")
        self.assertEqual((self.root / "voice" / "a.mp3").read_bytes(), b"mp3")
        self.assertEqual((self.root / ".venv" / "x.txt").read_text(encoding="utf-8"), "local")
        self.assertFalse((self.root / "core" / "__pycache__").exists())
        self.assertFalse(list(self.root.rglob("*.novo")))

    def test_recusa_pacote_estranho(self):
        pacote = _zip(self.tmp / "p.zip", {"README.md": b"oi"})
        with self.assertRaises(updater.UpdateError):
            updater.install(pacote, self.root)
        self.assertEqual((self.root / "main.py").read_text(encoding="utf-8"), "velho")

    def test_recusa_zip_corrompido(self):
        ruim = self.tmp / "ruim.zip"
        ruim.write_bytes(b"isto nao e zip")
        with self.assertRaises(updater.UpdateError):
            updater.install(ruim, self.root)


class WifiTest(unittest.TestCase):
    def test_saida_nmcli_com_dois_pontos(self):
        self.assertEqual(split_terse(r"*:Casa\:2G:80:WPA2"), ["*", "Casa:2G", "80", "WPA2"])

    def test_redes_repetidas_ficam_com_o_sinal_mais_forte(self):
        nets = merge_networks([
            Network("Escola", 30, True), Network("Escola", 70, True), Network("", 90, False),
            Network("Casa", 50, True, active=True),
        ])
        self.assertEqual([n.ssid for n in nets], ["Casa", "Escola"])
        self.assertEqual(nets[1].signal, 70)

    def test_mensagens_amigaveis(self):
        self.assertIn("Senha", friendly_error("Error: Secrets were required, but not provided."))
        self.assertIn("não encontrada", friendly_error("Error: No network with SSID 'x' found."))


if __name__ == "__main__":
    unittest.main()
