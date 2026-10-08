"""Chargement de la configuration (seuils, poids). Aucune valeur de sante n'est codee en dur."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "thresholds.json"


def load_config(path: str | Path | None = None) -> dict:
    with open(path or DEFAULT_PATH, encoding="utf-8") as f:
        return json.load(f)
