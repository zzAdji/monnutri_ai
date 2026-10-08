"""Boissons naturelles du pays : étiquetage des boissons issues des sources + entrées à documenter + eau."""
from __future__ import annotations

from ..foodbase.names import fold, tokens

NATURAL_WORDS = ("jus", "nectar", "canne", "coco", "palme", "raphia", "millet", "traditionnel", "infusion", "tisane", "the ", "cafe", "bissap", "gingembre", "baobab",
                 "tamarin", "corossol", "citronnelle", "hibiscus", "eau", "lait", "mil ")
NOT_NATURAL = ("soda", "cola", "gazeuse", "whisky", "spiritueux", "liqueur", "limonade", "energisant")
ALL = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]
DRAFT = {"status": "draft", "by": None, "on": None}

# (nom, synonymes, note) : AUCUNE composition dans les sources lues -> nutriments inconnus (à documenter), mais saisissables dès maintenant
TO_DOCUMENT = [
    ("Bissap (jus d'hibiscus)", ["jus de bissap", "jus d'hibiscus", "Hibiscus sabdariffa (boisson)"], ("bissap", "jus d hibiscus")),
    ("Jus de gingembre", ["gingembre (boisson)", "jus de gingembre frais"], ("jus de gingembre",)),
    ("Jus de baobab", ["boisson de pain de singe", "jus de fruit de baobab"], ("jus de baobab",)),
    ("Jus de tamarin", ["boisson de tamarin"], ("jus de tamarin",)),
    ("Eau de coco", ["eau de noix de coco"], ("eau de coco",)),
    ("Jus de corossol", ["boisson de corossol", "jus de soursop"], ("corossol",)),
    ("Infusion de citronnelle", ["tisane de citronnelle", "thé de citronnelle"], ("citronnelle",)),
]


def _exists(foods: list[dict], phrases: tuple[str, ...]) -> bool:
    """Une entrée (de n'importe quelle catégorie) porte déjà ce nom ou ce synonyme : on ne crée pas de doublon."""
    for f in foods:
        text = fold(" ".join([f["names"]["fr"], f["names"].get("en") or ""] + [x["text"] for x in f["synonyms"]]))
        if any(fold(p) in text for p in phrases):
            return True
    return False


def local_drinks(foods: list[dict], next_id: int) -> list[dict]:
    # 1) étiquetage des boissons déjà dans les sources
    for f in foods:
        if f["category"] != "drink":
            continue
        name = " " + fold(f["names"]["fr"] + " " + (f["names"].get("en") or "")) + " "
        tags = set(f.get("tags", [])) | {"boisson"}
        if any(w in name for w in NATURAL_WORDS) and not any(w in name for w in NOT_NATURAL) and not (" biere " in name and "traditionn" not in name and "millet" not in name and " mil " not in name):
            tags.add("boisson_naturelle")
        f["tags"] = sorted(tags)
    out: list[dict] = []
    # 2) eau : valeurs nulles par définition (le sodium d'une eau minérale varie : à renseigner si connu)
    if not any(f["category"] == "drink" and fold(f["names"]["fr"]).strip() in ("eau", "eau plate", "eau de boisson") for f in foods):
        out.append({"id": f"F{next_id + len(out):03d}", "names": {"fr": "Eau de boisson", "en": "Drinking water"}, "synonyms": [{"text": "eau", "lang": "fr"}, {"text": "eau plate", "lang": "fr"}, {"text": "eau en sachet", "lang": "fr"}],
                    "category": "drink", "per_100g": {k: 0 for k in ALL}, "provenance": {"source_id": "S8", "confidence": "calculated"}, "nutrient_gaps": [],
                    "tags": ["boisson", "boisson_naturelle"], "hidden_sodium_sources": [], "validation": dict(DRAFT),
                    "quality_flags": ["EAU_PAR_DEFINITION: 0 kcal et 0 g de macronutriments par définition ; sodium noté 0 (varie selon l'eau, négligeable pour un repas)"], "extras": {}})
    # 3) boissons du pays sans composition dans les sources
    for name, syn, keys in TO_DOCUMENT:
        if _exists(foods + out, keys):
            continue
        out.append({"id": f"F{next_id + len(out):03d}", "names": {"fr": name}, "synonyms": [{"text": s, "lang": "fr"} for s in syn], "category": "drink",
                    "per_100g": {k: 0 for k in ALL}, "provenance": {"source_id": "S8", "confidence": "estimated"}, "nutrient_gaps": list(ALL),
                    "tags": ["boisson", "boisson_naturelle", "a_documenter"], "hidden_sodium_sources": [], "validation": dict(DRAFT),
                    "quality_flags": ["A_DOCUMENTER: aucune composition dans les sources lues ; entrée créée pour pouvoir être saisie, tous les nutriments sont inconnus"], "extras": {}})
    return out
