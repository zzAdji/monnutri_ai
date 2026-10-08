"""Score Glyco-Tension (F1) : feu tricolore par repas, a base de regles, avec les raisons.

Les seuils viennent de config/thresholds.json et sont PROVISOIRES (a valider par un(e) dieteticien(ne)).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..models import Condition, Dish, Light, LIGHT_RANK, Nutrients


@dataclass(frozen=True)
class Reason:
    code: str          # ex. HIGH_SODIUM
    light: Light       # gravite associee
    value: float       # valeur mesuree
    threshold: float   # seuil franchi


@dataclass(frozen=True)
class F1Result:
    light: Light
    reasons: tuple[Reason, ...]
    hidden_sodium: tuple[str, ...] = ()


def _applies(condition: Condition) -> tuple[bool, bool]:
    """(evalue glycemie, evalue tension). 'Autre' : on evalue tout par prudence."""
    return (
        condition in (Condition.DIABETES, Condition.BOTH, Condition.OTHER),
        condition in (Condition.HYPERTENSION, Condition.BOTH, Condition.OTHER),
    )


def _grade(value: float, bounds: dict) -> Light:
    if value >= bounds["red"]:
        return Light.RED
    if value >= bounds["orange"]:
        return Light.ORANGE
    return Light.GREEN


def score_meal(n: Nutrients, condition: Condition, cfg: dict, hidden_sodium: tuple[str, ...] = ()) -> F1Result:
    f1 = cfg["f1"]
    sugar_side, bp_side = _applies(condition)
    reasons: list[Reason] = []

    def add(code: str, value: float, bounds: dict) -> None:
        light = _grade(value, bounds)
        if light is not Light.GREEN:
            reasons.append(Reason(code, light, value, bounds[light.value]))

    if sugar_side:
        add("HIGH_CARBS", n.carbs_g, f1["carbs_g"])
        add("HIGH_SUGARS", n.sugars_g, f1["sugars_g"])
        lf = f1["low_fiber"]
        if n.carbs_g >= lf["min_carbs_g"] and n.fiber_g < lf["min_fiber_g"]:
            reasons.append(Reason("LOW_FIBER", Light.ORANGE, n.fiber_g, lf["min_fiber_g"]))
    if bp_side:
        add("HIGH_SODIUM", n.sodium_mg, f1["sodium_mg"])
        add("HIGH_SAT_FAT", n.sat_fat_g, f1["sat_fat_g"])

    light = max((r.light for r in reasons), key=lambda l: LIGHT_RANK[l], default=Light.GREEN)
    hidden = hidden_sodium if (bp_side and n.sodium_mg >= f1["hidden_sodium_flag_min_mg"]) else ()
    return F1Result(light=light, reasons=tuple(reasons), hidden_sodium=hidden)


def score_dish(dish: Dish, condition: Condition, cfg: dict) -> F1Result:
    return score_meal(dish.nutrients, condition, cfg, tuple(sorted(dish.hidden_sodium_sources)))


# ---------------------------------------------------------------------------------------------
# Evaluation tenant compte des nutriments INCONNUS (sources incompletes : sodium, sucres, ... absents)
# Principe : un nutriment inconnu compte 0 dans le calcul ; un resultat ROUGE reste donc certain (il ne peut qu'empirer),
# mais VERT/ORANGE n'est affirme que si les nutriments DECISIFS de la situation sont connus
# (glucides pour le volet glycemie, sodium pour le volet tension).
# ---------------------------------------------------------------------------------------------
RULE_NUTRIENT = {"HIGH_CARBS": "carbs_g", "HIGH_SUGARS": "sugars_g", "LOW_FIBER": "fiber_g",
                 "HIGH_SODIUM": "sodium_mg", "HIGH_SAT_FAT": "sat_fat_g"}


@dataclass(frozen=True)
class F1Evaluation:
    status: str                      # "complete" | "partial" | "not_evaluated"
    result: F1Result | None          # None si not_evaluated
    unevaluated: tuple[str, ...]     # codes de regles non evaluables (nutriment inconnu)


def evaluate_meal(n: Nutrients, gaps: frozenset[str] | set[str], condition: Condition, cfg: dict,
                  hidden_sodium: tuple[str, ...] = ()) -> F1Evaluation:
    gaps = frozenset(gaps)
    res = score_meal(n, condition, cfg, hidden_sodium)
    sugar_side, bp_side = _applies(condition)
    applicable = []
    if sugar_side:
        applicable += ["HIGH_CARBS", "HIGH_SUGARS", "LOW_FIBER"]
    if bp_side:
        applicable += ["HIGH_SODIUM", "HIGH_SAT_FAT"]
    unevaluated = tuple(c for c in applicable if RULE_NUTRIENT[c] in gaps)
    if not unevaluated:
        return F1Evaluation("complete", res, ())
    if res.light is Light.RED:
        return F1Evaluation("partial", res, unevaluated)             # rouge certain
    decisive = ("HIGH_CARBS" if sugar_side else None, "HIGH_SODIUM" if bp_side else None)
    if any(c in unevaluated for c in decisive if c):
        return F1Evaluation("not_evaluated", None, unevaluated)
    return F1Evaluation("partial", res, unevaluated)
