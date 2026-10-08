"""Portions en MESURES LOCALES LOGIQUES : verre, bol, louche, boule, poignée, cuillère, morceau, pièce...

Principe : l'unité doit avoir un sens pour l'aliment. On ne propose JAMAIS « une assiette d'huile », « un bol d'oignon » ou « un verre de riz ».
Chaque portion porte sa BASE : `sourced` (valeur du guide de recettes ivoirien ou de l'Atlas), `standard_measure` (mesure normalisée : cuillère 15 ml, bouteille 33 cl)
ou `assumed` (hypothèse de départ, À CONFIRMER PAR PESÉE). Aucune valeur « assumed » ne doit être présentée comme mesurée.
"""
from __future__ import annotations

import re

from .names import fold

S_GUIDE = "S2"   # guide de recettes ivoirien (équivalences, annexes)

# unités autorisées par profil (garde-fou : tout le reste est refusé par check_portions)
LIQUID_UNITS = {"verre", "tasse", "bol", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "verre_a_vin", "dose", "cuillere_soupe", "cuillere_cafe", "portion"}
FORBIDDEN = {
    "fat": {"assiette", "bol", "louche", "verre", "boule", "tasse", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "baton"},
    "seasoning": {"assiette", "bol", "louche", "verre", "boule", "tasse", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "baton", "morceau"},
    "fruit": {"assiette", "louche", "boule", "verre", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "baton"},
    "vegetable": {"verre", "boule", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "baton"},
    "protein": {"verre", "boule", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "baton"},
    "starch": {"verre", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l"},
    "mixed_dish": {"verre", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l"},
    "dairy": {"assiette", "boule", "baton"},
    "dish": {"verre", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "louche", "baton"},
    "drink": {"assiette", "boule", "baton", "morceau", "louche", "piece", "tranche", "poignee", "pincee", "cube", "pot"},
    "other": {"verre", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "assiette", "louche", "boule", "baton"},
}
LABELS = {
    "verre": "verre", "tasse": "tasse", "bol": "bol", "louche": "louche", "assiette": "assiette", "boule": "boule", "baton": "bâton",
    "poignee": "poignée", "cuillere_soupe": "cuillère à soupe", "cuillere_cafe": "cuillère à café", "pincee": "pincée", "morceau": "morceau",
    "piece": "pièce", "tranche": "tranche", "portion": "portion", "cube": "cube", "pot": "pot", "dose": "dose (4 cl)", "verre_a_vin": "verre à vin",
    "bouteille_33cl": "bouteille de 33 cl", "bouteille_50cl": "petite bouteille de 50 cl", "bouteille_65cl": "bouteille de 65 cl", "bouteille_1l": "bouteille de 1 l",
}


def P(unit: str, grams: float, basis: str, label: str | None = None, ml: float | None = None, note: str | None = None, source: str | None = None,
      default: bool = False) -> dict:
    d = {"id": unit, "label_fr": label or LABELS.get(unit, unit), "grams": float(grams), "basis": basis}
    if ml is not None:
        d["ml"] = float(ml)
    if note:
        d["note"] = note
    if source:
        d["source_id"] = source
    if default:
        d["default"] = True
    return d


def _has(name: str, *words: str) -> bool:
    n = " " + fold(name) + " "
    return any(re.search(r"\b" + re.escape(fold(w)) + r"\b", n) for w in words)


# équivalences SOURCÉES du guide ivoirien (recettes 1-41) : (mots du nom, unité, grammes, note)
GUIDE_UNITS = [
    (("riz",), "cuillere_soupe", 20.0, "riz cru : 150 g = 7,5 c. à soupe rases (recette 1)"),
    (("farine de mais", "farine de mil", "farine de sorgho", "fonio", "farine de manioc"), "cuillere_soupe", 10.0, "farine : 100 g = 10 c. à soupe rases (recettes 4, 7, 13)"),
    (("pate de manioc", "pate d igname"), "cuillere_soupe", 20.0, "pâte : 200 g = 10 c. à soupe bombées (recette 6)"),
    (("pate d arachide", "pate d arachides"), "cuillere_soupe", 20.0, "pâte d'arachide : 20 g = 1 c. à soupe (recette 3)"),
]


def _fruit_unit(name: str):
    table = [(("orange",), "piece", "1 orange", "Annexe 9 du guide : 1 orange = portion de 150 g"),
             (("pasteque",), "morceau", "1/8 de pastèque", "Annexe 9 : 1/8 d'une pastèque moyenne = 150 g"),
             (("papaye",), "morceau", "1/2 papaye", "Annexe 9 : 1/2 papaye solo moyenne = 150 g"),
             (("banane douce", "banane dessert", "banane poyo"), "piece", "1 petite banane douce", "Annexe 9 : 1 petite banane douce (poyo) = 150 g"),
             (("mandarine",), "portion", "2 mandarines", "Annexe 9 : 2 petites mandarines = 150 g"),
             (("ananas",), "morceau", "1/4 d'ananas", "Annexe 9 : 1/4 d'un ananas moyen = 150 g"),
             (("mangue",), "morceau", "1/2 mangue", "Annexe 9 : 1/2 mangue moyenne = 150 g")]
    for words, unit, label, note in table:
        if _has(name, *words) and not _has(name, "sec", "seche", "jus", "nectar", "confiture", "farine"):
            return unit, label, note
    return None


def classify(entry: dict) -> str:
    """-> profil de portion."""
    name = entry["names"]["fr"]
    cat = entry["category"]
    ex = entry.get("extras", {})
    if cat == "drink":
        if _has(name, "biere"): return "drink_beer"
        if _has(name, "vin", "vin de palme", "vin de raphia"): return "drink_wine" if not _has(name, "palme", "raphia") else "drink_liquid"
        if _has(name, "whisky", "spiritueux", "liqueur"): return "drink_spirit"
        return "drink_liquid"
    if cat == "fat": return "fat"
    if cat == "seasoning":
        if _has(name, "cube", "bouillon", "maggi"): return "stock_cube"
        return "seasoning"
    if cat == "dairy":
        if _has(name, "lait") and not _has(name, "poudre", "concentre", "condense", "evapore", "caille"): return "milk"
        if _has(name, "yaourt", "yogourt", "pendidam", "kindirmou"): return "yogurt"
        if _has(name, "fromage"): return "cheese"
        return "dairy_other"
    if cat == "fruit":
        return "fruit_dried" if _has(name, "sec", "seche", "sechee") else "fruit"
    if cat == "vegetable":
        if _has(name, "feuille", "feuilles", "gnetum", "okok", "eru", "ndole", "amarante", "morelle", "corete", "oseille", "folong", "epinard", "manioc feuilles"): return "leafy"
        return "vegetable"
    if cat == "protein":
        if _has(name, "oeuf", "oeufs"): return "egg"
        if _has(name, "poisson", "carpe", "tilapia", "capitaine", "silure", "maquereau", "bar", "sardine", "hareng", "thon", "crevette", "ecrevisse", "dipneuste", "anguille", "tete de serpent", "perche", "crabe", "huitre", "calmar", "escargot"):
            return "fish_dried" if _has(name, "fume", "seche", "sec", "fumee", "seches") else "fish"
        if _has(name, "arachide", "arachides", "noix", "amande", "pistache", "graines", "graine", "egusi", "sesame", "noisette", "cajou", "palmiste", "tournesol"): return "nuts"
        if _has(name, "haricot", "niebe", "soja", "pois", "lentille", "voandzou", "bambara"): return "legume"
        if _has(name, "termite", "chenille", "criquet", "insecte", "larve", "sauterelle"): return "insect"
        return "meat"
    if cat == "starch":
        if _has(name, "bouillie", "porridge", "pap"): return "porridge"
        if _has(name, "pain", "baguette"): return "bread"
        if _has(name, "beignet", "biscuit", "gateau", "crepe", "cake", "croissant", "doughnut", "galette", "chips", "frites de"): return "snack"
        if _has(name, "farine", "semoule", "fonio", "grain", "grains", "sec", "seche", "tapioca", "amidon", "flocons", "cru", "crue") and not _has(name, "bouilli", "cuit", "cuite"):
            return "flour_raw"
        if _has(name, "couscous", "foufou", "fufu", "pate", "gari", "bobolo", "baton", "miondo", "boule", "attieke", "tapioca"): return "starch_ball"
        return "starch_cooked"
    if cat == "mixed_dish":
        types = ex.get("types") or []
        if _has(name, "bouillie", "porridge", "pap"): return "porridge"
        if _has(name, "jus", "soupe", "bouillon") and "m" not in types: return "soup"
        if "s" in types or _has(name, "sauce", "soupe", "ragout", "ndole", "eru", "okok", "koki sauce", "stew", "soup"): return "sauce"
        if "c" in types: return "starch_ball"
        if "sn" in types or _has(name, "beignet", "gateau", "pudding", "snack", "biscuit", "crepe", "cake"): return "snack"
        if _has(name, "koki", "pap", "pudding"): return "snack"
        return "meal"
    return "other"


def portions_for(entry: dict) -> list[dict]:
    """Liste de portions logiques pour l'entrée, avec une portion par défaut."""
    name = entry["names"]["fr"]
    prof = classify(entry)
    A, STD, SRC = "assumed", "standard_measure", "sourced"
    out: list[dict]
    if prof == "drink_liquid":
        out = [P("verre", 250, SRC, ml=250, source=S_GUIDE, note="verre de 250 ml (guide, liste de matériel) ; densité 1 g/ml supposée", default=True),
               P("bouteille_33cl", 330, STD, ml=330, note="densité 1 g/ml supposée"), P("bouteille_50cl", 500, SRC, ml=500, source=S_GUIDE, note="petite bouteille de 0,5 l (guide)")]
        if _has(name, "cafe", "the", "infusion", "tisane"):
            out = [P("tasse", 250, SRC, ml=250, source=S_GUIDE, note="tasse de 250 ml (guide) ; densité 1 g/ml supposée", default=True), P("verre", 250, SRC, ml=250, source=S_GUIDE)]
    elif prof == "drink_beer":
        out = [P("bouteille_33cl", 330, STD, ml=330, default=True, note="densité 1 g/ml supposée"), P("bouteille_65cl", 650, A, ml=650, note="grande bouteille ; à confirmer"), P("verre", 250, SRC, ml=250, source=S_GUIDE)]
    elif prof == "drink_wine":
        out = [P("verre_a_vin", 125, STD, ml=125, default=True, note="verre de vin standard"), P("verre", 250, SRC, ml=250, source=S_GUIDE)]
    elif prof == "drink_spirit":
        out = [P("dose", 40, STD, ml=40, default=True, note="dose de 4 cl")]
    elif prof == "fat":
        out = [P("cuillere_soupe", 10, SRC, source=S_GUIDE, note="huile : 10 g = 1 c. à soupe, 5 g = 1 c. à café (recettes 1, 2)", default=True), P("cuillere_cafe", 5, SRC, source=S_GUIDE)]
    elif prof == "seasoning":
        out = [P("pincee", 1, SRC, source=S_GUIDE, note="1 pincée (recettes 5, 6)"), P("cuillere_cafe", 2, SRC, source=S_GUIDE, note="sel iodé : 2 g = 1 c. à café rase (recette 1)", default=True)]
    elif prof == "stock_cube":
        out = [P("cube", 10, A, note="cube standard ; à confirmer selon la marque", default=True), P("pincee", 5, A, label="demi-cube")]
    elif prof == "milk":
        out = [P("verre", 250, SRC, ml=250, source=S_GUIDE, note="1 bol (ou 1 verre) de lait (guide, annexe) ; densité 1 g/ml supposée", default=True), P("bol", 250, SRC, ml=250, source=S_GUIDE)]
    elif prof == "yogurt":
        out = [P("pot", 125, STD, note="pot standard de 125 g", default=True), P("bol", 250, A)]
    elif prof == "cheese":
        out = [P("portion", 30, STD, note="portion standard de fromage", default=True)]
    elif prof == "dairy_other":
        out = [P("cuillere_soupe", 15, STD, default=True, note="15 g supposés (crème, lait concentré ou en poudre)")]
    elif prof == "fruit":
        fu = _fruit_unit(name)
        if fu:
            unit, label, note = fu
            out = [P(unit, 150, SRC, label=label, source=S_GUIDE, note=note, default=True)]
        else:
            out = [P("portion", 150, SRC, source=S_GUIDE, note="portion de fruit de 150 g (guide, annexe 9)", default=True), P("piece", 100, A, note="1 fruit moyen ; à peser")]
    elif prof == "fruit_dried":
        out = [P("poignee", 30, A, default=True, note="à peser")]
    elif prof == "leafy":
        out = [P("poignee", 100, SRC, source=S_GUIDE, note="1 poignée de feuilles découpées ≈ 100 g (2 poignées = 200 g, recettes 1, 2)", default=True),
               P("bol", 150, A, note="feuilles cuites ; à peser")]
    elif prof == "vegetable":
        if _has(name, "tomate"):
            out = [P("piece", 30, SRC, label="tomate moyenne", source=S_GUIDE, note="1 tomate de salade moyenne = 30 g ; 1 grosse = 50 g (recette 9, 1)", default=True), P("piece", 50, SRC, label="grosse tomate", source=S_GUIDE)]
            out[1]["id"] = "piece_grosse"
        elif _has(name, "oignon"):
            out = [P("piece", 30, SRC, label="oignon moyen", source=S_GUIDE, note="1 oignon moyen = 30 g ; 1 gros = 50 g (recettes 9, 1)", default=True), P("piece", 50, SRC, label="gros oignon", source=S_GUIDE)]
            out[1]["id"] = "piece_gros"
        elif _has(name, "piment"):
            out = [P("piece", 5, SRC, label="petit piment frais", source=S_GUIDE, note="recette 1", default=True)]
        elif _has(name, "gombo"):
            out = [P("piece", 17, SRC, label="gombo moyen", source=S_GUIDE, note="50 g = 3 gombos (recette 4)", default=True), P("poignee", 70, A)]
        elif _has(name, "carotte"):
            out = [P("piece", 100, SRC, label="carotte moyenne", source=S_GUIDE, note="50 g = 1/2 carotte (recette 8)", default=True)]
        elif _has(name, "haricot vert"):
            out = [P("poignee", 50, SRC, label="15 gousses", source=S_GUIDE, note="50 g = 15 gousses (recette 8)", default=True)]
        elif _has(name, "chou"):
            out = [P("portion", 50, SRC, label="1/4 de petit chou (≈ 50 g de portion)", source=S_GUIDE, default=True)]
        else:
            out = [P("portion", 80, A, note="portion de légume ; à peser", default=True), P("poignee", 50, A)]
    elif prof == "fish":
        out = [P("morceau", 100, SRC, source=S_GUIDE, note="portion de poisson 100 g (recettes 3, 5) ; 1/3 de poisson moyen", default=True),
               P("piece", 300, SRC, label="poisson moyen entier", source=S_GUIDE, note="1/3 d'un poisson moyen = 100 g (recette 2)")]
    elif prof == "fish_dried":
        out = [P("morceau", 30, A, note="poisson fumé ou séché ; à peser", default=True), P("piece", 120, SRC, label="½ poisson moyen fumé", source=S_GUIDE, note="120 g = 1/2 poisson moyen (recette 12)")]
    elif prof == "meat":
        out = [P("morceau", 100, SRC, source=S_GUIDE, note="viande 100-120 g sans os (recettes 8, 13)", default=True)]
    elif prof == "egg":
        out = [P("piece", 50, A, label="œuf", note="œuf moyen ; à peser", default=True)]
    elif prof == "nuts":
        out = [P("poignee", 30, A, default=True, note="à peser"), P("cuillere_soupe", 20, SRC, source=S_GUIDE, note="pâte d'arachide : 20 g = 1 c. à soupe (recette 3)")]
    elif prof == "legume":
        out = [P("bol", 150, A, note="légumineuses cuites ; à peser", default=True), P("cuillere_soupe", 15, A)]
    elif prof == "insect":
        out = [P("poignee", 30, A, default=True, note="à peser")]
    elif prof == "porridge":
        out = [P("bol", 250, SRC, ml=250, source=S_GUIDE, note="250 ml de bouillie (guide, annexe petit-déjeuner)", default=True), P("verre", 250, SRC, ml=250, source=S_GUIDE)]
    elif prof == "bread":
        out = [P("morceau", 80, A, label="tiers de baguette", note="1/3 de baguette (guide) × baguette de 250 g supposée", default=True), P("tranche", 30, A)]
    elif prof == "snack":
        out = [P("piece", 55, A, label="pièce (beignet, gâteau)", note="à peser", default=True), P("portion", 110, A, label="2 pièces")]
    elif prof == "flour_raw":
        out = [P("cuillere_soupe", 10, SRC, source=S_GUIDE, note="farine : 10 g = 1 c. à soupe rase (recettes 4, 5, 7)", default=True)]
        for words, unit, grams, note in GUIDE_UNITS:
            if _has(name, *words):
                out = [P(unit, grams, SRC, source=S_GUIDE, note=note, default=True)]
                break
    elif prof == "starch_ball":
        out = [P("boule", 200, A, note="boule de pâte/fufu/couscous servie ; à peser", default=True), P("assiette", 250, A), P("cuillere_soupe", 20, SRC, source=S_GUIDE, note="pâte : 20 g = 1 c. à soupe bombée (recette 6)")]
    elif prof == "starch_cooked":
        if _has(name, "igname", "macabo", "taro", "manioc", "patate", "plantain", "banane", "pomme de terre"):
            out = [P("assiette", 200, A, note="tubercule/plantain cuit ; à peser", default=True),
                   P("morceau", 25, SRC, source=S_GUIDE, label="morceau (boîte d'allumettes)", note="6 morceaux de la taille d'une petite boîte d'allumettes = 150 g (recette 8)")]
        else:
            out = [P("assiette", 200, A, note="riz/pâtes cuits servis ; à peser", default=True), P("bol", 150, A), P("cuillere_soupe", 20, A, note="cuillère à soupe de riz cuit ; à peser")]
    elif prof == "soup":
        out = [P("bol", 250, STD, ml=250, note="bol de 250 ml", default=True), P("louche", 250, SRC, ml=250, source=S_GUIDE, note="louche de 250 ml (guide, matériel)")]
    elif prof == "sauce":
        out = [P("louche", 250, SRC, ml=250, source=S_GUIDE, note="louche de 250 ml (guide, matériel) ; densité 1 g/ml supposée", default=True), P("bol", 250, STD, ml=250), P("cuillere_soupe", 20, A)]
    elif prof == "meal":
        out = [P("assiette", 350, A, note="plat complet servi ; à peser", default=True), P("bol", 250, A)]
    else:
        out = [P("portion", 100, A, note="portion générique ; à peser", default=True)]
    return out


def check_portions(entry: dict) -> list[str]:
    """Erreurs de logique : unité interdite pour la catégorie, absence/multiplicité de portion par défaut, grammes invalides."""
    errs: list[str] = []
    ps = entry.get("portions") or []
    if not ps:
        return ["aucune portion"]
    cat = entry.get("category") or "dish"
    forb = FORBIDDEN.get(cat, set())
    ids = [p["id"] for p in ps]
    if len(ids) != len(set(ids)):
        errs.append(f"unités en double {ids}")
    for p in ps:
        base_unit = p["id"].split("_grosse")[0].split("_gros")[0]
        if base_unit in forb:
            if base_unit in ("verre", "tasse") and classify(entry) in ("soup", "porridge"):
                continue                      # une bouillie ou une soupe se boit : le verre est logique
            errs.append(f"unité « {p['label_fr']} » illogique pour la catégorie {cat}")
        if not (p["grams"] > 0):
            errs.append(f"{p['id']}: grammes invalides")
        if p["basis"] not in ("sourced", "standard_measure", "assumed"):
            errs.append(f"{p['id']}: base inconnue {p['basis']!r}")
    if sum(1 for p in ps if p.get("default")) != 1:
        errs.append("il faut exactement une portion par défaut")
    return errs
