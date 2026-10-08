"""Chargement des plats depuis JSON (la vraie base validee remplacera data/sample_dishes.json)."""
from __future__ import annotations

import json
from pathlib import Path

from .models import Dish, Nutrients

DEFAULT_DISHES = Path(__file__).resolve().parents[2] / "data" / "sample_dishes.json"


def load_dishes(path: str | Path | None = None) -> list[Dish]:
    with open(path or DEFAULT_DISHES, encoding="utf-8") as f:
        raw = json.load(f)
    dishes = []
    for d in raw["dishes"]:
        dishes.append(
            Dish(
                id=d["id"],
                name=d["name"],
                nutrients=Nutrients(**d["nutrients"]),
                tags=frozenset(d.get("tags", [])),
                hidden_sodium_sources=frozenset(d.get("hidden_sodium_sources", [])),
                water_rich=d.get("water_rich", False),
                availability=d.get("availability", 1.0),
                prep_minutes=d.get("prep_minutes", 30),
                synthetic=d.get("synthetic", False),
            )
        )
    return dishes


DEFAULT_FOODS = Path(__file__).resolve().parents[2] / "data" / "sample_foods.json"
DEFAULT_UNITS = Path(__file__).resolve().parents[2] / "data" / "portion_units.json"


def load_foods(path: str | Path | None = None) -> dict:
    from .models import Food
    with open(path or DEFAULT_FOODS, encoding="utf-8") as f:
        raw = json.load(f)
    return {
        d["id"]: Food(
            id=d["id"], name=d["name"], per_100g=Nutrients(**d["per_100g"]), category=d.get("category", "other"),
            synonyms=frozenset(d.get("synonyms", [])), tags=frozenset(d.get("tags", [])),
            hidden_sodium_sources=frozenset(d.get("hidden_sodium_sources", [])), synthetic=d.get("synthetic", False),
        )
        for d in raw["foods"]
    }


def load_portion_table(path: str | Path | None = None) -> dict:
    with open(path or DEFAULT_UNITS, encoding="utf-8") as f:
        return json.load(f)
