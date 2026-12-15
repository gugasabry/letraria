"""Exporta o banco pedagógico para JSON editável."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data.pedagogical_db import export_content


if __name__ == "__main__":
    path = export_content()
    print(path)
