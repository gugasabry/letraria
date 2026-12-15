"""Gera amostras curtas da narradora para escolher voz e velocidade.

Não mexe no catálogo voice/ do jogo. Salva em voice_test/.

Uso:
  python tools/testar_narradora.py
  python tools/testar_narradora.py --voz pt-BR-ThalitaMultilingualNeural --rate 0%
  python tools/testar_narradora.py --abrir
"""

from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "voice_test"

# Frases típicas da narradora (história / UI)
SAMPLES = [
    "Nos Mundos das Letras, as palavras brilhavam em todos os cantos.",
    "Léo encontrou uma trilha de vogais e partiu em busca do Doutor Papaletras.",
    "Muito bem! Vamos para a próxima fase.",
]

# Combinações úteis: evitar rate muito negativo (efeito “bêbada”)
PRESETS = [
    ("francisca_0", "pt-BR-FranciscaNeural", "+0%", "+0Hz"),
    ("francisca_m8", "pt-BR-FranciscaNeural", "-8%", "+0Hz"),
    ("francisca_m12", "pt-BR-FranciscaNeural", "-12%", "+0Hz"),
    ("thalita_0", "pt-BR-ThalitaMultilingualNeural", "+0%", "+0Hz"),
    ("thalita_m5", "pt-BR-ThalitaMultilingualNeural", "-5%", "+0Hz"),
    ("thalita_m8", "pt-BR-ThalitaMultilingualNeural", "-8%", "+0Hz"),
    ("thalita_m12", "pt-BR-ThalitaMultilingualNeural", "-12%", "+0Hz"),
    ("raquel_0", "pt-PT-RaquelNeural", "+0%", "+0Hz"),  # Portugal — só para comparar
]


async def _one(text: str, dest: Path, voice: str, rate: str, pitch: str) -> bool:
    import edge_tts
    from core.voice import _lock_portuguese

    _lock_portuguese()
    tmp = dest.with_suffix(".part")
    try:
        await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(tmp))
        tmp.replace(dest)
        return dest.exists() and dest.stat().st_size > 80
    except Exception as exc:
        print(f"  falhou {dest.name}: {exc}")
        tmp.unlink(missing_ok=True)
        return False


async def generate_presets() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    made: list[Path] = []
    for name, voice, rate, pitch in PRESETS:
        for index, text in enumerate(SAMPLES, 1):
            dest = OUT / f"{name}_s{index}.mp3"
            print(f"gerando {dest.name} …")
            if await _one(text, dest, voice, rate, pitch):
                made.append(dest)
    # índice legível
    lines = [
        "Amostras da narradora (voice_test/)",
        "",
        "Dica: rate muito negativo (ex. -23%, -35%) deixa a voz 'arrastada'.",
        "Prefira voz mais natural em 0% / -5% / -8%.",
        "",
    ]
    for name, voice, rate, pitch in PRESETS:
        lines.append(f"- {name}: {voice}  rate={rate}  pitch={pitch}")
    for index, text in enumerate(SAMPLES, 1):
        lines.append(f"  s{index}: {text}")
    (OUT / "LEIA-ME.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return made


async def generate_custom(voice: str, rate: str, pitch: str) -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    tag = f"custom_{voice.split('-')[2].lower()}_{rate.replace('%', 'p').replace('+', 'p').replace('-', 'm')}"
    made: list[Path] = []
    for index, text in enumerate(SAMPLES, 1):
        dest = OUT / f"{tag}_s{index}.mp3"
        print(f"gerando {dest.name} …")
        if await _one(text, dest, voice, rate, pitch):
            made.append(dest)
    return made


def main() -> int:
    parser = argparse.ArgumentParser(description="Testa vozes da narradora sem refazer o catálogo.")
    parser.add_argument("--voz", default="", help="ex: pt-BR-ThalitaMultilingualNeural")
    parser.add_argument("--rate", default="+0%", help="ex: -8% ou +0%")
    parser.add_argument("--pitch", default="+0Hz", help="ex: +0Hz ou -2Hz")
    parser.add_argument("--abrir", action="store_true", help="Abre a pasta voice_test no Explorer")
    args = parser.parse_args()

    if args.voz:
        made = asyncio.run(generate_custom(args.voz, args.rate, args.pitch))
    else:
        made = asyncio.run(generate_presets())

    print(f"\n{len(made)} arquivos em {OUT}")
    if args.abrir or not args.voz:
        if os.name == "nt":
            subprocess.Popen(["explorer", str(OUT)])
    return 0 if made else 1


if __name__ == "__main__":
    raise SystemExit(main())
