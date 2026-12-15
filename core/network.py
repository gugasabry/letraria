"""Internet e Wi-Fi: teste de conexão e redes sem fio.

No TV Box (Armbian) o Wi-Fi é controlado pelo NetworkManager (`nmcli`).
No Windows usa `netsh wlan` (para testar no computador de desenvolvimento).
`LETRARIA_FAKE_WIFI=1` simula redes (capturas de tela e testes).
Nada aqui roda na thread do jogo: as cenas chamam via `Job`.
"""

from __future__ import annotations

import logging
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from xml.sax.saxutils import escape

log = logging.getLogger("letraria.rede")

PROBES = (("raw.githubusercontent.com", 443), ("github.com", 443), ("1.1.1.1", 53), ("8.8.8.8", 53))
FAKE_PASSWORD = "letraria123"


# ------------------------------------------------------------------ internet
def network_enabled() -> bool:
    """Desligado nos testes automáticos e com LETRARIA_NO_NETWORK=1."""
    return os.environ.get("LETRARIA_NO_NETWORK") != "1" and os.environ.get("SDL_VIDEODRIVER") != "dummy"


def is_online(timeout: float = 3.0) -> bool:
    if os.environ.get("LETRARIA_NO_NETWORK") == "1":
        return False
    if os.environ.get("LETRARIA_FAKE_WIFI") == "1":
        return _FAKE.connected is not None
    for host, port in PROBES:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


class Job:
    """Executa uma função numa thread; a cena consulta `done`/`result`/`error`."""

    def __init__(self, fn, *args, **kwargs):
        self.done = False
        self.result = None
        self.error: Exception | None = None
        self._thread = threading.Thread(target=self._run, args=(fn, args, kwargs), daemon=True,
                                        name="letraria-rede")
        self._thread.start()

    def _run(self, fn, args, kwargs):
        try:
            self.result = fn(*args, **kwargs)
        except Exception as error:  # noqa: BLE001 - qualquer falha vira mensagem na tela
            log.warning("Tarefa de rede falhou: %s", error)
            self.error = error
        finally:
            self.done = True


class ConnectionMonitor:
    """Estado da internet visto pelo jogo: 'verificando', 'online' ou 'offline'."""

    def __init__(self):
        self.state = "verificando"
        self.checked_at = 0.0
        self._job: Job | None = None

    @property
    def online(self) -> bool:
        return self.state == "online"

    def refresh(self) -> None:
        if self._job and not self._job.done:
            return
        self.state = "verificando"
        self._job = Job(is_online)

    def poll(self) -> None:
        if self._job and self._job.done:
            self.state = "online" if self._job.result else "offline"
            self.checked_at = time.monotonic()
            self._job = None


# ------------------------------------------------------------------ Wi-Fi
@dataclass
class Network:
    ssid: str
    signal: int
    secure: bool
    active: bool = False
    known: bool = False


class WifiError(Exception):
    pass


def _run(args, timeout=25.0) -> subprocess.CompletedProcess:
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(args, capture_output=True, timeout=timeout, **kwargs)


def _decode(raw: bytes) -> str:
    for codec in (("oem", "utf-8") if os.name == "nt" else ("utf-8",)):
        try:
            return raw.decode(codec)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def split_terse(line: str) -> list[str]:
    """Separa a saída `nmcli -t` (dois-pontos escapados com barra)."""
    fields, current, escaped = [], [], False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    fields.append("".join(current))
    return fields


def merge_networks(items: list[Network]) -> list[Network]:
    """Uma entrada por nome (o roteador mais forte), redes ativas e fortes primeiro."""
    best: dict[str, Network] = {}
    for item in items:
        if not item.ssid:
            continue
        old = best.get(item.ssid)
        if old is None or item.signal > old.signal:
            item.active = item.active or bool(old and old.active)
            item.known = item.known or bool(old and old.known)
            best[item.ssid] = item
        else:
            old.active = old.active or item.active
    return sorted(best.values(), key=lambda n: (not n.active, -n.signal, n.ssid.lower()))


class NmcliWifi:
    name = "nmcli"

    def __init__(self):
        self._sudo = False

    @staticmethod
    def detect() -> bool:
        if os.name != "posix" or not shutil.which("nmcli"):
            return False
        try:
            out = _decode(_run(["nmcli", "-t", "-f", "TYPE", "device"], 8).stdout)
        except (OSError, subprocess.SubprocessError):
            return False
        return any(line.strip() == "wifi" for line in out.splitlines())

    def _nmcli(self, *args, timeout=25.0) -> subprocess.CompletedProcess:
        command = ["nmcli", *args]
        result = _run((["sudo", "-n"] if self._sudo else []) + command, timeout)
        err = _decode(result.stderr).lower()
        if result.returncode != 0 and not self._sudo and ("not authorized" in err or "privileges" in err
                                                         or "não autorizado" in err) and shutil.which("sudo"):
            self._sudo = True
            result = _run(["sudo", "-n", *command], timeout)
        return result

    def _known(self) -> set[str]:
        out = _decode(self._nmcli("-t", "-f", "NAME,TYPE", "connection", "show", timeout=10).stdout)
        names = set()
        for line in out.splitlines():
            fields = split_terse(line)
            if len(fields) >= 2 and fields[1] in {"802-11-wireless", "wifi"}:
                names.add(fields[0])
        return names

    def scan(self) -> list[Network]:
        result = self._nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                             "--rescan", "yes", timeout=30)
        if result.returncode != 0:
            raise WifiError(_decode(result.stderr).strip() or "Falha ao procurar redes.")
        known = self._known()
        items = []
        for line in _decode(result.stdout).splitlines():
            fields = split_terse(line)
            if len(fields) < 4:
                continue
            in_use, ssid, signal, security = fields[:4]
            try:
                strength = int(signal or 0)
            except ValueError:
                strength = 0
            items.append(Network(ssid, strength, bool(security.strip() and security.strip() != "--"),
                                 in_use.strip() == "*", ssid in known))
        return merge_networks(items)

    def connect(self, ssid: str, password: str = "") -> str:
        known = ssid in self._known()
        if known and not password:
            result = self._nmcli("connection", "up", "id", ssid, timeout=45)
        else:
            args = ["device", "wifi", "connect", ssid]
            if password:
                args += ["password", password]
            result = self._nmcli(*args, timeout=45)
        if result.returncode == 0:
            return ssid
        message = _decode(result.stderr) + _decode(result.stdout)
        if not known:
            self._nmcli("connection", "delete", "id", ssid, timeout=10)
        raise WifiError(friendly_error(message))


class NetshWifi:
    name = "netsh"

    @staticmethod
    def detect() -> bool:
        if os.name != "nt" or not shutil.which("netsh"):
            return False
        try:
            result = _run(["netsh", "wlan", "show", "interfaces"], 8)
        except (OSError, subprocess.SubprocessError):
            return False
        return result.returncode == 0 and "SSID" in _decode(result.stdout)

    def _current(self) -> str | None:
        out = _decode(_run(["netsh", "wlan", "show", "interfaces"], 8).stdout)
        for line in out.splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "SSID":
                return value.strip() or None
        return None

    def _profiles(self) -> set[str]:
        out = _decode(_run(["netsh", "wlan", "show", "profiles"], 8).stdout)
        names = set()
        for line in out.splitlines():
            if ":" in line and ("Profile" in line or "Perfil" in line):
                names.add(line.split(":", 1)[1].strip())
        return names

    def scan(self) -> list[Network]:
        out = _decode(_run(["netsh", "wlan", "show", "networks", "mode=bssid"], 20).stdout)
        current = self._current()
        known = self._profiles()
        items: list[Network] = []
        entry: Network | None = None
        after_ssid = 0
        for raw in out.splitlines():
            line = raw.strip()
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if key.startswith("SSID") and not key.startswith("BSSID"):
                entry = Network(value, 0, True, value == current, value in known)
                items.append(entry)
                after_ssid = 0
                continue
            if entry is None or not value:
                continue
            after_ssid += 1
            if after_ssid == 2:  # Autenticação (o rótulo muda com o idioma do Windows)
                entry.secure = value.lower() not in {"open", "aberta", "aberto"}
            if value.endswith("%"):
                try:
                    entry.signal = max(entry.signal, int(value.rstrip("%").strip()))
                except ValueError:
                    pass
        return merge_networks(items)

    def connect(self, ssid: str, password: str = "") -> str:
        if password or ssid not in self._profiles():
            profile = _wlan_profile(ssid, password)
            path = os.path.join(tempfile.gettempdir(), "letraria_wifi.xml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(profile)
            try:
                _run(["netsh", "wlan", "add", "profile", f"filename={path}", "user=current"], 15)
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass
        result = _run(["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"], 20)
        if result.returncode != 0:
            raise WifiError(friendly_error(_decode(result.stdout)))
        for _ in range(15):
            time.sleep(1)
            if self._current() == ssid:
                return ssid
        raise WifiError("Não foi possível conectar. Confira a senha.")


def _wlan_profile(ssid: str, password: str) -> str:
    name = escape(ssid)
    if password:
        security = (
            "<authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption>"
            "<useOneX>false</useOneX></authEncryption>"
            f"<sharedKey><keyType>passPhrase</keyType><protected>false</protected>"
            f"<keyMaterial>{escape(password)}</keyMaterial></sharedKey>"
        )
    else:
        security = ("<authEncryption><authentication>open</authentication><encryption>none</encryption>"
                    "<useOneX>false</useOneX></authEncryption>")
    return (
        '<?xml version="1.0"?>'
        '<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">'
        f"<name>{name}</name><SSIDConfig><SSID><name>{name}</name></SSID></SSIDConfig>"
        "<connectionType>ESS</connectionType><connectionMode>auto</connectionMode>"
        f"<MSM><security>{security}</security></MSM></WLANProfile>"
    )


class FakeWifi:
    name = "simulado"

    def __init__(self):
        self.connected: str | None = None

    def scan(self) -> list[Network]:
        time.sleep(0.8)
        nets = [
            Network("IFPB-Picui", 82, True), Network("Escola Municipal", 64, True),
            Network("Biblioteca", 41, False), Network("Casa da Ana", 23, True),
        ]
        for net in nets:
            net.active = net.ssid == self.connected
        return merge_networks(nets)

    def connect(self, ssid: str, password: str = "") -> str:
        time.sleep(1.2)
        secure = ssid != "Biblioteca"
        if secure and password != FAKE_PASSWORD:
            raise WifiError("Senha incorreta. Tente de novo.")
        self.connected = ssid
        return ssid


_FAKE = FakeWifi()


class NoWifi:
    name = "indisponível"

    def scan(self) -> list[Network]:
        raise WifiError("Este aparelho não tem Wi-Fi disponível.")

    def connect(self, ssid: str, password: str = "") -> str:
        raise WifiError("Este aparelho não tem Wi-Fi disponível.")


def friendly_error(message: str) -> str:
    low = (message or "").lower()
    if any(word in low for word in ("secrets were required", "password", "senha", "802-11-wireless-security",
                                    "invalid key", "4-way handshake")):
        return "Senha incorreta. Tente de novo."
    if "no network with ssid" in low or "not found" in low:
        return "Rede não encontrada. Atualize a lista."
    if "not authorized" in low or "privileges" in low or "sudo" in low:
        return "Sem permissão para mudar o Wi-Fi. Rode o instalar_tvbox.sh de novo."
    if "timeout" in low or "timed out" in low:
        return "A rede demorou para responder. Tente de novo."
    return "Não foi possível conectar. Tente de novo."


_BACKEND = None


def wifi():
    """Backend de Wi-Fi do aparelho (detectado uma vez)."""
    global _BACKEND
    if _BACKEND is None:
        if os.environ.get("LETRARIA_FAKE_WIFI") == "1":
            _BACKEND = _FAKE
        elif NmcliWifi.detect():
            _BACKEND = NmcliWifi()
        elif NetshWifi.detect():
            _BACKEND = NetshWifi()
        else:
            _BACKEND = NoWifi()
    return _BACKEND
