"""F2 'Mon plat, en mieux' : propose UN petit pas, verifie par recalcul du feu F1 (jamais invente par un LLM)."""
from __future__ import annotations

from dataclasses import dataclass, replace

from ..models import Condition, Food, LIGHT_RANK, Light, ScanItem
from .composition import meal_f1, meal_nutrients

# (code, categorie concernee, facteur) : un cran en moins
REDUCTIONS = [
    ("LESS_SEASONING", "seasoning", 0.5),
    ("LESS_STARCH", "starch", 0.75),
    ("LESS_OIL", "fat", 0.7),
]
VEG_ADD_G = 50.0


@dataclass(frozen=True)
class Adjustment:
    code: str
    food_id: str
    light_before: Light
    light_after: Light
    new_items: tuple[ScanItem, ...]


def _quality(items, foods, condition, cfg):
    r = meal_f1(items, foods, condition, cfg)
    n = meal_nutrients(items, foods)
    return (LIGHT_RANK[r.light], len(r.reasons), n.sodium_mg + n.carbs_g), r


def suggest_adjustment(items: list[ScanItem], foods: dict[str, Food], condition: Condition, cfg: dict) -> Adjustment | None:
    base_key, base = _quality(items, foods, condition, cfg)
    if not base.reasons:
        return None
    candidates: list[tuple[str, str, list[ScanItem]]] = []
    for code, cat, factor in REDUCTIONS:
        for idx, it in enumerate(items):
            if foods[it.food_id].category == cat:
                new = list(items)
                new[idx] = replace(it, grams=it.grams * factor)
                candidates.append((code, it.food_id, new))
    veg_idx = next((i for i, it in enumerate(items) if foods[it.food_id].category == "vegetable"), None)
    if veg_idx is not None:
        new = list(items)
        new[veg_idx] = replace(items[veg_idx], grams=items[veg_idx].grams + VEG_ADD_G)
        candidates.append(("MORE_VEGETABLES", items[veg_idx].food_id, new))
    else:
        vegs = sorted((f for f in foods.values() if f.category == "vegetable"), key=lambda f: (f.per_100g.kcal, f.id))
        if vegs:
            candidates.append(("ADD_VEGETABLES", vegs[0].id, list(items) + [ScanItem(vegs[0].id, 80.0, 1.0, True)]))

    best = None
    for code, fid, new_items in candidates:
        key, res = _quality(new_items, foods, condition, cfg)
        if key < base_key and (best is None or key < best[0]):
            best = (key, Adjustment(code, fid, base.light, res.light, tuple(new_items)))
    return best[1] if best else None
