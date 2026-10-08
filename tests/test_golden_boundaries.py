import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("golden_boundaries", Path(__file__).resolve().parents[1] / "tools" / "golden_boundaries.py")
gb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gb)


def test_generation_is_deterministic_and_complete(cfg):
    a, b = gb.generate(), gb.generate()
    assert a == b and a["config_version"] == cfg["config_version"]
    assert len(a["f1"]) > 100 and len(a["needs"]) > 100 and len(a["alerts"]["glycemia"]) == 15 and len(a["alerts"]["blood_pressure"]) == 16


def test_boundaries_follow_documented_comparison_rules(cfg):
    g = gb.generate()
    def f1(cond, **n):
        n.setdefault("fiber_g", 10.0)
        return next(c for c in g["f1"] if c["input"]["condition"] == cond and c["input"]["nutrients"] == n)["expected"]["light"]
    t = cfg["f1"]["carbs_g"]
    assert f1("diabetes", carbs_g=t["orange"] - 0.01) == "green"
    assert f1("diabetes", carbs_g=t["orange"]) == "orange"          # '>=' : le seuil exact bascule
    assert f1("diabetes", carbs_g=t["red"]) == "red"
    assert f1("hypertension", carbs_g=t["red"]) == "green"          # volet tension : glucides ignores
    gl = {(c["input"]["value"], c["input"]["unit"]): c["expected"] for c in g["alerts"]["glycemia"]}
    assert gl[(70, "mg/dL")] is None and gl[(69.99, "mg/dL")] == "GLYCEMIA_LOW"   # strictement sous 0,70 g/L
    bp = {(c["input"]["systolic"], c["input"]["diastolic"]): c["expected"] for c in g["alerts"]["blood_pressure"]}
    assert bp[(180, 80)] == "BP_URGENT" and bp[(179, 119)] is None and bp[(120, 120)] == "BP_URGENT"
    hs = [c for c in g["hidden_sodium"] if "bouillon_cube" in c["expected"]]
    assert all(c["input"]["contributions_mg"]["bouillon_cube"] >= cfg["hidden_sodium"]["min_contribution_mg"] for c in hs)


def test_activity_decay_boundaries(cfg):
    g = gb.generate()
    def factor(level, ago):
        return next(c for c in g["needs"] if c["input"]["activity_level"] == level and c["input"]["answered_days_ago"] == ago
                    and c["input"]["sex"] == "female" and c["input"]["age"] == 45 and c["input"]["goal"] == "maintain")["expected"]["factor"]
    f = cfg["needs"]["activity_factors"]
    assert factor("active", 10) == f["active"]                        # frontiere : encore frais
    assert f["sedentary"] < factor("active", 11) < f["active"]        # commence a glisser
    assert factor("active", 38) == pytest.approx(f["sedentary"])      # 10 + 28 jours : redevient sedentaire
    assert factor("active", 200) == f["sedentary"]


def test_gap_cases_follow_the_never_false_green_rule(cfg):
    g = gb.generate()
    assert len(g["f1_gaps"]) == 4 * 5 * 8
    for c in g["f1_gaps"]:
        e, i = c["expected"], c["input"]
        if e["status"] == "not_evaluated":
            assert e["light"] is None
        if e["status"] != "complete":
            assert e["unevaluated"]                                       # un statut partiel/non evalue cite toujours la regle concernee
        if i["gaps"] == []:
            assert e["status"] == "complete"
        if i["condition"] in ("hypertension", "both", "other") and "sodium_mg" in i["gaps"] and e["light"] != "red":
            assert e["status"] == "not_evaluated"                         # sodium inconnu : jamais de vert/orange affirme
