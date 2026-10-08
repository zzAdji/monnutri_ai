"""Du repas (liste d'elements + grammes) aux nutriments et au feu F1 (S09 -> S13)."""
from __future__ import annotations

from dataclasses import dataclass

from ..models import Condition, Food, Nutrients, ScanItem
from ..scoring.glyco_tension import F1Evaluation, F1Result, evaluate_meal, score_meal


def meal_nutrients(items: list[ScanItem], foods: dict[str, Food]) -> Nutrients:
    total = Nutrients()
    for it in items:
        total = total + foods[it.food_id].per_100g.scaled(it.grams / 100.0)
    return total


@dataclass(frozen=True)
class HiddenSource:
    tag: str                 # cle du registre (config.hidden_sodium.registry)
    contribution_mg: float   # sodium apporte par les ingredients portant ce tag
    food_ids: tuple[str, ...]


def hidden_sodium_report(items: list[ScanItem], foods: dict[str, Food]) -> list[HiddenSource]:
    """Sodium apporte, par source cachee (tag), trie par contribution decroissante.

    Un ingredient portant plusieurs tags est compte dans chacun (les contributions ne s'additionnent donc pas forcement).
    """
    acc: dict[str, list] = {}
    for it in items:
        food = foods[it.food_id]
        mg = food.per_100g.sodium_mg * it.grams / 100.0
        for tag in food.hidden_sodium_sources:
            entry = acc.setdefault(tag, [0.0, []])
            entry[0] += mg
            if it.food_id not in entry[1]:
                entry[1].append(it.food_id)
    out = [HiddenSource(t, v[0], tuple(sorted(v[1]))) for t, v in acc.items()]
    return sorted(out, key=lambda h: (-h.contribution_mg, h.tag))


def meal_hidden_sodium(items: list[ScanItem], foods: dict[str, Food], cfg: dict | None = None) -> tuple[str, ...]:
    """Sources a signaler. Avec cfg : seulement celles dont la contribution atteint hidden_sodium.min_contribution_mg
    (regle de reference). Sans cfg : toutes les sources presentes (ancien comportement)."""
    report = hidden_sodium_report(items, foods)
    if cfg is not None:
        return significant_tags({h.tag: h.contribution_mg for h in report}, cfg)
    return tuple(sorted(h.tag for h in report))


def significant_tags(contributions_mg: dict[str, float], cfg: dict) -> tuple[str, ...]:
    """Regle pure (facile a porter) : une source est signalee si sa contribution >= hidden_sodium.min_contribution_mg."""
    floor = cfg["hidden_sodium"]["min_contribution_mg"]
    return tuple(sorted(t for t, mg in contributions_mg.items() if mg >= floor))


def meal_f1(items: list[ScanItem], foods: dict[str, Food], condition: Condition, cfg: dict) -> F1Result:
    return score_meal(meal_nutrients(items, foods), condition, cfg, meal_hidden_sodium(items, foods, cfg))


def items_to_confirm(items: list[ScanItem], threshold: float) -> list[ScanItem]:
    """Elements 'a confirmer' : confiance sous le seuil et pas deja confirmes par l'utilisateur."""
    return [i for i in items if not i.confirmed and i.confidence < threshold]


def units_to_grams(quantity: float, unit: str, table: dict) -> float:
    if unit in ("g", "gramme", "grammes"):
        return quantity
    return quantity * table["units_g"][unit]


def meal_gaps(items: list[ScanItem], foods: dict[str, Food]) -> frozenset[str]:
    """Nutriments inconnus du repas : un seul ingredient au nutriment inconnu rend le total inconnu."""
    gaps: set[str] = set()
    for it in items:
        gaps |= set(foods[it.food_id].gaps)
    return frozenset(gaps)


def meal_evaluation(items: list[ScanItem], foods: dict[str, Food], condition: Condition, cfg: dict) -> F1Evaluation:
    """Feu F1 tenant compte des nutriments inconnus (a utiliser des que la base contient des lacunes)."""
    return evaluate_meal(meal_nutrients(items, foods), meal_gaps(items, foods), condition, cfg, meal_hidden_sodium(items, foods, cfg))
