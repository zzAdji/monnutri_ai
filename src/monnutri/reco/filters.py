"""Filtres durs : un plat qui en viole un n'est JAMAIS propose. Aucun apprentissage, aucun contournement."""
from __future__ import annotations

from ..models import Dish, Light, UserProfile
from ..scoring.glyco_tension import F1Result, evaluate_meal


def passes_hard_filters(
    dish: Dish,
    profile: UserProfile,
    remaining_kcal: float,
    remaining_sodium_mg: float,
    cfg: dict,
) -> tuple[bool, F1Result]:
    ev = evaluate_meal(dish.nutrients, dish.gaps, profile.condition, cfg, tuple(sorted(dish.hidden_sodium_sources)))
    if ev.status == "not_evaluated":      # donnees insuffisantes : on ne PROUVE pas que le plat est sur -> jamais propose
        return False, F1Result(Light.ORANGE, ())
    f1 = ev.result
    if dish.tags & profile.exclusions:
        return False, f1
    if f1.light is Light.RED:
        return False, f1
    if dish.nutrients.kcal > remaining_kcal:
        return False, f1
    if dish.nutrients.sodium_mg > remaining_sodium_mg:
        return False, f1
    return True, f1
