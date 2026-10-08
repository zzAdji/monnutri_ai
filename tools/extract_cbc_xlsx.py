"""Extrait les 410 aliments de la feuille « UserDB_Abbrev » de FCT_CBC_database.xlsx (Table de composition des pays du bassin du Congo).

Le classeur fait ~90 Mo (deux feuilles contiennent des centaines de milliers de cellules vides) : la lecture se fait EN FLUX, sans tout charger.
Usage : python tools/extract_cbc_xlsx.py FCT_CBC_database.xlsx data/sources/cbc_foods.json
"""
from __future__ import annotations

import json
import re
import sys

import openpyxl

COLS = {13: "kj", 14: "kcal", 15: "water_g", 16: "protein_g", 17: "fat_g", 18: "carbs_g", 19: "fiber_g", 20: "alcohol_g", 21: "ash_g",
        22: "ca_mg", 23: "fe_mg", 24: "mg_mg", 25: "p_mg", 26: "k_mg", 27: "na_mg", 28: "zn_mg", 29: "cu_mg"}


def cell(v):
    """-> (valeur, drapeau) ; 'tr' = traces ; '[x]' = valeur entre crochets (estimée / fibres brutes selon la colonne)."""
    if v is None or str(v).strip() == "":
        return None, None
    if isinstance(v, (int, float)):
        return float(v), None
    s = str(v).strip()
    if s.lower() == "tr":
        return 0.0, "trace"
    if s.startswith("["):
        try:
            return float(s.strip("[]").replace(",", ".")), "bracket"
        except ValueError:
            return None, None
    try:
        return float(s.replace(",", ".")), None
    except ValueError:
        return None, "invalid"          # '#DIV/0!' ...


def extract(path: str) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["UserDB_Abbrev"]
    raw, empty = [], 0
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        vals = (list(row[:52]) + [None] * 52)[:52]
        if all(v is None or str(v).strip() == "" for v in vals):
            empty += 1
            if empty > 60:
                break
            continue
        empty = 0
        raw.append((i, vals))
    out = []
    for k, (i, v) in enumerate(raw):
        # colonnes (index 0-based) : 0 Index, 1 Code, 2 Record_number, 3 Nom FR, 4 nom local, 5 description EN, 6 cuisson, 7 nom scientifique,
        # 8 code groupe, 9 nom groupe, 10 BiblioID, 11 SOP, 12.. nutriments
        if v[2] != "average_rounded":
            continue
        n_row = raw[k + 1][1] if k + 1 < len(raw) else [None] * 52
        rec = {"row": i, "index": None if v[0] is None else str(v[0]), "code": None if v[1] is None else str(v[1]),
               "name_fr": None if v[3] is None else str(v[3]).strip(), "local_name": None if v[4] is None else str(v[4]).strip(),
               "description_en": None if v[5] is None else str(v[5]).strip(), "cooking": None if v[6] is None else str(v[6]).strip(),
               "scientific": None if v[7] is None else str(v[7]).strip(), "group_code": None if v[8] is None else str(v[8]),
               "group": None if v[9] is None else str(v[9]).strip(), "biblio_id": None if v[10] is None else str(v[10]).strip(), "values": {}, "flags": [], "n": {}}
        for j, key in COLS.items():
            val, flag = cell(v[j - 1])
            rec["values"][key] = val
            if flag:
                rec["flags"].append(f"{key}:{flag}")
            nv, _ = cell(n_row[j - 1])
            if nv is not None:
                rec["n"][key] = nv
        out.append(rec)
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    recs = extract(src)
    json.dump(recs, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(recs), "aliments écrits dans", dst)
