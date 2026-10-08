"""Construit data/foodbase_cm_v0.1.json à partir des 4 documents sources (Atlas, guide de recettes ivoirien, Kombou 1984, Nyangono 2021).

Usage : PYTHONPATH=src python tools/build_cameroon_base.py
Règles : aucune valeur n'est inventée. Un nutriment absent de la source est déclaré INCONNU (`nutrient_gaps`, valeur 0 par convention).
Toute valeur DÉRIVÉE (matière sèche -> frais, glucides par différence, énergie d'Atwater) est marquée `calculated`.
Tout le contenu reste au statut `draft` : aucune ligne n'est validée par un(e) diététicien(ne).
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from monnutri.config import load_config
from monnutri.foodbase.derive import proximates_from_dw
from monnutri.foodbase.validate import validate_base
from monnutri.sources import kombou1984, nyangono2021

ROOT = Path(__file__).resolve().parents[1]
DRAFT = {"status": "draft", "by": None, "on": None}
ALL = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]

SOURCES = [
    {"id": "S1", "type": "table", "title": "Atlas des aliments (Cameroun) : composition nutritionnelle de 310 aliments et plats courants, valeurs pour 100 g (fichier Atlas-Design-FR-17-avril-2021)", "year": 2021},
    {"id": "S2", "type": "recipe_calc", "title": "Guide de recettes à base d'aliments locaux pour la prise en charge nutritionnelle des adolescents et adultes, Côte d'Ivoire (CdI-Adulte-Recipe-Book-Jul2017)", "year": 2017},
    {"id": "S3", "type": "lab", "title": "Kombou M.N. & Joseph A. (1984). Composition protéique et minérale de quelques plats traditionnellement cuisinés en milieu urbain (Yaoundé). Rev. Sci. Tech. (Sci. Santé) 1(1-2):31-44", "year": 1984},
    {"id": "S4", "type": "lab", "title": "Nyangono Biyegue C.F. et al. (2021). Macronutrient Values of Local Meals of Some Cameroonian Traditional Communities Living in Yaounde. J. Food Nutr. Sci. 9(2):57-63", "year": 2021, "url": "https://doi.org/10.11648/j.jfns.20210902.14"},
    {"id": "S5", "type": "estimate", "title": "Valeurs calculées par MonNutri à partir d'une source (matière sèche -> frais, glucides par différence, énergie d'Atwater 4/9/4)"},
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def titlecase(name: str) -> str:
    n = name.strip().capitalize()
    return re.sub(r"\bœ", "œ", n)


# ---------------- Atlas : 310 aliments, 100 g ----------------
GROUP_CATEGORY = {"I": "starch", "II": "starch", "III": "protein", "IV": "vegetable", "V": "fruit", "VI": "protein", "VII": "protein", "VIII": "protein",
                  "IX": "dairy", "X": "fat", "XI": "drink", "XII": "other"}
MIXED_HINT = ("RAGOÛT", "SAUCE", "KOKI", "NDOLÈ", "ERU", "OKOK", "EKWANG", "KONDRÈ", "NTOUBA", "POULET « DG »", "MINTOUMBA", "SANGHA", "NJAPCHE", "NJAMA", "KPWEM", "KELÈN",
              "EKOMBA", "METS", "FOLONG AU", "MACABO RAPÉ", "PLANTAIN PILÉ", "POMMES DE TERRE PILÉES", "SPAGHETTI", "GÂTEAU", "BEIGNETS", "PURÉE", "OKONGOBONG", "RIZ SAUTÉ",
              "CHOU SAUTÉ", "OMELETTE", "ŒUF, AU PLAT", "SOLE", "CRÈME", "CRÊPE", "CAKE", "MOKA", "CROISSANT", "PAIN AU CHOCOLAT", "BOUILLIE", "COUSCOUS")
FATTY_SAUCE_TERMS = ("SAUCE",)


def atlas_foods(ids: dict) -> list[dict]:
    rows = json.load(open(ROOT / "data/sources/atlas_rows.json", encoding="utf-8"))
    foods = []
    for i, r in enumerate(rows, start=1):
        fid = f"F{i:03d}"
        ids[("atlas", i)] = fid
        name = r["name"].replace("’", "'").strip()
        cat = GROUP_CATEGORY.get(r.get("part") or "I", "starch")
        if any(name.upper().startswith(h) or h in name.upper() for h in MIXED_HINT) and cat not in ("dairy", "drink", "fat"):
            cat = "mixed_dish"
        if (r.get("part") or "I") == "I" and cat == "starch" and r.get("kind") == "aliment_courant":
            cat = "mixed_dish" if any(h in name.upper() for h in MIXED_HINT) else "starch"
        n = {"kcal": r["kcal"], "carbs_g": r["carbs_g"], "sugars_g": 0, "fiber_g": r["fiber_g"] if r.get("fiber_g") is not None else 0,
             "protein_g": r["protein_g"], "fat_g": r["fat_g"], "sat_fat_g": 0, "sodium_mg": 0}
        gaps = ["sugars_g", "sat_fat_g", "sodium_mg"] + (["fiber_g"] if r.get("fiber_g") is None else [])
        flags = []
        # Plages publiées (ex. « 50-75 g ») : on retient le côté PRUDENT pour la santé
        #   glucides -> borne haute (évite un faux vert pour le diabète) ; fibres -> borne basse ; énergie -> milieu.
        for key, pick, label in (("carbs_g", 1, "borne haute"), ("fiber_g", 0, "borne basse"), ("kcal", None, "milieu")):
            rng = r.get(key + "_range")
            if rng:
                lo, hi = rng
                n[key] = (lo + hi) / 2 if pick is None else rng[pick]
                flags.append(f"PLAGE: {key} publié {lo:g}-{hi:g} ; {label} retenu ({n[key]:g})")
        if any(f.endswith(":traces") for f in r.get("flags", [])):
            flags.append("VALEUR_TRACES: 'traces' dans la source, enregistré 0")
        at = 4 * (n["carbs_g"] + n["protein_g"]) + 9 * n["fat_g"]
        if cat != "drink" and abs(n["kcal"] - at) > 0.25 * max(n["kcal"], at) + 15:
            flags.append(f"KCAL_INCOHERENT: énergie publiée {n['kcal']:g} vs {at:.0f} calculée (4/9/4) à partir des macronutriments publiés")
        foods.append({
            "id": fid, "names": {"fr": titlecase(name)}, "synonyms": [], "category": cat, "per_100g": n,
            "provenance": {"source_id": "S1", "confidence": "table"}, "nutrient_gaps": gaps, "tags": [], "hidden_sodium_sources": [],
            "validation": DRAFT, "quality_flags": flags,
            "extras": {"source_page": r["page"], "atlas_group": r.get("group"), "atlas_form": r.get("kind"), "atlas_part": r.get("part_name")}})
    return foods


# ---------------- Nyangono 2021 et Kombou 1984 : plats préparés, 100 g de produit frais ----------------
PROTEIN_RICH = ("viande", "poisson", "arachide", "pois bambara", "termite", "chenille", "écrevisse", "egusi", "melon (egusi)", "graines")


def nyangono_foods(start: int) -> list[dict]:
    foods = []
    for k, (rid, community, region, name, code, staple, form, ings, ms, ash, prot, lip, moist) in enumerate(nyangono2021.ROWS):
        p = proximates_from_dw(ms, prot, lip, ash, moist)
        flags = list(p.flags)
        if p.protein_g < 2.0 and any(any(t in i for t in PROTEIN_RICH) for i in ings):
            flags.append(f"PROTEINES_FAIBLES: {p.protein_g:.2f} g/100 g frais pour un plat contenant {', '.join(i for i in ings if any(t in i for t in PROTEIN_RICH))[:60]} : valeur à confirmer")
        gaps = ["sugars_g", "sat_fat_g", "sodium_mg", "fiber_g"]
        carbs, kcal = p.carbs_by_diff_g, p.kcal
        if carbs is None:
            gaps += ["carbs_g", "kcal"]
            carbs = kcal = 0.0
        n = {"kcal": round(kcal, 1), "carbs_g": round(carbs, 1), "sugars_g": 0, "fiber_g": 0, "protein_g": round(p.protein_g, 2),
             "fat_g": round(p.fat_g, 2), "sat_fat_g": 0, "sodium_mg": 0}
        hidden = []
        low = " ".join(ings).lower()
        if "poisson sec" in low or "écrevisses sèches" in low: hidden.append("poisson_sale")
        if re.search(r"\bsel\b", low): hidden.append("sel_ajoute")
        if "natron" in low: hidden.append("natron")
        foods.append({
            "id": f"F{start + k:03d}", "names": {"fr": name}, "synonyms": [{"text": code, "lang": "code"}], "category": "mixed_dish",
            "per_100g": n, "provenance": {"source_id": "S5" if carbs else "S4", "confidence": "calculated"},
            "nutrient_provenance": {"protein_g": {"source_id": "S4", "confidence": "measured"}, "fat_g": {"source_id": "S4", "confidence": "measured"}},
            "nutrient_gaps": sorted(set(gaps)), "tags": [], "hidden_sodium_sources": sorted(set(hidden)), "validation": DRAFT, "quality_flags": flags,
            "extras": {"study": "Nyangono 2021", "community": community, "region": region, "staple": staple, "form": form, "ingredients": ings,
                       "dry_matter_pct": ms, "ash_g_100g_dw": ash, "protein_g_100g_dw": prot, "lipids_g_100g_dw": lip, "moisture_pct_fw": moist,
                       "ash_g_100g_fw": round(p.ash_g, 2), "moisture_g_100g": round(p.moisture_g, 2)}})
    return foods


def kombou_foods(start: int) -> list[dict]:
    foods = []
    for k, (rid, group, name, n_samples, ms, prot, ash, P, Ca, Mg, Fe, flags) in enumerate(kombou1984.ROWS):
        fq = [f"SOURCE: {x}" for x in flags]
        prot_fw = prot * ms / 100.0
        gaps = [g for g in ALL if g not in ("protein_g",)]   # protéines = seule macro publiée
        n = {k_: 0 for k_ in ALL}; n["protein_g"] = round(prot_fw, 2)
        if rid == "K2-04":
            gaps = ALL[:]; n["protein_g"] = 0   # inversion probable protéines/cendres : on n'utilise aucune valeur
            fq.append("EXCLU: protéines et cendres inversées dans la source, protéines non utilisées")
        ex = {"study": "Kombou 1984", "kombou_id": rid, "kombou_group": group, "n_samples": n_samples, "dry_matter_pct": ms,
              "protein_g_100g_dw": prot, "ash_g_100g_dw": ash, "p_mg_100g_dw": P, "ca_mg_100g_dw": Ca, "mg_mg_100g_dw": Mg, "fe_mg_100g_dw": Fe,
              "ca_mg_100g_fw": round(Ca * ms / 100, 1), "fe_mg_100g_fw": round(Fe * ms / 100, 2) if Fe is not None else None,
              "mg_mg_100g_fw": round(Mg * ms / 100, 1), "p_mg_100g_fw": round(P * ms / 100, 1), "moisture_g_100g": round(100 - ms, 1)}
        low = name.lower()
        hidden = (["poisson_sale"] if ("poisson sec" in low or "hareng" in low) else [])
        foods.append({
            "id": f"F{start + k:03d}", "names": {"fr": name}, "synonyms": [], "category": "mixed_dish", "per_100g": n,
            "provenance": {"source_id": "S3", "confidence": "measured"}, "nutrient_gaps": sorted(set(gaps)), "tags": [],
            "hidden_sodium_sources": hidden, "validation": DRAFT, "quality_flags": fq, "extras": ex})
    return foods


# ---------------- Guide ivoirien : 41 recettes avec portions réelles et sodium ----------------
def cdi_dishes() -> list[dict]:
    recs = json.load(open(ROOT / "data/sources/cdi_recipes.json", encoding="utf-8"))
    dishes = []
    for r in recs:
        nu = r["nutrition"]
        ings = r["ingredients"]
        total_g = sum(i["g"] for i in ings) + 150            # + portion de fruit conseillée (150 g)
        salt_g = sum(i["g"] for i in ings if i["name"].lower().startswith("sel"))
        low = " ".join(i["name"].lower() for i in ings)
        hidden = []
        if salt_g: hidden.append("sel_ajoute")
        if "fumé" in low: hidden.append("poisson_fume")
        if "potasse" in low: hidden.append("natron")
        flags = []
        at = 4 * (nu["protein_g"] + nu["carbs_g"]) + 9 * nu["fat_g"]
        if abs(at - nu["kcal"]) > 0.15 * nu["kcal"] + 20:
            flags.append(f"KCAL_INCOHERENT: énergie publiée {nu['kcal']} vs {at:.0f} calculée (4/9/4) à partir des macronutriments publiés")
        if salt_g and nu["sodium_mg"] < 0.9 * 393 * salt_g:
            flags.append(f"SODIUM_SOUS_LE_SEL: sodium publié {nu['sodium_mg']} mg < {393 * salt_g:.0f} mg apportés par {salt_g:g} g de sel iodé seul")
        target = {"AUX PERSONNES OBESES": "obésité", "AUX PERSONNES DIABETIQUES": "diabète", "POUR LES PERSONNES SOUFFRANT D'HYPERTENSION ARTERIELLE": "hypertension",
                  "POUR LES PERSONNES VIVANT AVEC LE VIH": "VIH"}.get(r["target"], r["target"])
        title = re.sub(r"\s+", " ", r["title"]).strip()
        dishes.append({
            "id": f"D{r['n']:03d}", "names": {"fr": title[:1].upper() + title[1:]}, "synonyms": [], "reference_portion_g": float(total_g),
            "nutrients_per_portion": {"kcal": nu["kcal"], "carbs_g": nu["carbs_g"], "sugars_g": 0, "fiber_g": 0, "protein_g": nu["protein_g"], "fat_g": nu["fat_g"],
                                      "sat_fat_g": 0, "sodium_mg": nu["sodium_mg"]},
            "provenance": {"source_id": "S2", "confidence": "calculated"}, "nutrient_gaps": ["sugars_g", "fiber_g", "sat_fat_g"],
            "hidden_sodium_sources": hidden, "tags": ["guide_" + target], "water_rich": False, "prep_minutes": 40,
            "availability": {"score": 1.0}, "validation": DRAFT, "quality_flags": flags,
            "extras": {"book_recipe": r["n"], "book_page": r["page"], "target_group": target, "cooking_time": r["time"],
                       "ingredients": [{"name": i["name"], "grams_raw": i["g"], **({"grams_cooked": i["cooked_g"]} if i.get("cooked_g") else {})} for i in ings],
                       "fruit_portion_included": r["fruit"][:90], "menu_note": r["menu_note"][:160], "menu_share_pct_of_daily_energy": r["menu_share_pct"],
                       "portion_note": "somme des quantités crues + 150 g de fruit ; les valeurs nutritionnelles du guide incluent la portion de fruit",
                       "k_mg": nu["k_mg"], "mg_mg": nu["mg_mg"], "p_mg": nu["p_mg"], "fe_mg": nu["fe_mg"], "iodine_ug": nu["iodine_ug"],
                       "b9_ug": nu["b9_ug"], "vit_c_mg": nu["vitc_mg"], "vit_a_ug": nu["vita_ug"]}})
    return dishes


def build() -> dict:
    ids: dict = {}
    foods = atlas_foods(ids)
    foods += nyangono_foods(len(foods) + 1)
    foods += kombou_foods(len(foods) + 1)
    return {"schema_version": "1.0", "base_version": "cm-0.1.0-draft", "meta": {
                "warning": "BASE DE TRAVAIL : aucune ligne n'est validée par un(e) diététicien(ne). Nutriments inconnus déclarés dans nutrient_gaps (valeur 0 = inconnu).",
                "requires_gap_handling": True, "counts": {"foods": len(foods), "dishes": 41}},
            "sources": SOURCES,
            "units": [], "foods": foods, "dishes": cdi_dishes()}


if __name__ == "__main__":
    cfg = load_config()
    # registre : clés ajoutées par cette base (natron, crustaces secs ...) doivent exister dans la config
    base = build()
    rep = validate_base(base, cfg)
    out = ROOT / "data" / "sources" / "foodbase_cm_v0.1.json"
    if rep.errors:
        print("ERREURS :"); [print(" -", e) for e in rep.errors[:40]]; raise SystemExit(1)
    json.dump(base, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{out.name} : {len(base['foods'])} aliments + {len(base['dishes'])} plats ; avertissements : {len(rep.warnings)}")
    for w in rep.warnings[:12]: print("  ", w[:170])
