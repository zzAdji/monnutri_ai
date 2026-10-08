"""Vecteurs de reference AUX LIMITES pour tester la parite d'un port (Dart, etc.) avec le code de reference Python.

Les vecteurs aleatoires attrapent les erreurs grossieres ; les erreurs de port se cachent aux seuils (>= vs >),
aux frontieres de duree (10 / 38 jours) et aux conversions d'unites. Ce script genere ces cas.

Usage : PYTHONPATH=src python tools/golden_boundaries.py [sortie.json]
Format : {"config_version": ..., "f1": [...], "needs": [...], "alerts": {...}, "hidden_sodium": [...]}
Chaque cas contient `input` et `expected`, calcules par le code de reference.
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta

from monnutri.config import load_config
from monnutri.meal.composition import significant_tags
from monnutri.models import ActivityReport, Condition, Nutrients, UserProfile
from monnutri.safety.health_alerts import check_blood_pressure, check_glycemia
from monnutri.scoring.glyco_tension import evaluate_meal, score_meal
from monnutri.scoring.needs import daily_calorie_budget, effective_activity_factor

EPS = 0.01
TODAY = date(2026, 10, 1)


def f1_cases(cfg: dict) -> list[dict]:
    cases = []
    metrics = {"carbs_g": "carbs_g", "sugars_g": "sugars_g", "sodium_mg": "sodium_mg", "sat_fat_g": "sat_fat_g"}
    for cond in Condition:
        for key in metrics:
            for level in ("orange", "red"):
                t = cfg["f1"][key][level]
                for v in (t - EPS, t, t + EPS):
                    n = {key: v, "fiber_g": 10.0}   # fibres suffisantes : on isole la regle testee
                    cases.append(_f1_case(cond, n, cfg))
    lf = cfg["f1"]["low_fiber"]
    for carbs in (lf["min_carbs_g"] - EPS, lf["min_carbs_g"], lf["min_carbs_g"] + EPS):
        for fiber in (lf["min_fiber_g"] - EPS, lf["min_fiber_g"], lf["min_fiber_g"] + EPS):
            for cond in Condition:
                cases.append(_f1_case(cond, {"carbs_g": carbs, "fiber_g": fiber}, cfg))
    return cases


def _f1_case(cond: Condition, nutrients: dict, cfg: dict) -> dict:
    r = score_meal(Nutrients(**nutrients), cond, cfg)
    return {"input": {"condition": cond.value, "nutrients": nutrients},
            "expected": {"light": r.light.value, "reasons": sorted(x.code for x in r.reasons)}}


def needs_cases(cfg: dict) -> list[dict]:
    cases = []
    ages_ago = [0, 10, 11, 24, 38, 39, 200]
    for sex, weight, height, age in (("female", 75, 165, 45), ("male", 80, 180, 30), ("female", 40, 145, 70), ("male", 50, 160, 80)):
        for goal in ("maintain", "lose"):
            for level in (None, "sedentary", "moderate", "active"):
                for ago in ([None] if level is None else ages_ago):
                    p = UserProfile("u", age, sex, weight, height, Condition.OTHER, goal)
                    rep = None if level is None else ActivityReport(level, TODAY - timedelta(days=ago))
                    cases.append({"input": {"sex": sex, "age": age, "weight_kg": weight, "height_cm": height, "goal": goal,
                                            "activity_level": level, "answered_days_ago": ago, "today": TODAY.isoformat()},
                                  "expected": {"factor": effective_activity_factor(rep, TODAY, cfg),
                                               "budget_kcal": daily_calorie_budget(p, rep, TODAY, cfg)}})
    return cases


def alert_cases(cfg: dict) -> dict:
    gl = []
    low = cfg["alerts"]["glycemia_low_g_per_l"]
    for unit, vals in (("g/L", [low - EPS, low, low + EPS, 0.5, 1.2]), ("mg/dL", [69, 69.99, 70, 70.01, 71]),
                       ("mmol/L", [3.8, 3.88, 3.89, 3.9, 5.0])):
        for v in vals:
            a = check_glycemia(v, unit, cfg)
            gl.append({"input": {"value": v, "unit": unit}, "expected": a.code if a else None})
    sbp, dbp = cfg["alerts"]["bp_systolic_urgent"], cfg["alerts"]["bp_diastolic_urgent"]
    bp = []
    for s in (sbp - 1, sbp, sbp + 1, 120):
        for d in (dbp - 1, dbp, dbp + 1, 80):
            a = check_blood_pressure(s, d, cfg)
            bp.append({"input": {"systolic": s, "diastolic": d}, "expected": a.code if a else None})
    return {"glycemia": gl, "blood_pressure": bp}


def hidden_cases(cfg: dict) -> list[dict]:
    floor = cfg["hidden_sodium"]["min_contribution_mg"]
    out = []
    for mg in (floor - EPS, floor, floor + EPS, 0.0, 1800.0):
        c = {"bouillon_cube": mg, "poisson_fume": floor - 1}
        out.append({"input": {"contributions_mg": c}, "expected": list(significant_tags(c, cfg))})
    return out


def f1_gap_cases(cfg: dict) -> list[dict]:
    """Evaluation F1 avec nutriments INCONNUS (statut complete / partial / not_evaluated) : regle a porter telle quelle."""
    cases = []
    samples = [{"carbs_g": 20.0, "fiber_g": 8.0}, {"carbs_g": 70.0, "fiber_g": 8.0}, {"carbs_g": 100.0, "fiber_g": 8.0},
               {"carbs_g": 20.0, "sodium_mg": 800.0, "fiber_g": 8.0}, {"carbs_g": 20.0, "sodium_mg": 1100.0, "fiber_g": 8.0}]
    gap_sets = [(), ("sodium_mg",), ("sugars_g",), ("sat_fat_g",), ("fiber_g",), ("carbs_g",), ("sodium_mg", "sugars_g", "sat_fat_g"), ("carbs_g", "sodium_mg")]
    for cond in Condition:
        for nut in samples:
            for gaps in gap_sets:
                ev = evaluate_meal(Nutrients(**nut), set(gaps), cond, cfg)
                cases.append({"input": {"condition": cond.value, "nutrients": nut, "gaps": list(gaps)},
                              "expected": {"status": ev.status, "light": ev.result.light.value if ev.result else None,
                                           "reasons": sorted(r.code for r in ev.result.reasons) if ev.result else [], "unevaluated": list(ev.unevaluated)}})
    return cases


def generate() -> dict:
    cfg = load_config()
    return {"config_version": cfg["config_version"], "f1": f1_cases(cfg), "needs": needs_cases(cfg),
            "alerts": alert_cases(cfg), "hidden_sodium": hidden_cases(cfg), "f1_gaps": f1_gap_cases(cfg)}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "golden_boundaries.json"
    data = generate()
    json.dump(data, open(out, "w", encoding="utf-8"), indent=1)
    print(f"{out}: f1={len(data['f1'])} needs={len(data['needs'])} glycemia={len(data['alerts']['glycemia'])} "
          f"bp={len(data['alerts']['blood_pressure'])} hidden={len(data['hidden_sodium'])} f1_gaps={len(data['f1_gaps'])}")
