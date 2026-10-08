"""Liens plats <-> ingrédients : chaque plat composé (et chaque recette) pointe vers les aliments simples qui le composent.

`components` : [{text, food_id|None, grams|None, match, note}] ; `used_in` (index inverse) se calcule avec `used_in_index`.
Un ingrédient GÉNÉRIQUE (« épices », « légume », « herbes ») n'est pas relié : il n'a pas de composition propre (food_id = None, note explicite).
"""
from __future__ import annotations

import re
from collections import defaultdict

from .names import fold, similarity, split_state
from .portions import classify

# clé (normalisée) -> (requêtes de recherche, catégories admises, état préféré) ; None = ingrédient générique non relié
G = None
ALIASES: dict[str, tuple | None] = {
    # sel, assaisonnements
    "salt": (["sel"], ["seasoning"], None), "sel": (["sel"], ["seasoning"], None), "sel iode": (["sel iodé", "sel"], ["seasoning"], None),
    "maggi cube": (["bouillon cube", "bouillon"], ["seasoning"], None), "bouillon cube": (["bouillon cube", "bouillon"], ["seasoning"], None), "stock cube": (["bouillon cube"], ["seasoning"], None),
    "pepper": (["piment"], ["vegetable", "seasoning"], "raw"), "dry pepper": (["piment sec", "piment"], ["vegetable", "seasoning"], "dried"), "fresh pepper": (["piment frais", "piment"], ["vegetable", "seasoning"], "raw"),
    "piment": (["piment"], ["vegetable", "seasoning"], "raw"), "paper": (["piment"], ["vegetable", "seasoning"], "raw"), "green pepper": (["poivron vert", "poivron"], ["vegetable"], "raw"),
    "garlic": (["ail"], ["vegetable", "seasoning"], "raw"), "ail": (["ail"], ["vegetable", "seasoning"], "raw"), "ginger": (["gingembre"], ["vegetable", "seasoning"], "raw"),
    "onion": (["oignon"], ["vegetable"], "raw"), "onions": (["oignon"], ["vegetable"], "raw"), "oignon": (["oignon"], ["vegetable"], "raw"),
    "tomato": (["tomate"], ["vegetable"], "raw"), "tomatoe": (["tomate"], ["vegetable"], "raw"), "fresh tomato": (["tomate"], ["vegetable"], "raw"), "fresh tomatoe": (["tomate"], ["vegetable"], "raw"),
    "tomate": (["tomate"], ["vegetable"], "raw"), "tomate mure": (["tomate"], ["vegetable"], "raw"), "tomate fraiche": (["tomate"], ["vegetable"], "raw"),
    "lemon": (["citron"], ["fruit", "vegetable"], "raw"), "citron": (["citron"], ["fruit", "vegetable"], "raw"), "sugar": (["sucre"], ["other", "seasoning"], None), "sucre": (["sucre"], ["other", "seasoning"], None),
    "tamarind pulp extract": (["tamarin"], ["fruit", "other"], None),
    # huiles
    "palm oil": (["huile de palme rouge"], ["fat"], None), "red palm oil": (["huile de palme rouge"], ["fat"], None), "huile rouge": (["huile de palme rouge"], ["fat"], None), "huile": (["huile"], ["fat"], None),
    "oil": (["huile"], ["fat"], None), "vegetable oil": (["huile"], ["fat"], None), "groundnut oil": (["huile d'arachide"], ["fat"], None), "peanut oil": (["huile d'arachide"], ["fat"], None),
    "huile d arachide": (["huile d'arachide"], ["fat"], None), "cotton oil": (["huile de coton"], ["fat"], None), "potash cotton oil": (["huile de coton"], ["fat"], None),
    # protéines
    "groundnut": (["arachide"], ["protein"], None), "roasted groundnut": (["arachide grillée", "arachide"], ["protein"], "grilled"), "dried groundnut": (["arachide séchée", "arachide"], ["protein"], "dried"),
    "groundnut paste": (["pâte d'arachide"], ["protein"], None), "fresh groundnut": (["arachide fraîche", "arachide"], ["protein"], "raw"), "arachide": (["arachide"], ["protein"], None),
    "egusi seed": (["graines de melon", "egusi"], ["protein"], None), "melon seed": (["graines de melon", "egusi"], ["protein"], None), "pumpkin seed": (["graines de courge"], ["protein"], None),
    "red bean": (["haricot rouge"], ["protein"], None), "boiled red bean": (["haricot rouge"], ["protein"], "boiled"), "cowpea": (["niébé"], ["protein"], None), "soybean": (["soja"], ["protein"], None),
    "smoked fish": (["poisson fumé"], ["protein"], "smoked"), "poisson fume": (["poisson fumé"], ["protein"], "smoked"), "dried fish": (["poisson séché", "poisson sec"], ["protein"], "dried"),
    "fish": (["poisson"], ["protein"], None), "fresh fish": (["poisson frais", "poisson"], ["protein"], "raw"), "raw fish": (["poisson frais", "poisson"], ["protein"], "raw"), "poisson": (["poisson"], ["protein"], None),
    "crayfish": (["écrevisse", "crevette séchée", "crevette"], ["protein"], "dried"), "dried shrimp": (["crevette séchée", "crevette"], ["protein"], "dried"), "ecrevisses seches": (["écrevisse", "crevette séchée"], ["protein"], "dried"),
    "cow meat": (["viande de bœuf"], ["protein"], None), "dried cow meat": (["viande de bœuf séchée", "viande de bœuf"], ["protein"], "dried"), "viande de boeuf": (["viande de bœuf"], ["protein"], None),
    "beef": (["viande de bœuf"], ["protein"], None), "cow skin": (["peau de bœuf", "peau de vache"], ["protein"], None), "chicken": (["poulet"], ["protein"], None), "poulet": (["poulet"], ["protein"], None),
    "snail": (["escargot"], ["protein"], None), "egg yolk": (["jaune d'œuf"], ["protein"], None), "milk": (["lait"], ["dairy"], None), "caterpillar": (["chenille"], ["protein"], None), "termites": (["termite"], ["protein"], None),
    # féculents
    "rice": (["riz"], ["starch"], None), "riz": (["riz"], ["starch"], None), "maize": (["maïs"], ["starch"], None), "maize grain": (["maïs grain", "maïs"], ["starch"], None), "maize grains": (["maïs grain", "maïs"], ["starch"], None),
    "fresh maize": (["maïs frais"], ["starch"], "raw"), "maize flour": (["farine de maïs"], ["starch"], None), "farine de mais": (["farine de maïs"], ["starch"], None), "millet flour": (["farine de mil", "mil"], ["starch"], None),
    "cereal flour": (["farine de céréales", "farine de mil", "farine de sorgho"], ["starch"], None), "flour": (["farine"], ["starch"], None), "gari": (["gari"], ["starch"], None),
    "fermented cassava flour": (["farine de manioc fermentée", "farine de manioc", "gari"], ["starch"], None), "fermented cassava paste": (["manioc pâte", "pâte de manioc"], ["starch"], None),
    "cassava tuber": (["manioc"], ["starch"], None), "cassava tubers": (["manioc"], ["starch"], None), "raw cassava": (["manioc cru", "manioc"], ["starch"], "raw"), "manioc": (["manioc"], ["starch"], None),
    "cocoyam tuber": (["macabo", "taro"], ["starch"], None), "macabo tuber": (["macabo"], ["starch"], None), "macabo": (["macabo"], ["starch"], None), "taro": (["taro"], ["starch"], None),
    "irish potato": (["pomme de terre"], ["starch"], None), "potato": (["pomme de terre"], ["starch"], None), "pomme de terre": (["pomme de terre"], ["starch"], None), "sweet potatoe": (["patate douce"], ["starch"], None), "patate douce": (["patate douce"], ["starch"], None),
    "yam tuber": (["igname"], ["starch"], None), "yams tuber": (["igname"], ["starch"], None), "igname": (["igname"], ["starch"], None),
    "plantain": (["plantain"], ["starch", "fruit"], None), "green plantain": (["plantain vert", "plantain non mûr", "plantain"], ["starch", "fruit"], None), "banane plantain verte": (["plantain vert", "plantain"], ["starch", "fruit"], None),
    "banana": (["banane"], ["fruit", "starch"], None), "unripe banana": (["banane verte", "banane non mûre", "banane"], ["fruit", "starch"], None), "banane": (["banane"], ["fruit", "starch"], None),
    "palm nut pulp": (["pulpe de noix de palme", "noix de palme"], ["fat", "fruit", "protein", "other"], None), "palm nut": (["noix de palme"], ["fat", "fruit", "protein", "other"], None), "fresh palm nut": (["noix de palme"], ["fat", "fruit", "protein", "other"], None),
    # légumes
    "okra": (["gombo"], ["vegetable"], None), "okra fruit": (["gombo"], ["vegetable"], None), "okra fruits": (["gombo"], ["vegetable"], None), "raw okra fruit": (["gombo"], ["vegetable"], "raw"), "dried okra fruit": (["gombo séché", "gombo"], ["vegetable"], "dried"),
    "gombo": (["gombo"], ["vegetable"], None), "carrot": (["carotte"], ["vegetable"], None), "carotte": (["carotte"], ["vegetable"], None), "cassava leave": (["feuilles de manioc"], ["vegetable"], None), "feuilles de manioc": (["feuilles de manioc"], ["vegetable"], None),
    "gnetum africanum leave": (["gnetum", "feuilles de gnetum"], ["vegetable"], None), "gnetum leave": (["gnetum", "feuilles de gnetum"], ["vegetable"], None), "huckleberry leave": (["morelle noire", "feuilles de morelle"], ["vegetable"], None),
    "huckle berry leave": (["morelle noire", "feuilles de morelle"], ["vegetable"], None), "solanum nigrum leave": (["morelle noire", "feuilles de morelle"], ["vegetable"], None), "pumpkin leave": (["feuilles de courge"], ["vegetable"], None),
    "amaranthus leave": (["amarante", "feuilles d'amarante"], ["vegetable"], None), "vernonia leave": (["ndolè", "vernonia", "feuilles de ndolè"], ["vegetable"], None), "bitter leave": (["ndolè", "vernonia"], ["vegetable"], None),
    "garden eggplant leave": (["feuilles d'aubergine", "aubergine"], ["vegetable"], None), "hibiscus sabdariffa leaves": (["oseille de guinée", "oseille", "foléré"], ["vegetable"], None), "corchorus olitorius leave": (["corète", "corète potagère"], ["vegetable"], None),
    "corchorus leave": (["corète", "corète potagère"], ["vegetable"], None), "okra leave": (["feuilles de gombo", "gombo"], ["vegetable"], None), "okra leaves": (["feuilles de gombo", "gombo"], ["vegetable"], None), "cocoyam leave": (["feuilles de macabo", "feuilles de taro"], ["vegetable"], None),
    "water leave": (["feuilles de talinum", "pourpier"], ["vegetable"], None), "brassica deracea leave": (["chou"], ["vegetable"], None), "sorrel": (["oseille"], ["vegetable"], None), "eggplants": (["aubergine"], ["vegetable"], None), "aubergines": (["aubergine"], ["vegetable"], None),
    "feuilles de morelle noire": (["morelle noire", "feuilles de morelle"], ["vegetable"], None), "macabo leaves": (["feuilles de macabo", "feuilles de taro"], ["vegetable"], None), "feuilles de macabo": (["feuilles de macabo", "feuilles de taro"], ["vegetable"], None),
    # génériques non reliés
    "spices": G, "spice": G, "local spices": G, "ground spices": G, "epices": G, "epices locales": G, "green herbs": G, "green herb": G, "vegetable": G, "leafy vegetable": G, "green leafy vegetable": G, "green vegetable": G,
    "green leave": G, "meat stock": G, "potash": G, "dalan": G, "triumfetta pentandra bark extracts": G, "steamed paste from maize flour": G, "maize paste": G, "fermented maize paste": G, "cassia tora leave": G,
}
GROUPS = {   # ingrédient dont l'espèce n'est pas précisée : candidats, pas de lien unique
    "smoked fish": ("fish", "smoked"), "poisson fume": ("fish", "smoked"), "dried fish": ("fish", "dried"), "poisson sec": ("fish", "dried"), "poisson seche": ("fish", "dried"),
    "fish": ("fish", None), "poisson": ("fish", None), "fresh fish": ("fish", "raw"), "raw fish": ("fish", "raw"), "poisson frais": ("fish", "raw"), "poisson fume ou frais": ("fish", None),
    "poissonfume": ("fish", "smoked"), "viande": ("meat", None), "meat": ("meat", None),
}
IGNORED = {"water", "eau", "fresh", "boiled", "cooked", "drained", "raw", "dried", "without salt", "with salt", "as part of a recipe", "boiled without salt", "leaves", "fruit"}
NO_DATA = {"melon seed", "graines de melon", "water leave", "crayfish or smoked fish", "herbe a elephant", "natron", "potash cotton oil", "potash cotton oil or groundnut oil", "potasse naturelle",
           "gnangnan", "feuilles de dah", "jus de citron ou de tamarin ou une", "fermented maize paste or flour", "poudre de feuilles de baobab seches", "groundnut fresh fish", "egusi", "egusi seed", "egusi seed small", "melon seed egusi", "attieke", "natron potasse", "potash kilbu cotton oil", "potash kilbu cotton oil or groundnut oil", "herbe a elephant pennisetum",
           "ricinodendron", "feuilles de piment", "jeunes cabosses de cacao", "jeunes feuilles de palmier", "feuilles de pai", "feuilles de saka a", "feuilles de sissongo", "jeunes feuilles de sissongo",
           "jeunes pousses de sissongo", "cow skin", "peau de boeuf", "mushroom", "wild spinach", "akpi grains", "soumara", "soumara poudre", "feuilles de kloala", "feuilles de tikliti", "akpi grains", "feuilles vertes", "gombo sec poudre", "poudre de feuilles de baobab seches"}
# approximations assumées : même plante, forme différente (séchée / en poudre) -> lien marqué `approx`
APPROX = {
    "poudre de feuilles de baobab": (["feuilles de baobab"], ["vegetable"], None), "poudre de feuilles de baobab seches": (["feuilles de baobab"], ["vegetable"], None),
    "poudre de feuilles de lalo corete": (["corète potagère"], ["vegetable"], None), "feuilles fraiches de lalo corete": (["corète potagère"], ["vegetable"], None),
    "poudre de gombo": (["gombo séché", "gombo"], ["vegetable"], None), "jeunes feuilles de taro": (["feuilles de macabo"], ["vegetable"], None), "igname seche": (["igname"], ["starch"], None),
    "folere hibiscus sabdariffa": (["oseille"], ["vegetable"], None), "pulpe de noix de palme": (["noix de palme"], ["protein", "fat", "fruit", "other"], None),
}
ALIASES.update({
    "haricot": (["haricot rouge"], ["protein"], None), "haricot sec rouge ou blanc": (["haricot rouge"], ["protein"], None), "soja vert": (["soja"], ["protein"], None), "pois bambara": (["pois bambara"], ["protein"], None),
    "farine de fonio": (["fonio"], ["starch"], None), "farine de mil": (["farine de mil", "mil"], ["starch"], None), "farine de manioc": (["farine de manioc"], ["starch"], None), "pate de pistache": (["pistache"], ["protein"], None),
    "hibiscus sabdariffa leave": (["oseille"], ["vegetable"], None), "farine de manioc kongode": (["farine de manioc"], ["starch"], None),
    "huile de palme": (["huile de palme rouge"], ["fat"], None), "huile rouge ou raffinee": (["huile de palme rouge"], ["fat"], None), "haricot rouge ou blanc": (["haricot rouge"], ["protein"], None),
    "soja vert grains": (["soja"], ["protein"], None), "pate de manioc": (["manioc pâte", "pâte de manioc"], ["starch"], None), "macabo taro": (["macabo", "taro"], ["starch"], None),
    "feuilles de melon": (["feuilles de courge ou feuilles de melon"], ["vegetable"], None), "termites ecrasees": (["termite"], ["protein"], None), "pois bambara vouandzou": (["pois bambara"], ["protein"], None),
    "arachide pilee": (["arachide"], ["protein"], None), "maggi": (["bouillon cube"], ["seasoning"], None), "gnetum leave": (["gnetum", "feuilles de gnetum"], ["vegetable"], None),
    "eggplant": (["aubergine"], ["vegetable"], None), "cassava leave": (["feuilles de manioc"], ["vegetable"], None), "feuilles de manioc": (["feuilles de manioc"], ["vegetable"], None),
    "huile d arachide": (["huile d'arachide"], ["fat"], None), "poisson fume": (["poisson fumé"], ["protein"], "smoked"),
})
GENERIC_NOTE = "ingrédient générique ou sans composition publiée : non relié à un aliment"


def containment(q: str, v: str) -> float:
    """Tous les mots de la requête figurent dans le nom : 0,75 + 0,25 x (part des mots du nom couverte par la requête)."""
    cq, _ = split_state(q); cv, _ = split_state(v)
    if not cq or not cq <= cv:
        return 0.0
    return 0.75 + 0.25 * len(cq) / len(cv)


def _candidates(foods: list[dict]) -> list[tuple[dict, list[str], str]]:
    out = []
    for f in foods:
        if f["category"] in ("mixed_dish", "drink"):
            continue
        variants = [f["names"]["fr"]] + ([f["names"]["en"]] if f["names"].get("en") else []) + [s["text"] for s in f["synonyms"] if s.get("lang") in ("fr", "en", "local", None)]
        out.append((f, variants, split_state(f["names"]["fr"], f.get("extras", {}).get("cooking"))[1]))
    return out


def _find(queries, cats, state, cands, default_state=None):
    state = state or default_state
    best, best_s = None, 0.0
    for f, variants, st in cands:
        if cats and f["category"] not in cats:
            continue
        s = max(max(similarity(q, v), containment(q, v)) for q in queries for v in variants)
        if s < 0.74:
            continue
        if state:
            s += 0.15 if st == state else (-0.10 if st not in ("unspecified",) else 0.0)
        s += 0.02 * (8 - len(f["nutrient_gaps"])) / 8
        s -= 0.03 if len(f["names"]["fr"]) > 70 else 0.0
        if s > best_s:
            best, best_s = f, s
    return best, best_s


def resolve(text: str, cands, default_state: str | None = None) -> dict:
    key = fold(re.sub(r"\([^)]*\)", "", text) if "(" in text and text.lower().startswith(("egusi", "melon", "folere")) is False else text).strip()
    key = re.sub(r"\bleaves\b", "leave", re.sub(r"\s+", " ", key))
    full = re.sub(r"\s+", " ", fold(text)).strip()
    if full in APPROX:
        key = full
    if key in APPROX:
        f, s_ = _find(*APPROX[key], cands, default_state)
        if f:
            return {"text": text, "food_id": f["id"], "match": "approx", "score": round(s_, 2), "note": "même plante, forme différente (séchée, en poudre ou jeune pousse) : valeurs approchées"}
    if key in IGNORED:
        return {"text": text, "food_id": None, "match": "ignored", "note": "précision de préparation, pas un ingrédient"}
    if key in GROUPS:
        kind, state = GROUPS[key]
        picks = []
        for f, variants, st in cands:
            prof = classify(f)
            if (kind == "fish" and prof in ("fish", "fish_dried")) or (kind == "meat" and prof == "meat"):
                if state is None or st == state or (state == "dried" and prof == "fish_dried") or (state == "smoked" and st == "smoked"):
                    picks.append(f)
        picks.sort(key=lambda f: (len(f["nutrient_gaps"]), f["id"]))
        return {"text": text, "food_id": None, "match": "group", "candidates": [f["id"] for f in picks[:8]], "note": "espèce non précisée : plusieurs aliments possibles"}
    if key in NO_DATA:
        return {"text": text, "food_id": None, "match": "generic", "note": "ingrédient sans composition publiée dans les sources lues"}
    if key in ALIASES:
        spec = ALIASES[key]
        if spec is None:
            return {"text": text, "food_id": None, "match": "generic", "note": GENERIC_NOTE}
        f, s = _find(*spec, cands, default_state)
        if f:
            return {"text": text, "food_id": f["id"], "match": "alias", "score": round(s, 2)}
        return {"text": text, "food_id": None, "match": "unresolved", "note": f"aucun aliment correspondant à « {spec[0][0]} » dans la base"}
    f, s = _find([text], None, None, cands, default_state)
    if f and s >= 0.8:
        return {"text": text, "food_id": f["id"], "match": "name", "score": round(s, 2)}
    return {"text": text, "food_id": None, "match": "unresolved", "note": "ingrédient non reconnu"}


def link_all(foods: list[dict], dishes: list[dict]) -> dict:
    cands = _candidates(foods)
    stats = {"linked": 0, "generic": 0, "unresolved": 0, "dishes_linked": 0}
    unresolved: dict[str, int] = defaultdict(int)

    def add(e: dict, texts: list[tuple[str, float | None]], default_state: str | None = None):
        comps = []
        for text, grams in texts:
            r = resolve(text, cands, default_state)
            if r["match"] == "ignored":
                continue
            if grams is not None:
                r["grams"] = float(grams)
            comps.append(r)
            if r["match"] in ("alias", "name", "approx"): stats["linked"] += 1
            elif r["match"] == "generic": stats["generic"] += 1
            elif r["match"] == "group": stats["group"] = stats.get("group", 0) + 1
            else:
                stats["unresolved"] += 1; unresolved[text] += 1
        if comps:
            e["components"] = comps
            stats["dishes_linked"] += 1

    for f in foods:
        if f["category"] != "mixed_dish":
            continue
        ex = f.get("extras", {})
        texts = ex.get("ingredients_text") or ex.get("ingredients") or []
        if not texts and ex.get("description_en"):
            parts = [p.strip() for p in ex["description_en"].split(",") if p.strip()]
            parts = [p for p in parts if fold(re.sub(r"\([^)]*\)", "", p)).strip() not in IGNORED]
            known = [p for p in parts if fold(re.sub(r"\([^)]*\)", "", p)).strip() in ALIASES or fold(p).strip() in GROUPS]
            texts = parts if len(parts) >= 3 and len(known) >= 2 else []
        if len(texts) >= 2:
            add(f, [(t, None) for t in texts])
    for d in dishes:
        ings = d.get("extras", {}).get("ingredients", [])
        add(d, [(i["name"], i["grams_raw"]) for i in ings], default_state="raw")
    return {**stats, "unresolved_top": sorted(unresolved.items(), key=lambda kv: -kv[1])[:60]}


def used_in_index(foods: list[dict], dishes: list[dict]) -> dict[str, list[str]]:
    """Index inverse : id d'ingrédient -> ids des plats qui l'utilisent."""
    idx: dict[str, list[str]] = defaultdict(list)
    for e in foods + dishes:
        for c in e.get("components", []):
            if c.get("food_id"):
                idx[c["food_id"]].append(e["id"])
    return {k: sorted(set(v)) for k, v in idx.items()}
