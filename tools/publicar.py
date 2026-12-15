"""Publica o Letraria no GitHub e aumenta o arquivo VERSION.

O TV Box só baixa uma atualização quando o VERSION do GitHub é maior que o
instalado. A comparação é a de core/updater.py (1.0.10 é maior que 1.0.9).
Este script grava o número novo, commita na branch main e envia.

Primeira vez (não muda o 1.0.0):

    publicar.bat --primeira

Depois, uma destas:

    publicar.bat --correcao "o que foi corrigido"
    publicar.bat --conteudo "o que entrou de novo"
    publicar.bat --grande "a mudança grande"
    publicar.bat --versao 1.2.0 "o que mudou"

--simular mostra o plano e não grava, não commita e não envia.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import updater

ORIGIN = "https://github.com/gugasabry/letraria.git"
BRANCH = "main"
LIMIT = 100 * 1024 * 1024
WARN = 50 * 1024 * 1024
SECRET_NAMES = {".env", "credentials.json", "id_rsa", "id_ed25519"}


def bump_version(current: str, kind: str) -> str:
    """Avança o número do jeito descrito em GITHUB.md."""
    major, minor, patch = updater.parse_version(current)[:3]
    if kind == "correcao":
        patch += 1
    elif kind == "conteudo":
        minor += 1
        patch = 0
    elif kind == "grande":
        major += 1
        minor = 0
        patch = 0
    else:
        raise ValueError(kind)
    return f"{major}.{minor}.{patch}"


def commit_message(version: str, note: str, first: bool) -> str:
    if first:
        return f"Letraria {version}"
    return f"Versão {version}: {note.strip()}"


def find_git() -> str | None:
    found = shutil.which("git")
    if found:
        return found
    candidates = [
        Path(r"C:\Program Files\Git\cmd\git.exe"),
        Path(r"C:\Program Files\Git\bin\git.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Git" / "cmd" / "git.exe",
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    return None


def _run(git: str, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [git, *args],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(detail or f"git {' '.join(args)} falhou")
    return result


def _identity(git: str) -> tuple[str, str]:
    name = _run(git, ["config", "--get", "user.name"], check=False).stdout.strip()
    email = _run(git, ["config", "--get", "user.email"], check=False).stdout.strip()
    return name, email


def _github_accounts(git: str) -> str:
    result = _run(git, ["credential-manager", "github", "list"], check=False)
    return (result.stdout or "").strip()


def ensure_login(git: str) -> int:
    """Abre o navegador para o GitHub. A senha da conta não entra no comando."""
    accounts = _github_accounts(git)
    if accounts:
        print("Conta do GitHub já salva neste computador:")
        print(accounts)
        return 0
    print("O GitHub não aceita a senha da conta digitada no terminal.")
    print("Vai abrir o navegador. Entre com o e-mail da conta e autorize o Git Credential Manager.")
    print("A senha fica só na página do GitHub. O Windows guarda o acesso para a próxima vez.")
    completed = subprocess.run([git, "credential-manager", "github", "login", "--browser"], cwd=ROOT)
    if completed.returncode != 0:
        print("O login não terminou. Rode de novo: publicar.bat --entrar")
        return completed.returncode or 1
    print("Login do GitHub concluído.")
    return 0


def entrar() -> int:
    git = find_git()
    if git is None:
        print("Não encontrei o Git instalado.")
        print("Instale com: winget install --id Git.Git -e")
        print("Feche e abra o terminal, e rode este comando de novo.")
        return 1
    name, email = _identity(git)
    if not name or not email:
        print("O Git ainda não sabe quem está publicando. Rode estas duas linhas uma vez e tente de novo:")
        print('  git config --global user.name "gugasabry"')
        print('  git config --global user.email "guga_sabry@hotmail.com"')
        return 1
    print(f"Publicando como {name} <{email}>.")
    return ensure_login(git)


def _has_commit(git: str) -> bool:
    return _run(git, ["rev-parse", "--verify", "HEAD"], check=False).returncode == 0


def _tracked_files(git: str) -> list[Path]:
    listed = _run(git, ["ls-files", "-z", "--exclude-standard"])
    others = _run(git, ["ls-files", "-z", "-o", "--exclude-standard"])
    names = [piece for piece in (listed.stdout + others.stdout).split("\0") if piece]
    return [ROOT / name for name in names]


def _lfs_declared() -> bool:
    path = ROOT / ".gitattributes"
    if not path.is_file():
        return False
    return "filter=lfs" in path.read_text(encoding="utf-8", errors="replace")


def _sync_pyproject(version: str) -> None:
    path = ROOT / "pyproject.toml"
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(r'(?m)^version = "[^"]*"', f'version = "{version}"', text, count=1)
    if count != 1:
        raise RuntimeError("Não encontrei version em pyproject.toml.")
    if new != text:
        path.write_text(new, encoding="utf-8", newline="\n")


def _write_version(version: str) -> None:
    (ROOT / "VERSION").write_text(version + "\n", encoding="utf-8", newline="\n")


def _check_files(paths: list[Path]) -> list[str]:
    problems = []
    for path in paths:
        name = path.name.lower()
        if name in SECRET_NAMES or name.endswith(".pem"):
            problems.append(f"{path.relative_to(ROOT)} parece segredo e não pode ir para o GitHub.")
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size >= LIMIT:
            problems.append(f"{path.relative_to(ROOT)} tem {size / 1024 / 1024:.0f} MB. O GitHub recusa arquivo acima de 100 MB.")
        elif size >= WARN:
            print(f"Aviso: {path.relative_to(ROOT)} tem {size / 1024 / 1024:.0f} MB.")
    return problems


def _remote_version() -> str | None:
    try:
        return updater.fetch_remote_version(timeout=8)
    except Exception:
        return None


def _prepare_repo(git: str, first: bool, simulate: bool) -> None:
    if not (ROOT / ".git").exists():
        if not first:
            raise RuntimeError("Ainda não existe repositório Git aqui. A primeira publicação é: publicar.bat --primeira")
        if simulate:
            print("Simulação: criaria o repositório na branch main.")
            return
        try:
            _run(git, ["init", "-b", BRANCH])
        except RuntimeError:
            _run(git, ["init"])
            _run(git, ["checkout", "-b", BRANCH])
        print("Repositório Git criado na branch main.")
    branch = _run(git, ["branch", "--show-current"]).stdout.strip()
    if branch != BRANCH:
        raise RuntimeError(f"A branch atual é '{branch or 'nenhuma'}'. O jogo só lê a branch main.")
    remote = _run(git, ["remote", "get-url", "origin"], check=False)
    if remote.returncode != 0:
        if simulate:
            print(f"Simulação: definiria a origem {ORIGIN}.")
            return
        _run(git, ["remote", "add", "origin", ORIGIN])
        print(f"Origem definida: {ORIGIN}")
    elif remote.stdout.strip().rstrip("/") != ORIGIN.rstrip("/"):
        raise RuntimeError(f"A origem deste repositório é {remote.stdout.strip()}, não {ORIGIN}.")


def publish(first: bool, kind: str | None, note: str, explicit: str | None, simulate: bool) -> int:
    if not (ROOT / "main.py").is_file() or not (ROOT / "VERSION").is_file():
        print("main.py e VERSION precisam estar na raiz. O jogo recusa o pacote sem eles.")
        return 1
    if _lfs_declared():
        print("O .gitattributes usa Git LFS. O zip do GitHub não traria os arquivos de verdade. Tire o LFS antes de publicar.")
        return 1

    current = updater.local_version(ROOT)
    if updater.parse_version(current) == (0, 0, 0):
        print(f"VERSION inválido: {current!r}")
        return 1

    if first:
        version = current
        message = commit_message(version, "", True)
    else:
        version = explicit or bump_version(current, kind or "")
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            print("A versão precisa ter três números, como 1.0.1.")
            return 1
        if not updater.is_newer(version, current):
            print(f"{version} não é maior que a versão local {current}. O TV Box não atualizaria.")
            return 1
        if not note.strip():
            print("Descreva a mudança. Exemplo: publicar.bat --correcao \"ajuste no menu\"")
            return 1
        message = commit_message(version, note, False)

    git = find_git()
    if git is None:
        print("Não encontrei o Git instalado.")
        print("Instale com: winget install --id Git.Git -e")
        print("Feche e abra o terminal, e rode este comando de novo.")
        return 1

    name, email = _identity(git)
    if not name or not email:
        print("O Git ainda não sabe quem está publicando. Rode estas duas linhas uma vez e tente de novo:")
        print('  git config --global user.name "gugasabry"')
        print('  git config --global user.email "guga_sabry@hotmail.com"')
        return 1

    if first and (ROOT / ".git").exists() and _has_commit(git):
        print("Este projeto já tem commit. Para uma versão nova use --correcao, --conteudo ou --grande.")
        return 1

    _prepare_repo(git, first, simulate)
    if simulate and not (ROOT / ".git").exists():
        print("Simulação. Nada foi gravado nem enviado.")
        return 0
    problems = _check_files(_tracked_files(git))
    if problems:
        print("\n".join(problems))
        return 1

    remote = _remote_version()
    if remote and not updater.is_newer(version, remote):
        print(f"O GitHub já está em {remote}. Publique um número maior que esse.")
        return 1

    print(f"Versão: {current}" + ("" if version == current else f" → {version}"))
    print(f"Commit: {message}")
    print(f"Destino: {ORIGIN} ({BRANCH})")
    if simulate:
        print("Simulação. Nada foi gravado nem enviado.")
        return 0

    if ensure_login(git) != 0:
        return 1

    previous_version = (ROOT / "VERSION").read_bytes()
    previous_project = (ROOT / "pyproject.toml").read_bytes()
    if version != current:
        _write_version(version)
        _sync_pyproject(version)
    _run(git, ["add", "-A"])
    staged = _run(git, ["diff", "--cached", "--name-only", "-z"]).stdout.split("\0")
    staged_paths = [ROOT / name for name in staged if name]
    problems = _check_files(staged_paths)
    if problems:
        _run(git, ["reset"], check=False)
        (ROOT / "VERSION").write_bytes(previous_version)
        (ROOT / "pyproject.toml").write_bytes(previous_project)
        print("\n".join(problems))
        return 1
    if not staged_paths:
        print("Não há mudanças para publicar.")
        return 1
    _run(git, ["commit", "-m", message])
    pushed = subprocess.run([git, "push", "-u", "origin", BRANCH], cwd=ROOT)
    if pushed.returncode != 0:
        print("O commit ficou neste computador, mas o envio ao GitHub falhou.")
        print("Entre de novo com: publicar.bat --entrar")
        print("Depois rode o mesmo publicar.bat. O número da versão já foi gravado.")
        print("Se o GitHub já tinha um README, apague esse commit inicial no site. O jogo precisa da raiz vazia na primeira vez. Não use push --force.")
        return pushed.returncode
    print()
    print(f"Publicado: {version}")
    print(f"Confira: {updater.version_url()}")
    print("O GitHub pode levar alguns minutos para servir o VERSION novo.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publica o Letraria no GitHub e atualiza o VERSION.")
    parser.add_argument("--primeira", action="store_true", help="primeiro envio, mantém o VERSION atual")
    parser.add_argument("--correcao", metavar="TEXTO", help="1.0.0 vira 1.0.1")
    parser.add_argument("--conteudo", metavar="TEXTO", help="1.0.1 vira 1.1.0")
    parser.add_argument("--grande", metavar="TEXTO", help="1.1.0 vira 2.0.0")
    parser.add_argument("--versao", nargs=2, metavar=("NUMERO", "TEXTO"), help="número escolhido, se for maior")
    parser.add_argument("--entrar", action="store_true", help="abre o navegador para entrar no GitHub")
    parser.add_argument("--simular", action="store_true", help="mostra o plano sem gravar nem enviar")
    args = parser.parse_args(argv)

    if args.entrar:
        try:
            return entrar()
        except RuntimeError as exc:
            print(str(exc))
            return 1

    modes = [args.primeira, bool(args.correcao), bool(args.conteudo), bool(args.grande), bool(args.versao)]
    if sum(bool(item) for item in modes) != 1:
        parser.print_help()
        print()
        print("Escolha um modo: --primeira, --correcao, --conteudo, --grande ou --versao.")
        return 1

    kind = "correcao" if args.correcao else "conteudo" if args.conteudo else "grande" if args.grande else None
    note = args.correcao or args.conteudo or args.grande or (args.versao[1] if args.versao else "")
    explicit = args.versao[0] if args.versao else None
    try:
        return publish(args.primeira, kind, note or "", explicit, args.simular)
    except RuntimeError as exc:
        print(str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
