"""Saída forçada. Na TV Box o SDL/ALSA trava em mixer.quit() e o SIGTERM não chega."""

from __future__ import annotations

import os
import signal
import subprocess

_armed = False
_exit_hook = None


def _in_tests() -> bool:
    return os.environ.get("SDL_VIDEODRIVER") == "dummy"


def set_exit_hook(callback) -> None:
    """Rodado uma vez antes do kill (ex.: gravar tempo jogado)."""
    global _exit_hook
    _exit_hook = callback


def _run_exit_hook() -> None:
    global _exit_hook
    hook = _exit_hook
    _exit_hook = None
    if not hook:
        return
    try:
        hook()
    except Exception:
        pass


def arm_watchdog(delay_sec: float = 0.2) -> None:
    """Processo irmão: mata o jogo mesmo se o Python estiver preso no C/ALSA."""
    global _armed
    if _armed or _in_tests():
        return
    _armed = True
    if os.name != "posix":
        return
    pid = os.getpid()
    script = (
        f"sleep {delay_sec}; "
        f"kill -9 {pid} >/dev/null 2>&1; "
        "pkill -9 -f 'python3 .*main.py' >/dev/null 2>&1 || true"
    )
    try:
        subprocess.Popen(
            ["sh", "-c", script],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except Exception:
        pass


def force_kill(code: int = 0) -> None:
    """Não chama pygame.quit nem mixer.quit: esses ioctl travam a TV Box."""
    _run_exit_hook()
    if _in_tests():
        return
    arm_watchdog(0.15)
    if os.name == "posix":
        try:
            os.kill(os.getpid(), signal.SIGKILL)
        except Exception:
            pass
    os._exit(code)


def install_crash_exit() -> None:
    if _in_tests() or os.name != "posix":
        return

    def _boom(_signum, _frame):
        force_kill(0)

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        try:
            signal.signal(sig, _boom)
        except Exception:
            pass
