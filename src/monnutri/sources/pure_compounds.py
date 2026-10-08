"""Corps purs dont la composition découle de la définition chimique (pas d'une étude) : sel de cuisine et sucre blanc.

Sel (chlorure de sodium) : sodium = 22,99 / 58,44 = 39,34 % de la masse -> 39 340 mg pour 100 g ; aucune énergie ni macronutriment.
Sucre blanc (saccharose) : 100 g de glucides dont 100 g de sucres ; énergie 4 kcal/g (Atwater) -> 400 kcal (les tables donnent ~387 : écart signalé).
Ces valeurs sont `calculated` (source S8), jamais « mesurées ».
"""
ALL = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]
DRAFT = {"status": "draft", "by": None, "on": None}


def pure_compounds(next_id: int) -> list[dict]:
    salt = {k: 0 for k in ALL}; salt["sodium_mg"] = 39340.0
    sugar = {k: 0 for k in ALL}; sugar.update({"kcal": 400.0, "carbs_g": 100.0, "sugars_g": 100.0})
    return [
        {"id": f"F{next_id:03d}", "names": {"fr": "Sel de cuisine (chlorure de sodium)", "en": "Table salt (sodium chloride)"},
         "synonyms": [{"text": t, "lang": "fr"} for t in ("sel", "sel iodé", "sel de cuisine", "sel fin")], "category": "seasoning", "per_100g": salt,
         "provenance": {"source_id": "S8", "confidence": "calculated"}, "nutrient_gaps": [], "tags": [], "hidden_sodium_sources": ["sel_ajoute"], "validation": dict(DRAFT),
         "quality_flags": ["CORPS_PUR: sodium = 22,99/58,44 de la masse (39,34 %) ; le sel iodé contient en plus des traces d'iode"], "extras": {}},
        {"id": f"F{next_id + 1:03d}", "names": {"fr": "Sucre blanc (saccharose)", "en": "White sugar (sucrose)"},
         "synonyms": [{"text": t, "lang": "fr"} for t in ("sucre", "sucre blanc", "sucre en poudre", "sucre cristallisé")], "category": "seasoning", "per_100g": sugar,
         "provenance": {"source_id": "S8", "confidence": "calculated"}, "nutrient_gaps": [], "tags": [], "hidden_sodium_sources": [], "validation": dict(DRAFT),
         "quality_flags": ["CORPS_PUR: 100 g de glucides et de sucres ; énergie 4 kcal/g = 400 kcal (les tables donnent environ 387)"], "extras": {}},
    ]
