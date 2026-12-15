"""Atualização pelo GitHub: compara VERSION e baixa o repositório inteiro.

Fluxo (detalhes em GITHUB.md):
1. lê `VERSION` local e `https://raw.githubusercontent.com/<repo>/<branch>/VERSION`;
2. se a remota for maior, baixa o .zip da branch (codeload.github.com);
3. confere o pacote, grava cada arquivo por cima (só os que mudaram, troca atômica);
4. reinicia o jogo. Progresso do jogador fica fora da pasta e nunca é tocado.
"""

from __future__ import annotations

import logging
import os
import shutil
import stat
import sys
import time
import urllib.request
import zipfile
import zlib
from pathlib import Path

from config import UPDATE_BRANCH, UPDATE_REPO

log = logging.getLogger("letraria.atualizacao")

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = "VERSION"
STAGING = ".update"
# Pastas locais que a atualização nunca sobrescreve.
KEEP = {".venv", "venv", ".git", ".idea", ".update", "__pycache__", "sormany", "sormany2"}
USER_AGENT = "Letraria-Atualizador"
CHUNK = 64 * 1024


class UpdateError(Exception):
    pass


def version_url(repo: str = UPDATE_REPO, branch: str = UPDATE_BRANCH) -> str:
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{VERSION_FILE}"


def archive_url(repo: str = UPDATE_REPO, branch: str = UPDATE_BRANCH) -> str:
    return f"https://codeload.github.com/{repo}/zip/refs/heads/{branch}"


def local_version(root: Path = ROOT) -> str:
    try:
        return (root / VERSION_FILE).read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def parse_version(text: str) -> tuple[int, ...]:
    parts = []
    for piece in (text or "").strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer(remote: str, local: str) -> bool:
    return parse_version(remote) > parse_version(local)


def _open(url: str, timeout: float):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
    return urllib.request.urlopen(request, timeout=timeout)


def fetch_remote_version(timeout: float = 8.0) -> str:
    with _open(f"{version_url()}?t={int(time.time())}", timeout) as response:
        text = response.read(64).decode("utf-8", errors="replace").strip()
    if not text or parse_version(text) == (0, 0, 0):
        raise UpdateError("Arquivo VERSION do GitHub está vazio ou inválido.")
    return text


def check() -> dict:
    """{'local', 'remote', 'newer'} — lança exceção se não houver internet."""
    local = local_version()
    remote = fetch_remote_version()
    return {"local": local, "remote": remote, "newer": is_newer(remote, local)}


def download(dest: Path, progress=None, stop=None, timeout: float = 20.0) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(".part")
    with _open(archive_url(), timeout) as response, open(partial, "wb") as handle:
        total = int(response.headers.get("Content-Length") or 0)
        got = 0
        while True:
            if stop is not None and stop.is_set():
                raise UpdateError("Atualização cancelada.")
            chunk = response.read(CHUNK)
            if not chunk:
                break
            handle.write(chunk)
            got += len(chunk)
            if progress:
                progress("baixando", got, total)
    os.replace(partial, dest)
    return dest


def _same(target: Path, info: zipfile.ZipInfo) -> bool:
    try:
        if target.stat().st_size != info.file_size:
            return False
        crc = 0
        with open(target, "rb") as handle:
            for block in iter(lambda: handle.read(CHUNK), b""):
                crc = zlib.crc32(block, crc)
        return (crc & 0xFFFFFFFF) == info.CRC
    except OSError:
        return False


def _members(archive: zipfile.ZipFile) -> tuple[str, list[tuple[zipfile.ZipInfo, str]]]:
    names = [info for info in archive.infolist() if not info.is_dir()]
    if not names:
        raise UpdateError("O pacote baixado está vazio.")
    top = names[0].filename.split("/", 1)[0]
    files = []
    for info in names:
        if not info.filename.startswith(top + "/"):
            raise UpdateError("Pacote com estrutura inesperada.")
        rel = info.filename[len(top) + 1:]
        parts = Path(rel).parts
        if not rel or ".." in parts or Path(rel).is_absolute():
            continue
        if parts[0] in KEEP or "__pycache__" in parts or rel.endswith(".pyc"):
            continue
        files.append((info, rel))
    wanted = {rel for _, rel in files}
    if "main.py" not in wanted or VERSION_FILE not in wanted:
        raise UpdateError("O pacote não parece ser do Letraria (faltam main.py/VERSION).")
    return top, files


def install(zip_path: Path, root: Path = ROOT, progress=None) -> str:
    """Grava os arquivos novos por cima da instalação. Devolve a versão instalada."""
    try:
        archive = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as error:
        raise UpdateError("O download veio corrompido. Tente de novo.") from error
    with archive:
        bad = archive.testzip()
        if bad:
            raise UpdateError(f"Arquivo corrompido no pacote: {bad}")
        top, files = _members(archive)
        new_version = archive.read(f"{top}/{VERSION_FILE}").decode("utf-8", errors="replace").strip()
        largest = max(info.file_size for info, _ in files)
        if shutil.disk_usage(root).free < largest + 20 * 1024 * 1024:
            raise UpdateError("Pouco espaço livre no aparelho para atualizar.")
        total = len(files)
        for index, (info, rel) in enumerate(files, start=1):
            target = root / rel
            if not _same(target, info):
                target.parent.mkdir(parents=True, exist_ok=True)
                temp = target.with_name(target.name + ".novo")
                with archive.open(info) as source, open(temp, "wb") as handle:
                    shutil.copyfileobj(source, handle, CHUNK)
                os.replace(temp, target)
            if os.name == "posix" and (rel.endswith(".sh") or rel == "main.py"):
                mode = target.stat().st_mode
                target.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            if progress and (index % 25 == 0 or index == total):
                progress("instalando", index, total)
    return new_version


def run_update(progress=None, stop=None) -> str:
    """Baixa e instala a versão do GitHub. Devolve a versão nova."""
    staging = ROOT / STAGING
    zip_path = staging / "letraria.zip"
    try:
        download(zip_path, progress, stop)
        version = install(zip_path, ROOT, progress)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    log.info("Letraria atualizado para %s", version)
    return version


def restart() -> None:
    """Recomeça o processo com o código novo (sem fechar o mixer, que trava no TV Box)."""
    args = [sys.executable, str(ROOT / "main.py"), *sys.argv[1:]]
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:  # noqa: BLE001
        pass
    os.execv(sys.executable, args)
