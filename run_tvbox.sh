#!/bin/sh
# TV Box Armbian: 4x Cortex-A53 1.5 GHz, 1 GB RAM DDR3.
cd "$(dirname "$0")"
export SDL_VIDEO_CENTERED=1
export PYTHONUNBUFFERED=1
export SDL_RENDER_VSYNC=0
export SDL_RENDER_SCALE_QUALITY=0
export LETRARIA_TVBOX=1
export LETRARIA_OFFLINE=1
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MALLOC_ARENA_MAX=2
export PYTHONDONTWRITEBYTECODE=1

if ! command -v python3 >/dev/null 2>&1; then
  echo "Instale Python 3: sudo apt install python3 python3-pip python3-venv python3-pygame"
  exit 1
fi

if ! python3 -c "import pygame, numpy" >/dev/null 2>&1; then
  python3 -m pip install --user -r requirements.txt || {
    echo "Sem roda ARM do pygame-ce. Tentando o pygame da distro..."
    sudo apt install -y python3-pygame python3-numpy || exit 1
  }
fi

if ! command -v espeak-ng >/dev/null 2>&1; then
  echo "Dica: sudo apt install espeak-ng espeak-ng-data fonts-dejavu-core"
  echo "O jogo abre mesmo sem espeak. A voz em MP3 local continua."
fi

# Sem sessão gráfica, tenta o console KMS. Com desktop, o SDL usa X11 ou Wayland.
if [ -z "$DISPLAY" ] && [ -z "$WAYLAND_DISPLAY" ]; then
  export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-kmsdrm}"
fi
if [ -z "$SDL_AUDIODRIVER" ]; then
  export SDL_AUDIODRIVER=alsa
fi

exec python3 main.py "$@"
