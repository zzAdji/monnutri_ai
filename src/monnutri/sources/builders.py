"""Conversion des enregistrements de la table du bassin du Congo (S6) et de l'article Kouebou 2013 (S7) en entrées de base v1."""
from __future__ import annotations

import re

ALL = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]
DRAFT = {"status": "draft", "by": None, "on": None}
GROUP_CATEGORY = {"1": "starch", "2": "starch", "3": "vegetable", "4": "vegetable", "5": "vegetable", "6": "fruit", "7": "protein", "8": "protein",
                  "9": "fat", "10": "other", "11": "seasoning", "12": "protein"}


def clean(s: str | None) -> str:
    s = re.sub(r"\s+", " ", (s or "").replace("*", "")).strip(" ,/")
    return s[:1].upper() + s[1:] if s else s


def hidden_from_text(text: str) -> list[str]:
    t = text.lower()
    tags = []
    if re.search(r"\bsalt\b|\bsel\b", t): tags.append("sel_ajoute")
    if re.search(r"maggi|stock cube|bouillon", t): tags.append("bouillon_cube")
    if re.search(r"smoked|fum[ée]", t): tags.append("poisson_fume")
    if re.search(r"dried (fish|cow|shrimp)|poisson s[ée]ch|poisson sec|hareng", t): tags.append("poisson_sale")
    if re.search(r"crayfish|shrimp|[ée]crevisse|crevette", t) and re.search(r"dried|s[ée]ch|crayfish", t): tags.append("crustaces_secs")
    if re.search(r"potash|natron|kilbu|dalan|potasse", t): tags.append("natron")
    return sorted(set(tags))


TYPOS = {"Huile de palm, rouge": "Huile de palme, rouge"}     # fautes de frappe de la source, corrigées et signalées


def category_for_cbc(r: dict) -> str:
    name = f"{r.get('name_fr') or ''} {r.get('description_en') or ''}".lower()
    g = r.get("group_code") or ""
    title = (r.get("name_fr") or r.get("local_name") or "").lower()          # une boisson se reconnaît à SON NOM, pas à une mention dans la description
    if re.search(r"\bjus\b|juice|boisson|beverage|biere|beer|\bvin\b|wine|whisky|spirit|caf[ée]|coffee|\bth[ée]\b|tea\b|infusion|eau avec|eau de coco", title):
        return "drink" if not re.search(r"concentr|poudre|powder|instant", name) else "other"
    if re.search(r"\blait\b|milk|yaourt|yogurt|fromage|cheese", name) and g == "7": return "dairy"
    desc = (r.get("description_en") or "")
    parts = [p for p in desc.split(",") if p.strip()]
    if g in ("3", "4") and len(parts) >= 3 and re.search(r"water|salt|oil|pepper|groundnut|palm", desc, re.I) and r.get("cooking"):
        return "mixed_dish"
    if g == "1" and re.search(r"stew|sauce|ragout|soupe", name): return "mixed_dish"
    return GROUP_CATEGORY.get(g, "other")


def cbc_entry(r: dict) -> dict:
    v = r["values"]
    flags: list[str] = []
    kcal = v.get("kcal")
    if kcal is None and v.get("kj") is not None:
        kcal = round(v["kj"] / 4.184, 1)
        flags.append("KCAL_DEPUIS_KJ: énergie convertie depuis les kJ")
    known = {"kcal": kcal, "carbs_g": v.get("carbs_g"), "fiber_g": v.get("fiber_g"), "protein_g": v.get("protein_g"), "fat_g": v.get("fat_g"), "sodium_mg": v.get("na_mg")}
    gaps = ["sugars_g", "sat_fat_g"] + [k for k, x in known.items() if x is None]
    n = {k: 0 for k in ALL}
    for k, x in known.items():
        n[k] = round(x, 3) if x is not None else 0
    for f in r.get("flags", []):
        key, kind = f.split(":")
        if kind == "trace": flags.append(f"VALEUR_TRACES: {key} noté 'tr' dans la source, enregistré 0")
        elif kind == "bracket" and key == "fiber_g": flags.append("FIBRES_ENTRE_CROCHETS: valeur entre crochets dans la source (estimée ou fibres brutes)")
        elif kind == "invalid": flags.append(f"VALEUR_INVALIDE: {key} illisible dans la source (#DIV/0!), considéré inconnu")
    name = clean(r.get("name_fr") or r.get("local_name") or r.get("description_en"))
    if name in TYPOS:
        flags.append(f"NOM_CORRIGE: « {name} » corrigé en « {TYPOS[name]} » (faute de frappe de la source)")
        name = TYPOS[name]
    if r.get("code") == "10010":
        name = "Bière traditionnelle (maïs, mil ou sorgho, environ 3 % d'alcool)"
    cat = category_for_cbc(r)
    desc = r.get("description_en") or ""
    atw = 4 * (n["carbs_g"] + n["protein_g"]) + 9 * n["fat_g"] + 7 * (v.get("alcohol_g") or 0)
    if not ({"kcal", "carbs_g", "protein_g", "fat_g"} & set(gaps)) and abs(n["kcal"] - atw) > 0.25 * max(n["kcal"], atw) + 15 and cat not in ("drink",):
        flags.append(f"KCAL_INCOHERENT: énergie publiée {n['kcal']:g} vs {atw:.0f} calculée (4/9/4) à partir des macronutriments publiés")
    syn = []
    if r.get("local_name") and r["local_name"].lower() != (r.get("name_fr") or "").lower(): syn.append({"text": clean(r["local_name"]), "lang": "local"})
    if r.get("scientific"): syn.append({"text": r["scientific"], "lang": "la"})
    if desc: syn.append({"text": clean(desc), "lang": "en"})
    hidden = hidden_from_text(f"{name} {desc}") if cat != "drink" else []
    ex = {k: v.get(k) for k in ("water_g", "ash_g", "alcohol_g", "ca_mg", "fe_mg", "mg_mg", "p_mg", "k_mg", "zn_mg", "cu_mg") if v.get(k) is not None}
    ex.update({"cbc_index": r["index"], "cbc_code": r["code"], "source_row": r["row"], "biblio_id": r.get("biblio_id"), "cooking": r.get("cooking"),
               "cbc_group": r.get("group"), "description_en": desc})
    return {"id": None, "names": {"fr": name, **({"en": clean(desc)} if desc else {})}, "synonyms": syn, "category": cat, "per_100g": n,
            "provenance": {"source_id": "S6", "confidence": "table"}, "nutrient_gaps": sorted(set(gaps)), "tags": [], "hidden_sodium_sources": hidden,
            "validation": dict(DRAFT), "quality_flags": flags, "extras": ex, "_src": "CBC", "_key": f"CBC:{r['index']}", "_cooking": r.get("cooking")}


def kou_entry(d: dict) -> dict:
    v = d["values"]
    flags: list[str] = []
    known = {"kcal": v["kcal"], "carbs_g": v["carbs_g"], "fiber_g": v["fibre_g"], "protein_g": v["protein_g"], "fat_g": v["fat_g"], "sodium_mg": v["na_mg"]}
    gaps = ["sugars_g", "sat_fat_g"] + [k for k, x in known.items() if x is None]
    n = {k: 0 for k in ALL}
    for k, x in known.items():
        n[k] = x if x is not None else 0
    atw = 4 * (n["carbs_g"] + n["protein_g"]) + 9 * n["fat_g"]
    if abs(n["kcal"] - atw) > 0.25 * max(n["kcal"], atw) + 15:
        flags.append(f"KCAL_INCOHERENT: énergie publiée {n['kcal']:g} vs {atw:.0f} calculée (4/9/4)")
    flags.append("FIBRES_TOTALES" if d["fibre_is_total_dietary"] else "FIBRES_BRUTES: fibres brutes (crude fibre) pour certaines lignes de la source, pas des fibres alimentaires totales")
    sharma = "Sharma et al. (2007)" in d["ref"]
    if sharma:
        flags.append("VALEUR_CALCULEE_USDA: composition calculée à partir de la base USDA (Sharma et al. 2007), non analysée")
    ings = [re.sub(r"\s+", " ", x).strip() for x in re.split(r",(?![^()]*\))", d["ing"]) if x.strip()]
    name = clean(d["name"])
    types = d["types"]
    ex = {k: v[k] for k in ("water_g", "ash_g", "ca_mg", "fe_mg", "mg_mg", "p_mg", "k_mg", "zn_mg", "cu_mg", "mn_mg", "se_ug") if v.get(k) is not None}
    ex.update({"study": "Kouebou 2013", "kou_code": d["code"], "types": types, "ingredients_text": ings, "references": d["ref"]})
    return {"id": None, "names": {"fr": name}, "synonyms": [], "category": "mixed_dish", "per_100g": n,
            "provenance": {"source_id": "S7", "confidence": "calculated" if sharma else "measured"}, "nutrient_gaps": sorted(set(gaps)), "tags": [],
            "hidden_sodium_sources": hidden_from_text(d["ing"]), "validation": dict(DRAFT), "quality_flags": flags, "extras": ex,
            "_src": "KOU", "_key": f"KOU:{d['code']}", "_cooking": None}
