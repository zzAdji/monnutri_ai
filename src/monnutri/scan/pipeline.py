"""Pipeline de scan : image -> backend de vision (interchangeable) -> lecture robuste -> aliments connus -> F1.

Le backend est une interface : API multimodale aujourd'hui, modele propre demain (meme interface, meme evaluation).
Mode OMBRE : un second pipeline tourne en parallele sans jamais etre montre a l'utilisateur.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

from ..meal.composition import items_to_confirm, meal_evaluation, meal_nutrients
from ..models import Condition, Food, Light, Nutrients, ScanItem
from ..search.food_search import FoodIndex
from .prompts import build_prompt
from .schema import parse_model_output


class VisionBackend(Protocol):
    def analyze(self, image: bytes, prompt: str) -> str: ...


@dataclass
class ScanOutcome:
    ok: bool
    is_food: bool = True
    items: list[ScanItem] = field(default_factory=list)
    to_confirm: list[ScanItem] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)
    nutrients: Nutrients = field(default_factory=Nutrients)
    light: Light | None = None
    reason_codes: list[str] = field(default_factory=list)
    latency_ms: float = 0.0
    error: str | None = None
    fallback: str | None = None          # MANUAL_ENTRY | NOT_FOOD
    f1_status: str | None = None         # complete | partial | not_evaluated (nutriments inconnus)
    unevaluated: list[str] = field(default_factory=list)


class ScanPipeline:
    def __init__(self, backend: VisionBackend, foods: dict[str, Food], cfg: dict, portion_table: dict,
                 strategy: str = "B", confirm_threshold: float = 0.75, min_match_score: float = 0.7,
                 clock: Callable[[], float] = time.perf_counter):
        self.backend, self.foods, self.cfg, self.table = backend, foods, cfg, portion_table
        self.strategy, self.threshold, self.min_match = strategy, confirm_threshold, min_match_score
        self.index = FoodIndex(foods)
        self.clock = clock

    def scan(self, image: bytes, condition: Condition) -> ScanOutcome:
        prompt = build_prompt(self.strategy, list(self.foods.values()))
        t0 = self.clock()
        try:
            raw = self.backend.analyze(image, prompt)
        except Exception:  # reseau, delai depasse, quota... : jamais de plantage, bascule manuelle
            return ScanOutcome(False, latency_ms=(self.clock() - t0) * 1000, error="BACKEND_ERROR", fallback="MANUAL_ENTRY")
        latency = (self.clock() - t0) * 1000

        parsed = parse_model_output(raw, set(self.foods), self.table["max_plausible_grams"])
        if not parsed.ok:
            return ScanOutcome(False, latency_ms=latency, error=parsed.error, fallback="MANUAL_ENTRY")
        if not parsed.is_food:
            return ScanOutcome(True, is_food=False, latency_ms=latency, fallback="NOT_FOOD")

        items: list[ScanItem] = []
        unresolved: list[str] = []
        for d in parsed.detections:
            conf, fid = d.confidence, d.food_id
            if fid is None:
                matches = self.index.search(d.label, limit=1, min_score=self.min_match)
                if not matches:
                    unresolved.append(d.label)
                    continue
                fid, conf = matches[0].food.id, min(conf, matches[0].score)
            grams = d.grams
            if grams is None:  # portion inconnue -> valeur par defaut + a confirmer
                food = self.foods[fid]
                grams = food.default_portion_g if food.default_portion_g else float(self.table["default_grams_by_category"].get(food.category, 100))
                conf = min(conf, self.threshold - 0.01)
            items.append(ScanItem(fid, grams, conf, False, d.label))

        outcome = ScanOutcome(True, items=items, unresolved=unresolved, latency_ms=latency,
                              to_confirm=items_to_confirm(items, self.threshold))
        if items:
            ev = meal_evaluation(items, self.foods, condition, self.cfg)
            outcome.nutrients = meal_nutrients(items, self.foods)
            outcome.f1_status, outcome.unevaluated = ev.status, list(ev.unevaluated)
            if ev.result is not None:
                outcome.light, outcome.reason_codes = ev.result.light, [r.code for r in ev.result.reasons]
        return outcome


@dataclass
class ShadowRecord:
    primary_ids: frozenset[str]
    shadow_ids: frozenset[str] | None
    primary_light: Light | None
    shadow_light: Light | None
    shadow_error: bool
    primary_ms: float
    shadow_ms: float | None


class ShadowRunner:
    """Execute le pipeline principal (montre a l'utilisateur) ET le pipeline en ombre (jamais montre)."""

    def __init__(self, primary: ScanPipeline, shadow: ScanPipeline):
        self.primary, self.shadow = primary, shadow
        self.records: list[ShadowRecord] = []

    def scan(self, image: bytes, condition: Condition) -> ScanOutcome:
        out = self.primary.scan(image, condition)
        try:
            sh = self.shadow.scan(image, condition)
            err = not sh.ok
            self.records.append(ShadowRecord(frozenset(i.food_id for i in out.items), frozenset(i.food_id for i in sh.items),
                                             out.light, sh.light, err, out.latency_ms, sh.latency_ms))
        except Exception:  # l'ombre ne doit JAMAIS affecter l'utilisateur
            self.records.append(ShadowRecord(frozenset(i.food_id for i in out.items), None, out.light, None, True,
                                             out.latency_ms, None))
        return out


def summarize_shadow(records: list[ShadowRecord]) -> dict:
    ok = [r for r in records if not r.shadow_error and r.shadow_ids is not None]
    if not ok:
        return {"n": len(records), "n_comparable": 0}
    both_light = [r for r in ok if r.primary_light and r.shadow_light]
    return {
        "n": len(records), "n_comparable": len(ok), "shadow_error_rate": 1 - len(ok) / len(records),
        "same_items_rate": sum(r.primary_ids == r.shadow_ids for r in ok) / len(ok),
        "light_disagreement_rate": (sum(r.primary_light != r.shadow_light for r in both_light) / len(both_light)) if both_light else None,
        "shadow_greener_than_primary": sum(r.primary_light is Light.RED and r.shadow_light is Light.GREEN for r in both_light),
        "shadow_redder_than_primary": sum(r.primary_light is Light.GREEN and r.shadow_light is Light.RED for r in both_light),
    }
