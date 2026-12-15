"""Progresso local em SQLite, sem conta e sem dados clínicos."""

from __future__ import annotations

import csv
import json
import os
import shutil
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from config import ORG_NAME, SCHEMA_VERSION
from core.adaptive_engine import normalize_difficulty
from data.worlds import SLOTS, STAR_GOAL, WORLD_COUNT, phase_id as make_phase_id, split_phase

STORY_DEFAULT = {
    "seen_prologue": False,
    "cleared": [],
    "transitions_seen": [],
    "arrivals_seen": [],
    "ending_seen": False,
    "play_seconds": 0.0,
    "play_frozen": False,
}
RANKING_LIMIT = 10
NEXT_DIFFICULTY = {
    "facil": "intermediario",
    "intermediario": "dificil",
    "dificil": "dificil",
}


def user_data_dir() -> Path:
    override = os.environ.get("LETRARIA_DATA_DIR")
    if override:
        return Path(override)
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return root / ORG_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / ORG_NAME


class SaveManager:
    def __init__(self, directory: Path | None = None):
        self.directory = Path(directory) if directory else user_data_dir()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "progresso.sqlite3"
        self._open()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _session(self):
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()

    def _open(self) -> None:
        try:
            with self._session() as conn:
                version = conn.execute("PRAGMA user_version").fetchone()[0]
                if version and version > SCHEMA_VERSION:
                    raise sqlite3.DatabaseError("versão futura")
                self._migrate(conn)
        except sqlite3.DatabaseError:
            backup = self.path.with_suffix(f".bak-{int(time.time())}")
            if self.path.exists():
                shutil.move(self.path, backup)
            with self._session() as conn:
                self._migrate(conn)

    def _migrate(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY,
                nickname TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS settings (
                profile_id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS phases (
                profile_id INTEGER NOT NULL,
                phase_id INTEGER NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                stars INTEGER NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0,
                accuracy REAL NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (profile_id, phase_id)
            );
            CREATE TABLE IF NOT EXISTS skills (
                profile_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                correct INTEGER NOT NULL DEFAULT 0,
                wrong INTEGER NOT NULL DEFAULT 0,
                hints INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (profile_id, skill)
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY,
                profile_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                phase_id INTEGER,
                skill TEXT,
                correct INTEGER,
                response_time REAL,
                hints INTEGER,
                support_level INTEGER,
                mode TEXT
            );
            CREATE TABLE IF NOT EXISTS adaptive (
                profile_id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS story (
                profile_id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ranking (
                id INTEGER PRIMARY KEY,
                initials TEXT NOT NULL,
                stars INTEGER NOT NULL,
                seconds INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def default_settings(self) -> dict:
        return {
            "music": 0.55,
            "sfx": 0.8,
            "voice": 1.0,
            "narration": True,
            "difficulty": "facil",
            "theme": "natureza",
            "comfort": False,
            "reduce_motion": False,
            "high_contrast": False,
            "fullscreen": True,
            "suggested_difficulty": "facil",
        }

    def global_settings(self) -> dict:
        return self._read_settings(0)

    def save_global_settings(self, payload: dict) -> None:
        self._write_settings(0, payload)

    def _read_settings(self, profile_id: int) -> dict:
        data = dict(self.default_settings())
        with self._session() as conn:
            row = conn.execute("SELECT payload FROM settings WHERE profile_id = ?", (profile_id,)).fetchone()
        if row:
            stored = json.loads(row["payload"])
            if "difficulty" not in stored and "mode" in stored:
                stored["difficulty"] = normalize_difficulty(stored["mode"])
            stored.pop("mode", None)
            data.update(stored)
        data["difficulty"] = normalize_difficulty(data.get("difficulty"))
        return data

    def _write_settings(self, profile_id: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO settings (profile_id, payload) VALUES (?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET payload = excluded.payload
                """,
                (profile_id, raw),
            )

    def create_profile(self, nickname: str, demo: bool = False) -> dict:
        nickname = (nickname or "Jogador").strip()[:16] or "Jogador"
        now = _now()
        with self._session() as conn:
            cursor = conn.execute(
                "INSERT INTO profiles (nickname, created_at, updated_at, is_demo) VALUES (?, ?, ?, ?)",
                (nickname, now, now, 1 if demo else 0),
            )
            profile_id = int(cursor.lastrowid)
        self._write_settings(profile_id, self.global_settings())
        self.save_story(profile_id, dict(STORY_DEFAULT))
        return self.profile(profile_id)

    def ensure_demo(self) -> dict:
        with self._session() as conn:
            row = conn.execute("SELECT id FROM profiles WHERE is_demo = 1 ORDER BY id DESC LIMIT 1").fetchone()
        if row:
            return self.reset_profile(int(row["id"]))
        return self.create_profile("Feira", demo=True)

    def latest_profile(self) -> dict | None:
        with self._session() as conn:
            row = conn.execute("SELECT id FROM profiles ORDER BY updated_at DESC, id DESC LIMIT 1").fetchone()
        if not row:
            return None
        return self.profile(int(row["id"]))

    def profiles(self) -> list[dict]:
        with self._session() as conn:
            rows = conn.execute("SELECT id FROM profiles ORDER BY updated_at DESC, id DESC").fetchall()
        return [self.profile(int(row["id"])) for row in rows]

    def profile(self, profile_id: int) -> dict:
        with self._session() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
            if row is None:
                raise KeyError(profile_id)
            phases = conn.execute("SELECT * FROM phases WHERE profile_id = ?", (profile_id,)).fetchall()
            skills = conn.execute("SELECT * FROM skills WHERE profile_id = ?", (profile_id,)).fetchall()
            adaptive = conn.execute("SELECT payload FROM adaptive WHERE profile_id = ?", (profile_id,)).fetchone()
            story = conn.execute("SELECT payload FROM story WHERE profile_id = ?", (profile_id,)).fetchone()
        completed = {int(item["phase_id"]): dict(item) for item in phases}
        progress = json.loads(json.dumps(STORY_DEFAULT))
        if story:
            progress.update(json.loads(story["payload"]))
        return {
            "id": int(row["id"]),
            "nickname": row["nickname"],
            "created_at": row["created_at"],
            "is_demo": bool(row["is_demo"]),
            "settings": self._read_settings(profile_id),
            "phases": completed,
            "skills": {item["skill"]: dict(item) for item in skills},
            "adaptive": json.loads(adaptive["payload"]) if adaptive else {},
            "story": progress,
        }

    def save_story(self, profile_id: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO story (profile_id, payload) VALUES (?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET payload = excluded.payload
                """,
                (profile_id, raw),
            )

    def touch(self, profile_id: int) -> None:
        with self._session() as conn:
            conn.execute("UPDATE profiles SET updated_at = ? WHERE id = ?", (_now(), profile_id))

    def save_settings(self, profile_id: int, payload: dict) -> None:
        self._write_settings(profile_id, payload)
        self.save_global_settings(payload)
        self.touch(profile_id)

    def save_adaptive(self, profile_id: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO adaptive (profile_id, payload) VALUES (?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET payload = excluded.payload
                """,
                (profile_id, raw),
            )

    def record_event(self, profile_id: int, event: dict) -> None:
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO events
                (profile_id, ts, phase_id, skill, correct, response_time, hints, support_level, mode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile_id,
                    _now(),
                    event.get("phase_id"),
                    event.get("skill"),
                    1 if event.get("correct") else 0,
                    float(event.get("response_time", 0)),
                    int(event.get("hints", 0)),
                    int(event.get("support", 0)),
                    event.get("mode", ""),
                ),
            )
            skill = event.get("skill")
            if skill:
                row = conn.execute(
                    "SELECT correct, wrong, hints FROM skills WHERE profile_id = ? AND skill = ?",
                    (profile_id, skill),
                ).fetchone()
                correct = int(row["correct"]) if row else 0
                wrong = int(row["wrong"]) if row else 0
                hints = int(row["hints"]) if row else 0
                if event.get("correct"):
                    correct += 1
                else:
                    wrong += 1
                hints += int(event.get("hints", 0))
                conn.execute(
                    """
                    INSERT INTO skills (profile_id, skill, correct, wrong, hints)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, skill) DO UPDATE SET
                        correct = excluded.correct, wrong = excluded.wrong, hints = excluded.hints
                    """,
                    (profile_id, skill, correct, wrong, hints),
                )
        self.touch(profile_id)

    def complete_phase(self, profile_id: int, phase_id: int, stars: int, accuracy: float) -> None:
        now = _now()
        with self._session() as conn:
            row = conn.execute(
                "SELECT stars, attempts FROM phases WHERE profile_id = ? AND phase_id = ?",
                (profile_id, phase_id),
            ).fetchone()
            attempts = (int(row["attempts"]) if row else 0) + 1
            best = max(int(row["stars"]) if row else 0, int(stars))
            conn.execute(
                """
                INSERT INTO phases (profile_id, phase_id, completed, stars, attempts, accuracy, updated_at)
                VALUES (?, ?, 1, ?, ?, ?, ?)
                ON CONFLICT(profile_id, phase_id) DO UPDATE SET
                    completed = 1,
                    stars = excluded.stars,
                    attempts = excluded.attempts,
                    accuracy = excluded.accuracy,
                    updated_at = excluded.updated_at
                """,
                (profile_id, phase_id, best, attempts, float(accuracy), now),
            )
        self.touch(profile_id)

    def reset_profile(self, profile_id: int) -> dict:
        now = _now()
        with self._session() as conn:
            conn.execute("DELETE FROM phases WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM skills WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM events WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM adaptive WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM story WHERE profile_id = ?", (profile_id,))
            conn.execute("UPDATE profiles SET updated_at = ? WHERE id = ?", (now, profile_id))
        self.save_story(profile_id, dict(STORY_DEFAULT))
        return self.profile(profile_id)

    @staticmethod
    def total_stars(profile: dict) -> int:
        return sum(int(row.get("stars", 0)) for row in profile.get("phases", {}).values())

    @staticmethod
    def adventure_seconds(profile: dict) -> int:
        """Tempo efetivamente jogado (somado quadro a quadro), não relógio de parede."""
        story = profile.get("story") or {}
        try:
            return max(0, int(float(story.get("play_seconds") or 0)))
        except (TypeError, ValueError):
            return 0

    def save_play_seconds(self, profile_id: int, seconds: float, frozen: bool | None = None) -> None:
        profile = self.profile(profile_id)
        state = dict(profile.get("story") or STORY_DEFAULT)
        state["play_seconds"] = max(0.0, float(seconds))
        if frozen is not None:
            state["play_frozen"] = bool(frozen)
        self.save_story(profile_id, state)
        profile["story"] = state

    def add_ranking(self, initials: str, stars: int, seconds: int) -> int:
        tag = "".join(ch for ch in str(initials).upper() if ch.isalpha())[:3].ljust(3, "A")
        with self._session() as conn:
            cursor = conn.execute(
                "INSERT INTO ranking (initials, stars, seconds, created_at) VALUES (?, ?, ?, ?)",
                (tag, int(stars), max(0, int(seconds)), _now()),
            )
            return int(cursor.lastrowid)

    def ranking_board(self, limit: int = RANKING_LIMIT) -> list[dict]:
        with self._session() as conn:
            rows = conn.execute(
                """
                SELECT id, initials, stars, seconds, created_at
                FROM ranking
                ORDER BY stars DESC, seconds ASC, id ASC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [
            {
                "id": int(row["id"]),
                "initials": row["initials"],
                "stars": int(row["stars"]),
                "seconds": int(row["seconds"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def clear_ranking(self) -> None:
        with self._session() as conn:
            conn.execute("DELETE FROM ranking")

    # ----- mundos
    @staticmethod
    def world_stars(profile: dict, world: int) -> int:
        ids = range(make_phase_id(world, 1), make_phase_id(world, SLOTS) + 1)
        return sum(int(profile["phases"].get(pid, {}).get("stars", 0)) for pid in ids)

    @staticmethod
    def world_done(profile: dict, world: int) -> bool:
        ids = range(make_phase_id(world, 1), make_phase_id(world, SLOTS) + 1)
        return all(profile["phases"].get(pid, {}).get("completed") for pid in ids)

    @staticmethod
    def star_goal(profile: dict) -> int:
        return STAR_GOAL[normalize_difficulty(profile.get("settings", {}).get("difficulty"))]

    def world_reached_goal(self, profile: dict, world: int) -> bool:
        return self.world_done(profile, world) and self.world_stars(profile, world) >= self.star_goal(profile)

    def world_cleared(self, profile: dict, world: int) -> bool:
        return world in profile.get("story", {}).get("cleared", [])

    def world_unlocked(self, profile: dict, world: int) -> bool:
        return world <= 1 or self.world_cleared(profile, world - 1)

    def latest_world(self, profile: dict) -> int:
        reached = 1
        for world in range(1, WORLD_COUNT + 1):
            if self.world_unlocked(profile, world):
                reached = world
        return reached

    def unlocked(self, profile: dict, phase_id: int) -> bool:
        world, slot = split_phase(phase_id)
        if not self.world_unlocked(profile, world):
            return False
        if slot <= 1:
            return True
        previous = profile["phases"].get(phase_id - 1)
        return bool(previous and previous.get("completed"))

    def export_summary(self, profile_id: int, folder: Path | None = None) -> dict[str, Path]:
        target = Path(folder) if folder else self.directory / "export"
        target.mkdir(parents=True, exist_ok=True)
        profile = self.profile(profile_id)
        skills = []
        for name, row in sorted(profile["skills"].items()):
            total = int(row["correct"]) + int(row["wrong"])
            rate = (int(row["correct"]) / total) if total else 0
            skills.append({
                "habilidade": name,
                "acertos": int(row["correct"]),
                "erros": int(row["wrong"]),
                "dicas": int(row["hints"]),
                "taxa_acerto": round(rate, 3),
            })
        phases = []
        for phase_id, row in sorted(profile["phases"].items()):
            phases.append({
                "fase": phase_id,
                "concluida": int(row["completed"]),
                "estrelas": int(row["stars"]),
                "tentativas": int(row["attempts"]),
                "acuracia": float(row["accuracy"]),
            })
        summary = {"fases": phases, "habilidades": skills, "dificuldade": profile["settings"].get("difficulty")}
        json_path = target / f"resumo_{profile_id}.json"
        csv_path = target / f"habilidades_{profile_id}.csv"
        json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["habilidade", "acertos", "erros", "dicas", "taxa_acerto"])
            writer.writeheader()
            writer.writerows(skills)
        return {"json": json_path, "csv": csv_path}


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")
