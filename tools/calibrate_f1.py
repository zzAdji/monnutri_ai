"""Compare les seuils F1 provisoires aux recettes du guide ivoirien (écrites POUR des patients diabétiques, hypertendus, obèses ou VIH+).

Usage : PYTHONPATH=src python tools/calibrate_f1.py
Un seuil qui classe ROUGE la majorité des recettes d'un guide clinique est probablement mal calibré (ou mal exprimé : grammes absolus
au lieu d'une part de l'énergie du repas). Ce script ne modifie AUCUN seuil : il produit la preuve à soumettre au/à la diététicien(ne).
"""
from __future__ import annotations

import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from monnutri.config import load_config
from monnutri.models import Condition, Nutrients
from monnutri.scoring.glyco_tension import evaluate_meal

ROOT = Path(__file__).resolve().parents[1]


def analyse() -> dict:
    cfg = load_config()
    base = json.load(open(ROOT / "data" / "sources" / "foodbase_cm_v0.1.json", encoding="utf-8"))
    by_group: dict[str, list[dict]] = defaultdict(list)
    for d in base["dishes"]:
        by_group[d["extras"]["target_group"]].append(d)
    out: dict = {"thresholds": {k: cfg["f1"][k] for k in ("carbs_g", "sodium_mg")}, "groups": {}}
    for g, ds in by_group.items():
        carbs = [d["nutrients_per_portion"]["carbs_g"] for d in ds]
        na = [d["nutrients_per_portion"]["sodium_mg"] for d in ds]
        share = [4 * d["nutrients_per_portion"]["carbs_g"] / d["nutrients_per_portion"]["kcal"] * 100 for d in ds]
        res = {}
        for cond in (Condition.DIABETES, Condition.HYPERTENSION):
            c = Counter()
            for d in ds:
                n = Nutrients(**d["nutrients_per_portion"])
                ev = evaluate_meal(n, set(d["nutrient_gaps"]), cond, cfg)
                c[ev.result.light.value if ev.result else "non évalué"] += 1
            res[cond.value] = dict(c)
        out["groups"][g] = {"n": len(ds), "carbs_g": [min(carbs), st.median(carbs), max(carbs)], "carbs_energy_pct": [round(min(share)), round(st.median(share)), round(max(share))],
                            "sodium_mg": [min(na), st.median(na), max(na)], "f1": res}
    return out


if __name__ == "__main__":
    r = analyse()
    print("Seuils provisoires :", r["thresholds"])
    for g, v in r["groups"].items():
        print(f"\n{g} (n={v['n']}) : glucides g min/méd/max {v['carbs_g']} = {v['carbs_energy_pct']} % de l'énergie ; sodium mg {v['sodium_mg']}")
        for cond, c in v["f1"].items():
            print(f"   F1 {cond:13}: {c}")
