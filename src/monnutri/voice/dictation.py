"""Dictee d'un repas (F7, v1.5) : texte transcrit -> elements + grammes. Regles, sans modele, avec confiance prudente."""
from __future__ import annotations

import re

from ..models import Food, ScanItem
from ..search.food_search import FoodIndex, normalize

NUMBERS = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8}
HALF = r"(?:demi|demie|moitie)"
UNIT_ALIASES = {
    "cuilleres? a soupe": "cuillere_a_soupe", "cuilleres? a cafe": "cuillere_a_cafe", "louches?": "louche",
    "poignees?": "poignee", "assiettes?": "assiette", "bols?": "bol",
}
FILLER = {"j", "ai", "mange", "pris", "bu", "du", "de", "la", "le", "les", "des", "d", "l", "un", "une", "peu", "ce", "midi", "matin",
          "soir", "aussi", "et", "avec", "puis", "plus", "mon", "ma", "mes", "repas", "petit", "dejeuner", "diner"}
_NUM_RE = r"(?:\d+(?:[.,]\d+)?|" + "|".join(NUMBERS) + r")"
_G_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:g|gr|grammes?)\b")


def _to_num(s: str) -> float:
    return NUMBERS[s] if s in NUMBERS else float(s.replace(",", "."))


def parse_dictation(text: str, foods: dict[str, Food], table: dict, min_match: float = 0.65) -> tuple[list[ScanItem], list[str]]:
    index = FoodIndex(foods)
    # la ponctuation separe d'abord (normalize() la supprimerait), puis les mots de liaison
    chunks = [normalize(c) for c in re.split(r"[,;.]", text)]
    segments = [s.strip() for c in chunks for s in re.split(r"\b(?:et|avec|puis|plus)\b", c) if s.strip()]
    items: list[ScanItem] = []
    unresolved: list[str] = []
    for seg in segments:
        grams: float | None = None
        qty: float | None = None
        m = _G_RE.search(seg)
        if m:
            grams = float(m.group(1).replace(",", "."))
            seg = seg.replace(m.group(0), " ")
        else:
            for pat, unit in UNIT_ALIASES.items():
                um = re.search(rf"(?:({_NUM_RE})\s+)?({HALF}\s+)?({pat})\b", seg)
                if um:
                    q = (_to_num(um.group(1)) if um.group(1) else 1.0) * (0.5 if um.group(2) else 1.0)
                    grams = q * table["units_g"][unit]
                    seg = seg.replace(um.group(0), " ")
                    break
        if grams is None:
            nm = re.match(rf"\s*({_NUM_RE})\s+", seg)
            if nm:
                qty = _to_num(nm.group(1))
                seg = seg[nm.end():]
        phrase = " ".join(t for t in seg.split() if t not in FILLER)
        if not phrase:
            continue
        found = index.search(phrase, limit=1, min_score=min_match)
        if not found:
            unresolved.append(phrase)
            continue
        food, score = found[0].food, found[0].score
        conf = score
        if grams is None:   # portion non donnee -> valeur par defaut x quantite, et a confirmer
            grams = float(table["default_grams_by_category"].get(food.category, 100)) * (qty or 1.0)
            conf = min(score, 0.5)
        items.append(ScanItem(food.id, grams, conf, False, phrase))
    return items, unresolved
