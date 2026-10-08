"""Import d'une table de composition au format INFOODS (WAFCT, table du bassin du Congo, etc.) exportée en CSV.

Pourquoi : les études lues (Atlas, guide ivoirien, Kombou 1984, Nyangono 2021) donnent ~470 entrées ; atteindre 1000+ passe par ces tables
régionales, qui publient le SODIUM (absent de l'Atlas). Aucune donnée n'est téléchargée ici : on importe un fichier fourni par l'équipe.

Usage :
    python -m monnutri.foodbase.infoods_import table.csv sortie_foods.json --source-id S6 --name-col "Food name" [--id-col "Code"]
La première ligne utile contient les identifiants INFOODS (ENERC, WATER, PROTCNT, FAT, CHOAVLDF, FIBTG, NA, SUGAR, FASAT, ...).
Convention INFOODS : [valeur entre crochets] = valeur estimée ou empruntée -> confiance 'estimated' ; 'tr' ou '<x' = traces -> 0 signalé.
Tout nutriment absent -> déclaré INCONNU (nutrient_gaps). Statut : toujours 'draft'.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys

# identifiant INFOODS -> (champ MonNutri, facteur de conversion vers l'unité MonNutri)
TAGNAMES = {
    "ENERC": ("kcal", 1.0), "ENERC_KCAL": ("kcal", 1.0), "ENERC_KJ": ("kcal", 1 / 4.184),
    "CHOAVLDF": ("carbs_g", 1.0), "CHOAVL": ("carbs_g", 1.0), "CHOCDF": ("carbs_g", 1.0),
    "SUGAR": ("sugars_g", 1.0), "FIBTG": ("fiber_g", 1.0), "PROTCNT": ("protein_g", 1.0), "PROT": ("protein_g", 1.0),
    "FAT": ("fat_g", 1.0), "FASAT": ("sat_fat_g", 1.0), "NA": ("sodium_mg", 1.0),
}
EXTRAS = {"WATER": "moisture_g", "ASH": "ash_g", "CA": "ca_mg", "FE": "fe_mg", "MG": "mg_mg", "P": "p_mg", "K": "k_mg", "ZN": "zn_mg"}
ALL = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]


def parse_cell(cell: str) -> tuple[float | None, str | None]:
    """-> (valeur, drapeau) ; drapeau in {None, 'estimated', 'trace'} ; valeur None = inconnue."""
    c = (cell or "").strip()
    if c in ("", "-", "–", "n.a.", "na", "NA", "nd", "ND", "n/a"):
        return None, None
    if re.match(r"^(tr|trace|traces)$", c, re.I) or c.startswith("<"):
        return 0.0, "trace"
    est = c.startswith("[") and c.endswith("]")
    c = c.strip("[]").replace(",", ".")
    try:
        return float(c), ("estimated" if est else None)
    except ValueError:
        return None, None


def find_header(rows: list[list[str]]) -> int:
    for i, r in enumerate(rows):
        hits = sum(1 for c in r if c.strip().upper().split()[0:1] and c.strip().upper().split()[0] in {**TAGNAMES, **EXTRAS})
        if hits >= 3:
            return i
    raise ValueError("ligne d'identifiants INFOODS introuvable (au moins 3 parmi ENERC, WATER, PROTCNT, FAT, CHOAVLDF, FIBTG, NA...)")


def import_rows(csv_text: str, source_id: str, name_col: str, first_id: int = 1, id_prefix: str = "F",
                category: str = "other") -> list[dict]:
    rows = list(csv.reader(io.StringIO(csv_text)))
    h = find_header(rows)
    head = [c.strip() for c in rows[h]]
    name_idx = next((i for i, c in enumerate(rows[h - 1] if h else head) if c.strip() == name_col), None)
    if name_idx is None:
        name_idx = next(i for i, c in enumerate(head) if c == name_col)
    col_map: dict[int, tuple[str, float]] = {}
    extra_map: dict[int, str] = {}
    for i, c in enumerate(head):
        tag = c.upper().split()[0] if c.split() else ""
        if tag in TAGNAMES and TAGNAMES[tag][0] not in {v[0] for v in col_map.values()}:
            col_map[i] = TAGNAMES[tag]
        elif tag in EXTRAS:
            extra_map[i] = EXTRAS[tag]
    out = []
    for k, r in enumerate(rows[h + 1:]):
        if len(r) <= name_idx or not r[name_idx].strip():
            continue
        n = {key: 0 for key in ALL}
        gaps, flags, estimated = set(ALL), [], False
        for i, (field, scale) in col_map.items():
            v, flag = parse_cell(r[i] if i < len(r) else "")
            if v is None:
                continue
            n[field] = round(v * scale, 3)
            gaps.discard(field)
            if flag == "trace":
                flags.append(f"VALEUR_TRACES: {field}")
            estimated = estimated or flag == "estimated"
        extras = {}
        for i, key in extra_map.items():
            v, _ = parse_cell(r[i] if i < len(r) else "")
            if v is not None:
                extras[key] = v
        out.append({"id": f"{id_prefix}{first_id + len(out):03d}", "names": {"fr": r[name_idx].strip()}, "synonyms": [], "category": category,
                    "per_100g": n, "provenance": {"source_id": source_id, "confidence": "estimated" if estimated else "table"},
                    "nutrient_gaps": sorted(gaps), "tags": [], "hidden_sodium_sources": [], "validation": {"status": "draft", "by": None, "on": None},
                    "quality_flags": flags, "extras": extras})
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("out"); ap.add_argument("--source-id", required=True); ap.add_argument("--name-col", required=True)
    ap.add_argument("--first-id", type=int, default=1)
    a = ap.parse_args()
    foods = import_rows(open(a.csv, encoding="utf-8-sig").read(), a.source_id, a.name_col, a.first_id)
    json.dump(foods, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(foods), "aliments importés ;", sum(1 for f in foods if "sodium_mg" not in f["nutrient_gaps"]), "avec sodium connu")
