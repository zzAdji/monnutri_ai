"""Evaluation rejouable du scan photo (protocole d'evaluation v1).

Entree : un CSV de predictions, une ligne par photo, colonnes :
  photo_id, dish_id_truth, difficulty, dish_id_pred_top1, dish_id_pred_top3 (separes par '|'),
  mass_truth_g, mass_pred_g, f1_truth, f1_pred, confidence, latency_ms, cost, error_flag
Hors perimetre : dish_id_truth = '__none__' (pas de nourriture) ou '__unknown__' (plat absent de la base) ;
le systeme doit alors predire 'unknown'.

Usage : python -m monnutri.vision.eval_scan predictions.csv
"""
from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict

OUT_OF_SCOPE = {"__none__", "__unknown__"}
UNKNOWN_PRED = "unknown"


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _f(x: str) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def summarize(rows: list[dict]) -> dict:
    in_scope = [r for r in rows if r["dish_id_truth"] not in OUT_OF_SCOPE and not r.get("error_flag")]
    oos = [r for r in rows if r["dish_id_truth"] in OUT_OF_SCOPE]
    out: dict = {"n_rows": len(rows), "n_in_scope": len(in_scope), "n_out_of_scope": len(oos)}

    def hit1(r): return r["dish_id_pred_top1"] == r["dish_id_truth"]
    def hit3(r): return r["dish_id_truth"] in (r.get("dish_id_pred_top3") or "").split("|")

    if in_scope:
        out["top1"] = sum(hit1(r) for r in in_scope) / len(in_scope)
        out["top3"] = sum(hit3(r) for r in in_scope) / len(in_scope)

    # Portion : erreur relative moyenne sur la masse
    errs = []
    for r in in_scope:
        t, p = _f(r.get("mass_truth_g")), _f(r.get("mass_pred_g"))
        if t and p is not None and t > 0:
            errs.append((p - t) / t)
    if errs:
        out["mass_mape"] = sum(abs(e) for e in errs) / len(errs)
        out["mass_bias"] = sum(errs) / len(errs)  # >0 : surestime ; <0 : sous-estime

    # Impact sante : desaccord sur le feu F1 et ERREURS GRAVES (rouge classe vert)
    with_f1 = [r for r in in_scope if r.get("f1_truth") and r.get("f1_pred")]
    if with_f1:
        out["f1_disagreement"] = sum(r["f1_truth"] != r["f1_pred"] for r in with_f1) / len(with_f1)
        out["severe_errors"] = sum(r["f1_truth"] == "red" and r["f1_pred"] == "green" for r in with_f1)
        out["severe_error_rate"] = out["severe_errors"] / len(with_f1)

    # Hors perimetre : le systeme doit dire 'unknown' au lieu d'inventer un plat
    if oos:
        out["oos_flagged_rate"] = sum(r["dish_id_pred_top1"] == UNKNOWN_PRED for r in oos) / len(oos)

    lat = [v for v in (_f(r.get("latency_ms")) for r in rows) if v is not None]
    if lat:
        out["latency_p50_ms"], out["latency_p95_ms"] = percentile(lat, 0.5), percentile(lat, 0.95)
    cost = [v for v in (_f(r.get("cost")) for r in rows) if v is not None]
    if cost:
        out["cost_per_scan"] = sum(cost) / len(cost)
    out["failure_rate"] = sum(1 for r in rows if r.get("error_flag")) / len(rows) if rows else 0.0

    # Par difficulte
    by_diff: dict[str, list[dict]] = defaultdict(list)
    for r in in_scope:
        by_diff[r.get("difficulty") or "standard"].append(r)
    out["top1_by_difficulty"] = {d: sum(hit1(r) for r in rs) / len(rs) for d, rs in sorted(by_diff.items())}
    return out


def choose_confidence_threshold(rows: list[dict], target_precision: float = 0.95) -> float | None:
    """Plus petit seuil de confiance au-dela duquel les predictions top-1 sont justes >= target_precision.

    Les elements sous ce seuil sont marques 'a confirmer' dans l'app. A calculer sur le jeu de DEVELOPPEMENT,
    puis a verifier sur le jeu de TEST.
    """
    pairs = [(_f(r.get("confidence")), r["dish_id_pred_top1"] == r["dish_id_truth"])
             for r in rows if r["dish_id_truth"] not in OUT_OF_SCOPE and _f(r.get("confidence")) is not None]
    for thr in sorted({c for c, _ in pairs}):
        kept = [ok for c, ok in pairs if c >= thr]
        if kept and sum(kept) / len(kept) >= target_precision:
            return thr
    return None


if __name__ == "__main__":
    rows = load_rows(sys.argv[1])
    for k, v in summarize(rows).items():
        print(f"{k}: {v}")
    print("confidence_threshold:", choose_confidence_threshold(rows))
