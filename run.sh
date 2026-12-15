#!/bin/sh
cd "$(dirname "$0")"
export SDL_VIDEO_CENTERED=1
export PYTHONUNBUFFERED=1
exec python3 main.py "$@"
