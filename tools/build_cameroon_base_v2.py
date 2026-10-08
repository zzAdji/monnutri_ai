"""Construit data/foodbase_cm_v0.2.json : base v0.1 + table du bassin du Congo (S6) + article Kouebou 2013 (S7), sans doublon, avec
boissons, plats reliés à leurs ingrédients et portions en mesures locales.

Usage : PYTHONPATH=src python tools/build_cameroon_base_v2.py
Sorties : data/foodbase_cm_v0.2.json, data/ledger_cm_v0.2.csv (chaque enregistrement source -> décision), docs/build_report_cm_v0.2.json
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

from monnutri.config import load_config
from monnutri.foodbase.dedup import dedup, disambiguate
from monnutri.foodbase.links import link_all
from monnutri.foodbase.portions import check_portions, portions_for
from monnutri.foodbase.validate import validate_base
from monnutri.sources.builders import cbc_entry, kou_entry
from monnutri.sources.drinks import local_drinks
from monnutri.sources.pure_compounds import pure_compounds

ROOT = Path(__file__).resolve().parents[1]
NEW_SOURCES = [
    {"id": "S6", "type": "table", "title": "Table de composition des aliments des pays du bassin du Congo (FCT_CBC_database.xlsx, feuille UserDB_Abbrev : 410 aliments, valeurs pour 100 g de partie comestible ; références d'origine dans extras.biblio_id)"},
    {"id": "S7", "type": "table", "title": "Kouebou C.P. et al. (2013). A review of composition studies of Cameroon traditional dishes: macronutrients and minerals. Food Chemistry 140:483-494 (117 plats, pour 100 g de partie comestible)", "year": 2013, "url": "https://doi.org/10.1016/j.foodchem.2013.01.003"},
    {"id": "S8", "type": "estimate", "title": "Valeurs et mesures proposées par MonNutri sans source de composition (boissons à documenter, portions supposées à confirmer par pesée)"},
]


def tag_existing(f: dict) -> dict:
    ex = f.get("extras", {})
    src = "NYA" if ex.get("study") == "Nyangono 2021" else "KOM" if ex.get("study") == "Kombou 1984" else "ATLAS"
    f["_src"], f["_key"], f["_cooking"] = src, f"{src}:{f['id']}", None
    return f


def near_pairs(foods: list[dict]) -> list[dict]:
    """Quasi-doublons à relire (noms proches, états compatibles, mots-clés différents) : jamais fusionnés automatiquement."""
    import itertools
    from monnutri.foodbase.names import split_state
    items = [(f, split_state(f["names"]["fr"], f.get("extras", {}).get("cooking"))) for f in foods if f["category"] != "drink"]
    out = []
    for (a, (ca, sa)), (b, (cb, sb)) in itertools.combinations(items, 2):
        if ca and cb and ca != cb and (sa == sb or "unspecified" in (sa, sb)) and len(ca & cb) / len(ca | cb) >= 0.8:
            out.append({"a": a["id"], "a_name": a["names"]["fr"], "b": b["id"], "b_name": b["names"]["fr"], "score": round(len(ca & cb) / len(ca | cb), 2)})
    return sorted(out, key=lambda x: -x["score"])


def main() -> None:
    cfg = load_config()
    v01 = json.load(open(ROOT / "data/sources/foodbase_cm_v0.1.json", encoding="utf-8"))
    existing = [tag_existing(deepcopy(f)) for f in v01["foods"]]
    for f in existing:                                  # corrections de catégorie (l'Atlas classe l'eau de coco avec les noix)
        if f["names"]["fr"].lower().startswith("eau de coco"):
            f["category"] = "drink"
    n_existing = len(existing)
    cbc = sorted(json.load(open(ROOT / "data/sources/cbc_foods.json", encoding="utf-8")), key=lambda r: int(r["index"]))
    kou = json.load(open(ROOT / "data/sources/kouebou2013_dishes.json", encoding="utf-8"))
    incoming = [cbc_entry(r) for r in cbc] + [kou_entry(d) for d in kou]

    pool, ledger, _ = dedup(existing, incoming)
    next_id = n_existing + 1
    for e in pool:
        if e["id"] is None:
            e["id"] = f"F{next_id:03d}"; next_id += 1
    id_aliases = {}
    for row in ledger:
        row["into"] = row["into"]["id"] if isinstance(row["into"], dict) else row["into"]
        if row.get("retired_id") and row["retired_id"] != row["into"]:
            id_aliases[row["retired_id"]] = row["into"]
    renamed = disambiguate(pool)
    foods = pool
    pure = pure_compounds(next_id)
    foods += pure
    drinks = local_drinks(foods, next_id + len(pure))
    foods += drinks
    import re as _re
    from collections import Counter as _C
    dishes = deepcopy(v01["dishes"])
    for d in dishes:                                   # renvois de notes collés aux mots (« pistache1 »)
        d["names"]["fr"] = _re.sub(r"([a-zà-ÿ»])\d\b", r"\1", d["names"]["fr"])
    from monnutri.foodbase.names import fold as _fold
    counts = _C(_fold(d["names"]["fr"]).strip() for d in dishes)
    for d in dishes:                                   # même titre pour des patients différents : recettes distinctes (quantités différentes)
        if counts[_fold(d["names"]["fr"]).strip()] > 1:
            d["names"]["fr"] += f" (guide : {d['extras']['target_group']}, recette {d['extras']['book_recipe']})"
    link_report = link_all(foods, dishes)
    for e in foods + dishes:
        e["portions"] = portions_for(e) if "reference_portion_g" not in e else None
    for d in dishes:
        g = d["reference_portion_g"]
        d["portions"] = [{"id": "assiette", "label_fr": "assiette (portion du guide)", "grams": g, "basis": "sourced", "source_id": "S2", "default": True,
                          "note": "somme des quantités crues + 150 g de fruit conseillé"},
                         {"id": "bol", "label_fr": "demi-portion", "grams": round(g / 2, 1), "basis": "assumed", "note": "moitié de la portion du guide"}]
        d["portions"][1]["id"] = "demi_portion"
    for e in foods:
        for k in [k for k in e if k.startswith("_")]:
            del e[k]
    base = {"schema_version": "1.0", "base_version": "cm-0.2.0-draft",
            "meta": {"warning": "BASE DE TRAVAIL : aucune ligne n'est validée. Nutriments inconnus déclarés dans nutrient_gaps (valeur 0 = inconnu). Portions « assumed » à confirmer par pesée.",
                     "requires_gap_handling": True, "counts": {"foods": len(foods), "dishes": len(dishes)}},
            "sources": v01["sources"] + NEW_SOURCES, "units": [], "foods": foods, "dishes": dishes}
    base["meta"]["id_aliases"] = id_aliases
    rep = validate_base(base, cfg)
    port_errs = [(e["id"], check_portions(e)) for e in foods + dishes if check_portions(e)]
    if rep.errors or port_errs:
        print("ERREURS :"); [print(" -", x) for x in (rep.errors + [str(p) for p in port_errs])[:50]]; raise SystemExit(1)
    json.dump(base, open(ROOT / "data/foodbase_cm_v0.2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(ROOT / "data/ledger_cm_v0.2.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["source", "key", "name", "decision", "into", "retired_id"], extrasaction="ignore"); w.writeheader(); w.writerows(ledger)
    report = {"counts": {"foods": len(foods), "dishes": len(dishes), "existing_v0.1": n_existing, "incoming": len(incoming)},
              "ledger": dict(Counter((r["source"], r["decision"]) for r in ledger).most_common() and Counter(f"{r['source']}:{r['decision']}" for r in ledger)),
              "near_duplicates": near_pairs(foods), "id_aliases": id_aliases, "renamed_for_uniqueness": renamed, "links": link_report, "warnings": rep.warnings}
    json.dump(report, open(ROOT / "docs/build_report_cm_v0.2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"foodbase_cm_v0.2.json : {len(foods)} aliments/plats composés + {len(dishes)} recettes ; fusionnés : {sum(1 for r in ledger if r['decision'] == 'merged')} (identifiants retirés : {len(id_aliases)}) ;"
          f" lignes en double : {sum(1 for r in ledger if r['decision'] == 'duplicate_row')} ; quasi-doublons à relire : {len(report['near_duplicates'])} ; renommés : {len(renamed)}")


if __name__ == "__main__":
    main()
