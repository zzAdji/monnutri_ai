"""Import CSV -> base v1 : pour que le/la dieteticien(ne) remplisse des tableurs plutot que du JSON.

Usage :  python -m monnutri.foodbase.csv_import <dossier_csv> <sortie.json> [base_version]
Fichiers : sources.csv, units.csv, foods.csv, dishes.csv, dish_units.csv (modeles dans data/templates/).
Conventions : listes separees par '|' ; synonymes 'texte' ou 'texte@langue' ; recette 'F001:200|F010:10' ;
booleens oui/non ; virgule ou point decimal acceptes.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from ..config import load_config
from .spec import NUTRIENT_KEYS, SCHEMA_VERSION
from .validate import validate_base


def _rows(path: Path, errors: list[str]):
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [(i + 2, {k.strip(): (v or "").strip() for k, v in row.items() if k}) for i, row in enumerate(csv.DictReader(f))]


def _list(s: str) -> list[str]:
    return [x.strip() for x in s.split("|") if x.strip()]


def _float(s: str, where: str, errors: list[str]) -> float | None:
    try:
        return float(s.replace(",", "."))
    except ValueError:
        errors.append(f"{where}: nombre attendu, recu {s!r}")
        return None


def _bool(s: str) -> bool:
    return s.strip().lower() in {"1", "true", "oui", "yes", "vrai"}


def _synonyms(s: str) -> list[dict]:
    out = []
    for item in _list(s):
        text, _, lang = item.partition("@")
        out.append({"text": text.strip(), **({"lang": lang.strip()} if lang.strip() else {})})
    return out


def _validation(row: dict) -> dict:
    return {"status": row.get("validation_status") or "draft", "by": row.get("validated_by") or None, "on": row.get("validated_on") or None}


def _nutrients(row: dict, where: str, errors: list[str]) -> dict:
    out = {}
    for k in NUTRIENT_KEYS:
        v = _float(row.get(k, ""), f"{where} {k}", errors) if row.get(k, "") != "" else None
        if v is None and row.get(k, "") == "":
            errors.append(f"{where}: colonne '{k}' vide")
        out[k] = v
    return out


def build_raw(folder: str | Path, base_version: str) -> tuple[dict, list[str]]:
    d, errors = Path(folder), []
    raw: dict = {"schema_version": SCHEMA_VERSION, "base_version": base_version, "sources": [], "units": [], "foods": [], "dishes": []}
    for n, r in _rows(d / "sources.csv", errors):
        s = {"id": r["id"], "type": r["type"], "title": r["title"]}
        if r.get("year"):
            s["year"] = int(_float(r["year"], f"sources.csv:{n} year", errors) or 0)
        if r.get("url"):
            s["url"] = r["url"]
        raw["sources"].append(s)
    for n, r in _rows(d / "units.csv", errors):
        raw["units"].append({"id": r["id"], "label_fr": r["label_fr"], **({"label_en": r["label_en"]} if r.get("label_en") else {}),
                             "grams": _float(r["grams"], f"units.csv:{n} grams", errors), "source_id": r["source_id"], "confidence": r["confidence"]})
    for n, r in _rows(d / "foods.csv", errors):
        w = f"foods.csv:{n}"
        f = {"id": r["id"], "names": {"fr": r["name_fr"], **({"en": r["name_en"]} if r.get("name_en") else {})},
             "synonyms": _synonyms(r.get("synonyms", "")), "category": r["category"], "per_100g": _nutrients(r, w, errors),
             "provenance": {"source_id": r["source_id"], "confidence": r["confidence"]}, "tags": _list(r.get("tags", "")),
             "hidden_sodium_sources": _list(r.get("hidden_sodium_sources", "")), "validation": _validation(r)}
        if _bool(r.get("synthetic", "")):
            f["synthetic"] = True
        raw["foods"].append(f)
    units_by_dish: dict[str, list] = {}
    for n, r in _rows(d / "dish_units.csv", errors):
        units_by_dish.setdefault(r["dish_id"], []).append({"id": r["id"], "label_fr": r["label_fr"],
                                                          "grams": _float(r["grams"], f"dish_units.csv:{n} grams", errors),
                                                          "source_id": r["source_id"], "confidence": r["confidence"]})
    for n, r in _rows(d / "dishes.csv", errors):
        w = f"dishes.csv:{n}"
        dish = {"id": r["id"], "names": {"fr": r["name_fr"], **({"en": r["name_en"]} if r.get("name_en") else {})},
                "synonyms": _synonyms(r.get("synonyms", "")), "reference_portion_g": _float(r["reference_portion_g"], w + " reference_portion_g", errors),
                "tags": _list(r.get("tags", "")), "water_rich": _bool(r.get("water_rich", "")),
                "prep_minutes": int(_float(r.get("prep_minutes") or "0", w + " prep_minutes", errors) or 0),
                "availability": {"score": _float(r.get("availability") or "1", w + " availability", errors)},
                "validation": _validation(r)}
        if r.get("variant_of"):
            dish["variant_of"] = r["variant_of"]
        if r.get("recipe"):
            lines = []
            for part in _list(r["recipe"]):
                fid, _, g = part.partition(":")
                lines.append({"food_id": fid.strip(), "grams": _float(g, w + " recipe", errors)})
            dish["recipe"] = lines
        else:
            dish["nutrients_per_portion"] = _nutrients(r, w, errors)
            dish["provenance"] = {"source_id": r["source_id"], "confidence": r["confidence"]}
            if r.get("hidden_sodium_sources"):
                dish["hidden_sodium_sources"] = _list(r["hidden_sodium_sources"])
        if _bool(r.get("synthetic", "")):
            dish["synthetic"] = True
        if r["id"] in units_by_dish:
            dish["dish_units"] = units_by_dish[r["id"]]
        raw["dishes"].append(dish)
    return raw, errors


def import_folder(folder: str | Path, out_path: str | Path, base_version: str = "draft", cfg: dict | None = None):
    cfg = cfg or load_config()
    raw, parse_errors = build_raw(folder, base_version)
    report = validate_base(raw, cfg)
    errors = parse_errors + report.errors
    if not errors:
        json.dump(raw, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return errors, report.warnings


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    errs, warns = import_folder(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "draft")
    for w in warns:
        print("AVERTISSEMENT:", w)
    for e in errs:
        print("ERREUR:", e)
    sys.exit(1 if errs else 0)
