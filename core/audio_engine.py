"""Música, efeitos e narração locais. O jogo segue mesmo sem áudio."""

from __future__ import annotations

import logging
import os
import queue
import threading
import time
from pathlib import Path

import numpy as np
import pygame

from config import NARRATOR_PLAYBACK_SPEED, is_constrained
from core.voice import base_speaker, cache_path, focus_speaker, is_cached, speaker, synthesize, voice_root
from data.speech import voiced

log = logging.getLogger("letraria.audio")

SR = 22050
ROOT = Path(__file__).resolve().parents[1]
MUSIC_DIRS = (ROOT / "assets" / "music", ROOT / "uppbeat")
SEGMENT_GAP = 0.06
# Silêncio antes e depois da letra/sílaba/palavra pedida, para ela não se colar na frase.
FOCUS_GAP = 0.35
# Sem o MP3 lento (offline), o normal toca mais devagar.
FOCUS_FALLBACK_SPEED = 0.8
SCENE_MP3 = {
    "title": "aspire",
    "story": "secrets",
    "map": "banquet",
    "world1": "banquet",
    "world2": "dreambird",
    "world3": "sandbox",
    "world4": "secrets",
    "world5": "aspire",
    "victory": "dreambird",
}
# Sem o MP3, cada trilha cai num tema sintético parecido.
SYNTH_THEME = {
    "title": "title",
    "story": "castle",
    "map": "map",
    "world1": "trail",
    "world2": "river",
    "world3": "clearing",
    "world4": "market",
    "world5": "portal",
    "victory": "victory",
}


class AudioEngine:
    def __init__(self):
        self.available = False
        self.last_error = ""
        self.music_volume = 0.55
        self.sfx_volume = 0.8
        self.voice_volume = 1.0
        self.narration = True
        self.music_name = ""
        self._music: dict[str, pygame.mixer.Sound] = {}
        self._playlists: dict[str, list] = {}
        self._cursor: dict[str, int] = {}
        self._sfx: dict[str, pygame.mixer.Sound] = {}
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._preload: threading.Thread | None = None
        self._stop = threading.Event()
        self._closed = False
        self.speaking = False
        self._generation = 0
        self._streak = 0
        self.voice_ready = False
        self._voice_root = voice_root()
        self._stream_path = ""

    def initialize(self, init_fn=None) -> bool:
        try:
            starter = init_fn or pygame.mixer.init
            if pygame.mixer.get_init() is None:
                starter(SR, -16, 2, 1024)
            if pygame.mixer.get_init() is None:
                raise RuntimeError("mixer indisponível")
            pygame.mixer.set_num_channels(12)
            # 0 = música, 1 = voz; efeitos ficam nos canais livres.
            pygame.mixer.set_reserved(2)
            self._build()
            self.available = True
            self._ensure_voice_thread()
            return True
        except Exception as exc:  # falha de dispositivo não pode encerrar o jogo
            self._mark_unavailable(exc)
            return False

    def _mark_unavailable(self, exc: Exception | str) -> None:
        self.available = False
        self.last_error = str(exc)
        log.warning("Áudio indisponível: %s", exc)

    def _build(self) -> None:
        themes = tuple(SCENE_MP3)
        self._plan = {name: 1 if name == "victory" else 3 for name in themes}
        self._playlists = {name: [None] * count for name, count in self._plan.items()}
        self._music = {}
        self._cursor = {name: 0 for name in self._plan}
        self._ensure_track("title", 0)
        self._sfx = {
            "navigate": self._sound(tone(784, 0.05, 0.28, "bell")),
            "select": self._sound(chord([523, 659, 784], 0.18, 0.42)),
            "jump": self._sound(sweep(260, 720, 0.14, 0.38)),
            "collect": self._sound(chord([659, 784, 988], 0.16, 0.36)),
            "correct": self._sound(chord([523, 659, 784, 1046], 0.36, 0.48)),
            "wrong": self._sound(tone(185, 0.2, 0.24, "soft")),
            "hint": self._sound(tone(988, 0.14, 0.26, "bell")),
            "unlock": self._sound(arpeggio([392, 523, 659, 784], 0.1, 0.4)),
            "fanfare": self._sound(arpeggio([523, 659, 784, 1046, 1318], 0.11, 0.44)),
            "reward": self._sound(chord([659, 880, 1174], 0.5, 0.42)),
            "transition": self._sound(sweep(392, 740, 0.24, 0.22)),
            "pause": self._sound(tone(330, 0.08, 0.18, "soft")),
            "pop": self._sound(sweep(1100, 380, 0.09, 0.32)),
            "drum": self._sound(tone(150, 0.13, 0.5, "drum")),
            "fuse": self._sound(sweep(280, 980, 0.32, 0.36)),
            # macete reconhecido no menu: tinido curto e alegre
            "cheat": self._sound(_cheat_chime()),
            "whoosh": self._sound(_whoosh()),
            "rumble": self._sound(_rumble()),
            "shatter": self._sound(_shatter()),
            "sparkle": self._sound(arpeggio([1318, 1568, 1976, 2637], 0.07, 0.3)),
        }

    def _sound(self, samples: np.ndarray) -> pygame.mixer.Sound:
        audio = np.asarray(samples, dtype=np.float32)
        peak = float(np.max(np.abs(audio))) or 1.0
        audio = np.clip(audio / peak * 0.8, -1, 1)
        pcm = (audio * 32767).astype(np.int16)
        channels = pygame.mixer.get_init()[2] if pygame.mixer.get_init() else 1
        if pcm.ndim == 1 and channels == 2:
            pcm = np.column_stack((pcm, pcm))
        elif pcm.ndim == 2 and channels == 1:
            pcm = pcm.mean(axis=1).astype(np.int16)
        return pygame.sndarray.make_sound(np.ascontiguousarray(pcm))

    def play_music(self, name: str) -> None:
        if not self.available:
            return
        if name not in self._playlists:
            name = "map" if "map" in self._playlists else ""
        if not name:
            return
        if self.music_name == name and (self._stream_busy() or self._channel0_busy()):
            return
        previous = self.music_name
        self.music_name = name
        path = self._bed_path(SCENE_MP3.get(name, "") or "")
        if path is not None:
            self._play_stream(path)
            return
        if previous != name:
            self._release_except(name)
        self._stop_stream()
        self._play_next_section(force=True)

    def update(self) -> None:
        if not self.available or not self.music_name or self.music_name == "victory":
            return
        if self._stream_path:
            return
        try:
            busy = pygame.mixer.Channel(0).get_busy()
        except pygame.error:
            return
        if not busy:
            self._play_next_section(force=False)

    def _stream_busy(self) -> bool:
        if not self._stream_path:
            return False
        try:
            return bool(pygame.mixer.music.get_busy())
        except pygame.error:
            return False

    def _channel0_busy(self) -> bool:
        try:
            return bool(pygame.mixer.Channel(0).get_busy())
        except pygame.error:
            return False

    def _play_stream(self, path: Path) -> None:
        location = str(path)
        if self._stream_path == location and self._stream_busy():
            return
        try:
            pygame.mixer.Channel(0).stop()
        except pygame.error:
            pass
        try:
            pygame.mixer.music.load(location)
            pygame.mixer.music.set_volume(self._music_gain())
            pygame.mixer.music.play(-1)
            self._stream_path = location
        except pygame.error as exc:
            self._stream_path = ""
            log.info("Trilha MP3 indisponível: %s", exc)

    def _stop_stream(self) -> None:
        self._stream_path = ""
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def _bed_path(self, stem: str) -> Path | None:
        for folder in MUSIC_DIRS:
            path = folder / f"{stem}.mp3"
            if path.exists() and path.stat().st_size > 80:
                return path
        return None

    def _load_bed(self, stem: str) -> pygame.mixer.Sound | None:
        path = self._bed_path(stem)
        if path is None:
            return None
        try:
            return pygame.mixer.Sound(str(path))
        except Exception:
            return None

    def _ensure_track(self, name: str, index: int):
        stem = SCENE_MP3.get(name)
        if stem:
            key = f"mp3:{stem}"
            cached = self._music.get(key)
            if cached is not None:
                return cached
            bed = self._load_bed(stem)
            if bed is not None:
                self._music[key] = bed
                return bed
        slots = self._playlists.get(name)
        if not slots:
            return None
        if slots[index] is None:
            if is_constrained():
                # Gerar 30s de áudio sintético no quadro trava a TV Box.
                return None
            theme = SYNTH_THEME.get(name, name)
            slots[index] = self._sound(place_in_space(compose_track(theme, index), theme))
        self._music[name] = slots[index]
        return slots[index]

    def _release_except(self, keep: str) -> None:
        keep_stem = SCENE_MP3.get(keep)
        keep_key = f"mp3:{keep_stem}" if keep_stem else ""
        for name, slots in self._playlists.items():
            if name == keep:
                continue
            for index in range(len(slots)):
                slots[index] = None
        extras = [key for key in self._music if key.startswith("mp3:") and key != keep_key]
        # Mantém um MP3 extra na RAM para a próxima troca de tela não decodificar de novo.
        for key in extras[:-1]:
            self._music.pop(key, None)

    def _play_next_section(self, force: bool) -> None:
        variants = self._playlists.get(self.music_name) or []
        if not variants:
            return
        index = self._cursor.get(self.music_name, 0)
        if not force and len(variants) > 1:
            index = (index + 1) % len(variants)
        self._cursor[self.music_name] = index
        sound = self._ensure_track(self.music_name, index)
        if sound is None:
            return
        channel = pygame.mixer.Channel(0)
        channel.set_volume(self._music_gain())
        loops = -1 if self._bed_path(SCENE_MP3.get(self.music_name, "")) else 0
        fade = 0 if is_constrained() else 900
        channel.play(sound, loops=loops, fade_ms=fade)

    def play_sfx(self, name: str, streak: int | None = None) -> None:
        if not self.available:
            return
        if name == "correct":
            self._streak = 1 if streak is None else streak
            key = f"streak-{min(self._streak, 6)}"
            if key not in self._sfx:
                base = 523 * (2 ** ((min(self._streak, 6) - 1) / 12))
                self._sfx[key] = self._sound(chord([base, base * 1.25, base * 1.5], 0.22, 0.4))
            sound_name = key
        else:
            if name == "wrong":
                self._streak = 0
            sound_name = name
        sound = self._sfx.get(sound_name)
        if sound is None:
            return
        channel = pygame.mixer.find_channel(True)
        if channel is None:
            return
        channel.set_volume(self.sfx_volume)
        channel.play(sound)

    @property
    def busy(self) -> bool:
        """Há fala tocando ou esperando na fila."""
        return self.speaking or not self._queue.empty()

    def speak(self, text: str, who: str | None = None) -> None:
        """Fala trecho por trecho, com uma pausa curta entre eles."""
        if self._closed or not self.narration or not text:
            return
        if os.environ.get("SDL_AUDIODRIVER") == "dummy":
            return
        parts = voiced(text)
        if not parts:
            return
        self._ensure_voice_thread()
        self.stop_voice()
        self._queue.put((self._generation, speaker(who), parts))

    def stop_voice(self) -> None:
        self._generation += 1
        self._silence_current_voice()
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def _ensure_voice_thread(self) -> None:
        if self._closed:
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._voice_loop, name="letraria-voz", daemon=True)
        self._thread.start()

    def _ensure_preload_thread(self) -> None:
        if os.environ.get("SDL_AUDIODRIVER") == "dummy":
            return
        if os.environ.get("LETRARIA_OFFLINE") == "1":
            return
        if self._preload and self._preload.is_alive():
            return
        self._preload = threading.Thread(target=self._preload_loop, name="letraria-voz-cache", daemon=True)
        self._preload.start()

    def _preload_loop(self) -> None:
        from core.voice import catalog_lines

        for who, text in catalog_lines():
            if self._stop.is_set():
                return
            if is_cached(self._voice_root, text, who):
                continue
            while (self.speaking or not self._queue.empty()) and not self._stop.is_set():
                time.sleep(0.2)
            if self._stop.is_set():
                return
            try:
                synthesize(text, cache_path(self._voice_root, text, who), who)
            except Exception as exc:
                log.info("Pré-carga da voz parou: %s", exc)
                return
            time.sleep(0.04)

    def _voice_loop(self) -> None:
        while not self._stop.is_set():
            try:
                text = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            if text is None:
                break
            generation, who, parts = text
            if generation != self._generation:
                continue
            self.speaking = True
            self._duck(True)
            try:
                for index, (part, focus) in enumerate(parts):
                    if generation != self._generation or self._stop.is_set():
                        break
                    if focus and index > 0:
                        self._pause(FOCUS_GAP, generation)
                    path, voice_who, speed = self._voice_source(part, who, focus)
                    if generation != self._generation:
                        break
                    if path is not None and self.available:
                        self._play_voice_file(path, who=voice_who, speed=speed)
                        self.voice_ready = True
                    if index < len(parts) - 1:
                        self._pause(FOCUS_GAP if focus else SEGMENT_GAP, generation)
            except Exception as exc:
                log.info("Narração indisponível: %s", exc)
            finally:
                self.speaking = False
                if self._queue.empty():
                    self._duck(False)

    def _pause(self, seconds: float, generation: int) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end and generation == self._generation and not self._stop.is_set():
            time.sleep(0.02)

    def _voice_source(self, part: str, who: str, focus: bool) -> tuple[Path | None, str, float | None]:
        """MP3 do trecho: o lento para a unidade pedida; sem ele, o normal mais devagar."""
        root = self._voice_root
        if focus:
            slow = focus_speaker(who)
            path = cache_path(root, part, slow)
            if is_cached(root, part, slow) or synthesize(part, path, slow):
                return path, slow, None
            normal = base_speaker(who)
            if is_cached(root, part, normal):
                return cache_path(root, part, normal), normal, FOCUS_FALLBACK_SPEED
            return None, slow, None
        path = cache_path(root, part, who)
        if not is_cached(root, part, who):
            synthesize(part, path, who)
        return (path if path.exists() else None), who, None

    def _play_voice_file(self, path: Path, who: str | None = None, speed: float | None = None) -> None:
        volume = max(0.2, min(1.0, self.voice_volume))
        if speed is None and speaker(who) == "narradora":
            speed = float(NARRATOR_PLAYBACK_SPEED)
            if speed <= 0:
                return
        try:
            sound = self._trimmed_sound(path, playback_speed=speed)
            channel = pygame.mixer.Channel(1)
            channel.set_volume(volume)
            channel.play(sound)
            self._wait_channel(channel)
            return
        except pygame.error:
            pass
        if self._stream_path:
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play()
            self._wait_music()
        except pygame.error as exc:
            log.info("Não foi possível tocar a voz: %s", exc)

    def _trimmed_sound(self, path: Path, playback_speed: float | None = None):
        """Corta silêncio; se playback_speed for dado (ex.: 1.2), reamostra só na hora de tocar."""
        sound = pygame.mixer.Sound(str(path))
        try:
            samples = pygame.sndarray.array(sound)
        except Exception:
            return sound
        if samples.size == 0:
            return sound
        energy = np.max(np.abs(samples), axis=-1) if samples.ndim > 1 else np.abs(samples)
        threshold = max(120, int(np.max(energy) * 0.02))
        active = np.where(energy > threshold)[0]
        if len(active) < 8:
            clipped = samples
        else:
            pad = max(1, int(0.015 * SR))
            end = min(len(energy), int(active[-1]) + pad)
            start = max(0, int(active[0]) - max(1, int(0.008 * SR)))
            clipped = samples[start:end]
        if playback_speed is not None:
            clipped = _resample_playback(clipped, playback_speed)
        clipped = np.ascontiguousarray(clipped)
        try:
            return pygame.sndarray.make_sound(clipped)
        except Exception:
            return sound

    def _wait_channel(self, channel) -> None:
        while not self._stop.is_set() and self.available:
            try:
                if not pygame.mixer.get_init() or not channel.get_busy():
                    return
            except pygame.error:
                return
            time.sleep(0.04)

    def _wait_music(self) -> None:
        while not self._stop.is_set() and self.available:
            try:
                if not pygame.mixer.get_init() or not pygame.mixer.music.get_busy():
                    return
            except pygame.error:
                return
            time.sleep(0.04)

    def _silence_current_voice(self) -> None:
        if not self.available:
            return
        try:
            pygame.mixer.Channel(1).stop()
        except pygame.error:
            pass

    def _duck(self, active: bool) -> None:
        if not self.available:
            return
        gain = self._music_gain(0.35 if active else 1.0)
        try:
            pygame.mixer.music.set_volume(gain)
        except pygame.error:
            pass
        try:
            pygame.mixer.Channel(0).set_volume(gain)
        except pygame.error:
            pass

    def _music_gain(self, scale: float = 1.0) -> float:
        return max(0.0, min(1.0, self.music_volume * scale))

    def apply_settings(self, music: float, sfx: float, voice: float, narration: bool) -> None:
        self.music_volume = music
        self.sfx_volume = sfx
        self.voice_volume = voice
        self.narration = narration
        if self.available:
            gain = self._music_gain()
            try:
                pygame.mixer.music.set_volume(gain)
            except pygame.error:
                pass
            try:
                pygame.mixer.Channel(0).set_volume(gain)
            except pygame.error:
                pass

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop.set()
        self.narration = False
        self.speaking = False
        try:
            if pygame.mixer.get_init():
                pygame.mixer.stop()
                pygame.mixer.music.stop()
        except pygame.error:
            pass
        self.available = False
        try:
            self._queue.put_nowait(None)
        except Exception:
            pass
        current = threading.current_thread()
        for worker in (self._thread, self._preload):
            if worker is not None and worker.is_alive() and worker is not current:
                worker.join(timeout=0.4)
        try:
            if pygame.mixer.get_init():
                pygame.mixer.quit()
        except pygame.error:
            pass


def _resample_playback(samples: np.ndarray, speed: float) -> np.ndarray:
    """1.0 = original; >1 mais rápido; <1 mais lento (sem regenerar o MP3)."""
    rate = max(0.05, min(4.0, float(speed)))
    if abs(rate - 1.0) < 0.001:
        return samples
    count = samples.shape[0]
    new_count = max(1, int(round(count / rate)))
    positions = np.linspace(0, count - 1, new_count)
    if samples.ndim == 1:
        return np.interp(positions, np.arange(count), samples).astype(samples.dtype, copy=False)
    channels = [
        np.interp(positions, np.arange(count), samples[:, channel])
        for channel in range(samples.shape[1])
    ]
    return np.column_stack(channels).astype(samples.dtype, copy=False)


def tone(freq: float, duration: float, volume: float, kind: str = "marimba") -> np.ndarray:
    count = max(1, int(SR * duration))
    t = np.arange(count) / SR
    if kind == "drum":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-18 * t)
        wave += 0.4 * np.sin(2 * np.pi * freq * 0.5 * t) * np.exp(-22 * t)
    elif kind == "soft":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-6 * t)
    elif kind == "bell":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-5.5 * t)
        wave += 0.35 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-9 * t)
    elif kind == "pad":
        attack = min(count, int(SR * 0.22))
        env = np.ones(count)
        env[:attack] = np.linspace(0, 1, attack, endpoint=False)
        env *= np.exp(-0.28 * t)
        wave = 0.55 * np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.01 * t)
        wave *= env
    elif kind == "glass":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-1.15 * t)
        wave += 0.28 * np.sin(2 * np.pi * freq * 2.01 * t) * np.exp(-2.1 * t)
        wave += 0.12 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-3.4 * t)
    elif kind == "flute":
        vibrato = 0.35 * np.sin(2 * np.pi * 4.2 * t)
        wave = np.sin(2 * np.pi * freq * t + vibrato)
        wave += 0.12 * np.sin(4 * np.pi * freq * t + vibrato)
        attack = min(count, int(SR * 0.11))
        env = np.ones(count)
        env[:attack] = np.linspace(0, 1, attack, endpoint=False)
        env *= np.exp(-0.45 * t)
        wave *= env
    elif kind == "pluck":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-9.5 * t)
        wave += 0.35 * np.sin(4 * np.pi * freq * t) * np.exp(-14 * t)
    elif kind == "reed":
        wave = np.sin(2 * np.pi * freq * t)
        wave += 0.28 * np.sin(6 * np.pi * freq * t)
        wave += 0.1 * np.sin(10 * np.pi * freq * t)
        wave *= np.exp(-2.1 * t)
    elif kind == "choir":
        wave = np.sin(2 * np.pi * freq * t)
        wave += 0.7 * np.sin(2 * np.pi * freq * 1.004 * t)
        wave += 0.55 * np.sin(2 * np.pi * freq * 0.997 * t)
        wave += 0.18 * np.sin(2 * np.pi * freq * 1.5 * t)
        attack = min(count, int(SR * 0.28))
        env = np.ones(count)
        env[:attack] = np.linspace(0, 1, attack, endpoint=False)
        env *= np.exp(-0.16 * t)
        wave *= env
    elif kind == "wood":
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-11 * t)
        wave += 0.45 * np.sin(2 * np.pi * freq * 2.3 * t) * np.exp(-16 * t)
    else:
        wave = np.sin(2 * np.pi * freq * t) * np.exp(-3.2 * t)
        wave += 0.28 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-7 * t)
    if kind not in {"pad", "choir", "flute"}:
        attack = min(count, int(SR * 0.012))
        wave[:attack] *= np.linspace(0, 1, attack, endpoint=False)
    fade = min(count, int(SR * 0.03))
    wave[-fade:] *= np.linspace(1, 0, fade, endpoint=False)
    return (wave * volume).astype(np.float32)


def chord(freqs: list[float], duration: float, volume: float) -> np.ndarray:
    layers = [tone(freq, duration, 1.0) for freq in freqs]
    mixed = np.sum(layers, axis=0) / max(1, len(layers))
    return mixed * volume


def sweep(start: float, end: float, duration: float, volume: float) -> np.ndarray:
    count = max(1, int(SR * duration))
    t = np.arange(count) / SR
    freq = np.linspace(start, end, count)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    wave = np.sin(phase) * np.linspace(1, 0.2, count)
    return (wave * volume).astype(np.float32)


def arpeggio(freqs: list[float], note: float, volume: float) -> np.ndarray:
    pieces = [tone(freq, note, volume) for freq in freqs]
    return np.concatenate(pieces)


def _smooth_noise(seed: int, count: int, width: int) -> np.ndarray:
    noise = np.random.default_rng(seed).standard_normal(count + width)
    kernel = np.ones(width) / width
    smooth = np.convolve(noise, kernel, mode="valid")[:count]
    return smooth / max(1e-6, float(np.abs(smooth).max()))


def _whoosh(duration: float = 1.1, volume: float = 0.34) -> np.ndarray:
    """Vento que passa: ruído suave que cresce e some, com um assobio subindo."""
    count = int(SR * duration)
    t = np.arange(count) / SR
    env = np.sin(np.pi * np.clip(t / duration, 0, 1)) ** 1.6
    wave = _smooth_noise(11, count, 18) * env
    wave += 0.25 * np.sin(2 * np.pi * np.cumsum(np.linspace(220, 880, count)) / SR) * env
    return (wave * volume).astype(np.float32)


def _rumble(duration: float = 1.6, volume: float = 0.42) -> np.ndarray:
    """Ronco grave de motor de foguete / avalanche."""
    count = int(SR * duration)
    t = np.arange(count) / SR
    env = np.minimum(1.0, t / 0.15) * np.exp(-1.4 * t)
    wave = _smooth_noise(23, count, 160) * 0.9 + 0.35 * np.sin(2 * np.pi * 52 * t)
    return (wave * env * volume).astype(np.float32)


def _shatter() -> np.ndarray:
    """Gelo quebrando: estalo de ruído e cristais tilintando."""
    count = int(SR * 0.9)
    wave = np.zeros(count, dtype=np.float32)
    burst = int(SR * 0.08)
    wave[:burst] += _smooth_noise(5, burst, 3) * np.linspace(1, 0, burst) * 0.6
    rng = np.random.default_rng(9)
    for _ in range(9):
        start = int(rng.uniform(0, 0.35) * SR)
        ping = tone(float(rng.uniform(1800, 3600)), 0.4, 0.22, "glass")
        end = min(count, start + len(ping))
        wave[start:end] += ping[: end - start]
    return (wave * 0.8).astype(np.float32)


def _cheat_chime() -> np.ndarray:
    """Tinido curto (≈0,4s) para confirmar macete no menu."""
    sparkle = tone(1174, 0.10, 0.40, "bell")
    sparkle = np.concatenate([sparkle, tone(1480, 0.12, 0.36, "bell")])
    sparkle = np.concatenate([sparkle, tone(1760, 0.14, 0.30, "bell")])
    sparkle = np.concatenate([sparkle, tone(2349, 0.10, 0.18, "bell")])
    return sparkle * 0.95


def _midi(n: int) -> float:
    return 440.0 * (2 ** ((n - 69) / 12))



# Identidade sonora de cada lugar. Não é a mesma melodia em outro tempo:
# cada cena usa instrumento, compasso e forma diferentes.
THEME_VOICES = {
    "title": "bell",
    "map": "pluck",
    "victory": "glass",
    "vale": "marimba",
    "portal": "glass",
    "river": "choir",
    "trail": "pluck",
    "atelier": "flute",
    "bridge": "wood",
    "forge": "wood",
    "clearing": "flute",
    "station": "wood",
    "market": "reed",
    "castle": "choir",
}

THEMES = {name: {"voice": voice} for name, voice in THEME_VOICES.items()}

PENTA = (0, 2, 4, 7, 9)
DORIAN = (0, 2, 3, 5, 7, 9, 10)
MAJOR = (0, 2, 4, 5, 7, 9, 11)
MIXO = (0, 2, 4, 5, 7, 9, 10)
MINOR_PENTA = (0, 3, 5, 7, 10)


def _pc(intervals: tuple[int, ...], tonic: int, degree: int) -> int:
    size = len(intervals)
    octave, index = divmod(int(degree), size)
    return int(tonic + intervals[index] + 12 * octave)


def _blank(seconds: float) -> np.ndarray:
    return np.zeros(max(1, int(SR * seconds)), dtype=np.float32)


def _hit(buffer: np.ndarray, when: float, midi: int | None, duration: float, volume: float, kind: str) -> None:
    if midi is None or when < 0 or duration <= 0:
        return
    _mix(buffer, tone(_midi(midi), duration, volume, kind), int(SR * when))


def _finish(buffer: np.ndarray) -> np.ndarray:
    fade = min(len(buffer) // 3, int(SR * 0.55))
    if fade > 1:
        buffer[:fade] *= np.linspace(0, 1, fade)
        buffer[-fade:] *= np.linspace(1, 0, fade)
    return buffer


def compose_track(kind: str, variation: int = 0) -> np.ndarray:
    """Peça longa do lugar. Cada fase tem forma própria, não só outro tempo."""
    builder = {
        "portal": _portal,
        "river": _river,
        "trail": _trail,
        "atelier": _atelier,
        "bridge": _bridge,
        "forge": _forge,
        "clearing": _clearing,
        "station": _station,
        "market": _market,
        "castle": _castle,
        "title": _title,
        "map": _map,
        "victory": _victory,
        "vale": _vale,
    }.get(kind, _vale)
    return _finish(builder(variation % 3))


def _portal(variation: int) -> np.ndarray:
    """Caixinha de música em 3/4, só vidro, sem batida."""
    beat = 60.0 / 64
    bars = 16
    buffer = _blank(bars * 3 * beat + 1.2)
    motifs = (
        (0, 4, 2, 7, 4, 0),
        (4, 7, 4, 2, 0, 4),
        (2, 0, 7, 4, 9, 4),
    )
    roots = (60, 67, 64, 65)
    motif = motifs[variation]
    cursor = 0.15
    step = 0
    for bar in range(bars):
        root = roots[(bar // 2 + variation) % len(roots)]
        for place in range(3):
            if not (place == 2 and bar % 2 == 1):
                degree = motif[step % len(motif)]
                step += 1
                _hit(buffer, cursor, _pc(PENTA, root + 12, degree), beat * 1.6, 0.2, "glass")
            if place == 0 and bar % 2 == 0:
                _hit(buffer, cursor, root - 12, beat * 2.8, 0.07, "soft")
            cursor += beat
    return buffer


def _river(variation: int) -> np.ndarray:
    """Rio: acordes longos e água. Quase não há melodia."""
    buffer = _blank(52)
    _mix(buffer, _murmur(11 + variation, 52, 0.2, 0.025), 0)
    sets = (
        ((50, 57, 62), (45, 52, 57), (47, 54, 59), (43, 50, 55)),
        ((52, 59, 64), (47, 54, 59), (49, 56, 61), (45, 52, 57)),
        ((48, 55, 62), (46, 53, 60), (43, 50, 57), (41, 48, 55)),
    )
    for index, chord_notes in enumerate(sets[variation] * 2):
        for note in chord_notes:
            _hit(buffer, index * 6.3, note, 8.2, 0.15, "choir")
    for index, moment in enumerate((2.4, 8.1, 13.6, 19.2, 26.0, 33.4, 40.8, 47.5)):
        _hit(buffer, moment, 86 + (index + variation) % 4, 0.28, 0.06, "glass")
    return buffer


def _trail(variation: int) -> np.ndarray:
    """Caminhada em 4/4, corda dedilhada e passo leve, modo dórico."""
    beat = 60.0 / 92
    bars = 16
    buffer = _blank(bars * 4 * beat + 1)
    motifs = (
        (0, 1, 2, 1, 0, -1, 0, 2, 3, 2, 1, 0, 2, 1, 0, -1),
        (2, 3, 4, 2, 1, 0, 1, 2, 0, 2, 3, 1, 0, -1, 0, 2),
        (0, 2, 1, 0, 4, 3, 2, 1, 0, 1, 2, 4, 2, 1, 0, 0),
    )
    roots = (62, 60, 57, 65)
    motif = motifs[variation]
    cursor = 0.1
    step = 0
    for bar in range(bars):
        root = roots[(bar // 4 + variation) % len(roots)]
        for place in range(4):
            degree = motif[step % len(motif)]
            step += 1
            if not (place == 3 and bar % 4 == 3):
                _hit(buffer, cursor, _pc(DORIAN, root, degree), beat * 0.85, 0.22, "pluck")
            if place in {0, 2}:
                _hit(buffer, cursor, 90, beat * 0.12, 0.07, "drum")
            if place == 0:
                _hit(buffer, cursor, root - 24, beat * 1.4, 0.12, "pluck")
            cursor += beat
    return buffer


def _atelier(variation: int) -> np.ndarray:
    """Flauta bem espaçada. O silêncio faz parte da música."""
    buffer = _blank(54)
    tunes = (
        (0, 4, 2, 7, 4, 2, 0, 4),
        (4, 2, 0, 4, 7, 4, 2, 0),
        (2, 0, 4, 2, 7, 4, 0, 2),
    )
    gaps = (4.6, 5.2, 3.8, 6.0, 4.2, 5.5, 4.8, 5.0)
    cursor = 1.2
    for index, degree in enumerate(tunes[variation]):
        _hit(buffer, cursor, _pc(PENTA, 69, degree), 2.4, 0.24, "flute")
        if index % 2 == 0:
            _hit(buffer, cursor, 57, 3.2, 0.05, "pad")
        cursor += gaps[index]
    return buffer


def _bridge(variation: int) -> np.ndarray:
    """Saltos curtos, em grupos, com descanso. Não é uma frase ligada."""
    beat = 60.0 / 132
    buffer = _blank(46)
    motifs = (
        (0, 0, 2, None, 4, 4, 2, None),
        (4, 2, 0, None, 2, 4, 7, None),
        (0, 4, 7, None, 4, 2, 0, None),
    )
    motif = motifs[variation]
    cursor = 0.12
    step = 0
    root = 65 + variation * 2
    while cursor < 44:
        degree = motif[step % len(motif)]
        step += 1
        if degree is not None:
            _hit(buffer, cursor, _pc(MAJOR, root, degree), beat * 0.28, 0.2, "wood")
        if step % 8 == 1:
            _hit(buffer, cursor, 140, beat * 0.08, 0.06, "drum")
        cursor += beat * (0.5 if degree is not None else 1.25)
    return buffer


def _forge(variation: int) -> np.ndarray:
    """Ostinato de cinco batidas. Só tônica e quinta, sem melodia passeando."""
    buffer = _blank(48)
    pattern = (0.34, 0.34, 0.34, 0.34, 0.62)
    pitches = (0, 0, 4, 0, 0) if variation == 0 else (0, 4, 0, 0, 4) if variation == 1 else (4, 0, 0, 4, 0)
    cursor = 0.2
    cycle = 0
    while cursor < 46:
        for index, gap in enumerate(pattern):
            degree = pitches[index]
            extra = 12 if variation == 2 and cycle % 4 == 3 and index == 2 else 0
            _hit(buffer, cursor, _pc(MINOR_PENTA, 43, degree) + extra, 0.22, 0.24, "wood")
            if index == 4:
                _hit(buffer, cursor, 58, 0.08, 0.05, "bell")
            cursor += gap
        cycle += 1
        if cycle % 8 == 0:
            cursor += 0.35
    return buffer


def _clearing(variation: int) -> np.ndarray:
    """Bordão aberto, uma frase de flauta e depois o passarinho responde."""
    buffer = _blank(50)
    drone = 64 if variation == 0 else 67 if variation == 1 else 62
    _hit(buffer, 0.2, drone - 12, 48, 0.1, "choir")
    _hit(buffer, 0.2, drone - 5, 48, 0.07, "choir")
    calls = (
        (0, 2, 4, 2),
        (4, 2, 0, 2),
        (2, 4, 7, 4),
    )
    cursor = 1.0
    for _round in range(6):
        for degree in calls[variation]:
            _hit(buffer, cursor, _pc((0, 2, 4, 6, 7, 9, 11), drone, degree), 0.7, 0.18, "flute")
            cursor += 0.85
        cursor += 0.45
        for bird in range(3):
            _hit(buffer, cursor, drone + 12 + bird * 2 + variation, 0.16, 0.05, "flute")
            cursor += 0.38
        cursor += 1.3
    return buffer


def _station(variation: int) -> np.ndarray:
    """Pulso igual de trem e um motivo de três notas, que muda no meio."""
    buffer = _blank(48)
    gap = 0.52
    motifs = (
        (0, 0, 1, 0, 0, 1, 0, 3),
        (0, 1, 0, 3, 1, 0, 0, 1),
        (3, 0, 1, 0, 0, 3, 1, 0),
    )
    cursor = 0.15
    step = 0
    while cursor < 46.5:
        _hit(buffer, cursor, 78, 0.14, 0.14, "drum")
        if step % 2 == 0:
            degree = motifs[variation][(step // 2) % 8]
            tonic = 55 if cursor < 24 else 58
            _hit(buffer, cursor, _pc(MINOR_PENTA, tonic, degree), 0.34, 0.16, "wood")
        step += 1
        cursor += gap
    return buffer


def _market(variation: int) -> np.ndarray:
    """Dança em 6/8, palheta, mais viva que o resto do vale."""
    beat = 60.0 / 108
    bars = 18
    buffer = _blank(bars * 6 * beat * 0.5 + 1.2)
    motifs = (
        (0, 2, 4, 2, 5, 4, 2, 0, 2, 4, 5, 4),
        (4, 5, 4, 2, 0, 2, 4, 5, 7, 5, 4, 2),
        (0, 4, 2, 5, 4, 2, 0, 2, 4, 7, 5, 4),
    )
    roots = (58, 63, 60, 65)
    motif = motifs[variation]
    cursor = 0.1
    step = 0
    for bar in range(bars):
        root = roots[(bar // 3 + variation) % len(roots)]
        for place in range(6):
            degree = motif[step % len(motif)]
            step += 1
            _hit(buffer, cursor, _pc(MIXO, root, degree), beat * 0.42, 0.18, "reed")
            if place in {0, 3}:
                _hit(buffer, cursor, root - 12, beat * 0.9, 0.1, "soft")
            cursor += beat * 0.5
    return buffer


def _castle(variation: int) -> np.ndarray:
    """Coral lento. Um acorde de cada vez, sem percussão."""
    buffer = _blank(56)
    hymns = (
        ((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62), (60, 64, 67)),
        ((62, 65, 69), (58, 62, 65), (55, 58, 62), (57, 60, 64), (62, 65, 69)),
        ((65, 69, 72), (62, 65, 69), (57, 60, 65), (60, 64, 67), (65, 69, 72)),
    )
    for index, notes in enumerate(hymns[variation] * 2):
        for note in notes:
            _hit(buffer, 0.4 + index * 6.6, note - 12, 6.2, 0.16, "choir")
        _hit(buffer, 0.8 + index * 6.6, notes[-1], 3.4, 0.08, "flute")
    return buffer


def _title(variation: int) -> np.ndarray:
    beat = 60.0 / 76
    bars = 14
    buffer = _blank(bars * 3 * beat + 1)
    motifs = (
        (0, 2, 4, 2, 0, 4),
        (4, 2, 0, 2, 4, 7),
        (0, 4, 7, 4, 2, 0),
    )
    cursor = 0.2
    step = 0
    motif = motifs[variation]
    for bar in range(bars):
        root = (60, 65, 67, 64)[(bar // 2 + variation) % 4]
        for _place in range(3):
            degree = motif[step % len(motif)]
            step += 1
            _hit(buffer, cursor, _pc(MAJOR, root, degree), beat * 1.3, 0.18, "bell")
            cursor += beat
    return buffer


def _map(variation: int) -> np.ndarray:
    beat = 60.0 / 104
    bars = 14
    buffer = _blank(bars * 4 * beat + 1)
    motifs = (
        (0, 2, 4, 7, 4, 2, 0, 4),
        (4, 7, 9, 7, 4, 2, 4, 0),
        (0, 4, 2, 7, 4, 9, 7, 4),
    )
    cursor = 0.12
    step = 0
    motif = motifs[variation]
    for bar in range(bars):
        root = (67, 64, 60, 65)[(bar // 2 + variation) % 4]
        for place in range(4):
            if place != 3:
                degree = motif[step % len(motif)]
                step += 1
                _hit(buffer, cursor, _pc(MAJOR, root, degree), beat * 0.7, 0.2, "pluck")
            if place == 0:
                _hit(buffer, cursor, root - 24, beat * 1.5, 0.1, "soft")
            cursor += beat
    return buffer


def _victory(variation: int) -> np.ndarray:
    buffer = _blank(8)
    notes = (60, 64, 67, 72, 76, 79, 84) if variation == 0 else (64, 67, 72, 76, 79, 84, 88)
    for index, note in enumerate(notes):
        _hit(buffer, 0.12 + index * 0.28, note, 0.45, 0.22, "glass")
    return buffer


def _vale(variation: int) -> np.ndarray:
    beat = 60.0 / 100
    buffer = _blank(36)
    motif = (0, 2, 4, 2, 0, 3, 2, 0) if variation != 1 else (4, 2, 0, 2, 4, 7, 4, 2)
    cursor = 0.1
    for step in range(48):
        degree = motif[step % len(motif)]
        root = 60 + (5 if step > 24 else 0)
        _hit(buffer, cursor, _pc(PENTA, root, degree), beat * 0.8, 0.2, "marimba")
        cursor += beat
    return buffer


def _murmur(seed: int, duration: float, volume: float, rate: float) -> np.ndarray:
    count = max(1, int(SR * duration))
    white = np.random.default_rng(seed).standard_normal(count).astype(np.float32)
    blend = min(0.45, max(0.01, rate))
    kernel_len = min(count, max(8, int(4 / blend)))
    steps = np.arange(kernel_len, dtype=np.float32)
    kernel = (1.0 - blend) ** steps
    kernel /= float(kernel.sum()) or 1.0
    out = np.convolve(white, kernel, mode="full")[:count].astype(np.float32)
    fade = min(count // 2, int(SR * 0.08)) or 1
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out * volume


def place_in_space(mono: np.ndarray, kind: str) -> np.ndarray:
    """Abre um pouco o estéreo sem tirar o centro, para caixinhas de TV."""
    delay = {
        "river": 320, "portal": 260, "castle": 280, "clearing": 340,
        "atelier": 240, "market": 140, "station": 90, "forge": 70,
    }.get(kind, 180)
    delayed = np.zeros_like(mono)
    if delay < len(mono):
        delayed[delay:] = mono[:-delay] * 0.2
    left = mono + delayed
    right = mono * 0.96 + np.roll(delayed, max(1, delay // 3))
    return np.column_stack((left, right)).astype(np.float32)


def _mix(buffer: np.ndarray, samples: np.ndarray, start: int) -> None:
    end = min(len(buffer), start + len(samples))
    if start >= len(buffer) or end <= start:
        return
    buffer[start:end] += samples[: end - start]
