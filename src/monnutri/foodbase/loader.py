"""Chargement d'une base v1 vers les structures du moteur (Food, Dish). Refuse une base invalide."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..models import Dish, Food, Nutrients
from .validate import Report, validate_base


@dataclass
class FoodBase:
    foods: dict[str, Food]
    dishes: list[Dish]
    units_g: dict[str, float]                 # unites globales (louche, ...)
    dish_units_g: dict[str, dict[str, float]] # unites propres a un plat (ex. boule de fufu)
    base_version: str
    report: Report = field(default_factory=Report)
    id_aliases: dict[str, str] = field(default_factory=dict)   # identifiants retires -> identifiant actuel
    raw: dict[str, dict] = field(default_factory=dict)         # entrees brutes (composants, portions, alternatives...) par identifiant


def build_foodbase(raw: dict, cfg: dict) -> FoodBase:
    report = validate_base(raw, cfg)
    if not report.ok:
        raise ValueError("base invalide :\n- " + "\n- ".join(report.errors))
    foods: dict[str, Food] = {}
    for f in raw["foods"]:
        foods[f["id"]] = Food(
            id=f["id"], name=f["names"]["fr"], per_100g=Nutrients(**f["per_100g"]), category=f["category"],
            synonyms=frozenset([f["names"].get("en")] * bool(f["names"].get("en")) + [s["text"] for s in f.get("synonyms", [])]),
            tags=frozenset(f.get("tags", [])), hidden_sodium_sources=frozenset(f.get("hidden_sodium_sources", [])),
            synthetic=f.get("synthetic", False), gaps=frozenset(f.get("nutrient_gaps", [])),
            default_portion_g=next((p["grams"] for p in f.get("portions", []) if p.get("default")), None),
            portions=tuple((p["id"], p["label_fr"], p["grams"], p["basis"]) for p in f.get("portions", [])))
    dishes: list[Dish] = []
    dish_units: dict[str, dict[str, float]] = {}
    for d in raw["dishes"]:
        if "recipe" in d:
            total = Nutrients()
            hidden: set[str] = set()
            synth = d.get("synthetic", False)
            dgaps: set[str] = set()
            for line in d["recipe"]:
                food = foods[line["food_id"]]
                total = total + food.per_100g.scaled(line["grams"] / 100.0)
                hidden |= food.hidden_sodium_sources
                synth = synth or food.synthetic
                dgaps |= set(food.gaps)      # un ingredient au nutriment inconnu rend le total inconnu
            nutrients = total
        else:
            nutrients, hidden, synth = Nutrients(**d["nutrients_per_portion"]), set(d.get("hidden_sodium_sources", [])), d.get("synthetic", False)
            dgaps = set(d.get("nutrient_gaps", []))
        dishes.append(Dish(id=d["id"], name=d["names"]["fr"], nutrients=nutrients, tags=frozenset(d.get("tags", [])),
                           hidden_sodium_sources=frozenset(hidden), water_rich=d["water_rich"],
                           availability=d["availability"]["score"], prep_minutes=d["prep_minutes"], synthetic=synth,
                           gaps=frozenset(dgaps)))
        if d.get("dish_units"):
            dish_units[d["id"]] = {u["id"]: float(u["grams"]) for u in d["dish_units"]}
    return FoodBase(foods, dishes, {u["id"]: float(u["grams"]) for u in raw.get("units", [])}, dish_units,
                    raw["base_version"], report, dict((raw.get("meta") or {}).get("id_aliases", {})),
                    {x["id"]: x for x in raw["foods"] + raw["dishes"]})


def load_foodbase(path: str | Path, cfg: dict) -> FoodBase:
    return build_foodbase(json.load(open(path, encoding="utf-8")), cfg)
