"""Recherche d'aliments tolerante aux fautes, aux accents et aux synonymes (M4). Sans modele, sans reseau."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

from ..models import Food


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower().replace("œ", "oe"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", text).strip()


def _trigrams(s: str) -> set[str]:
    s = f"  {s} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def _dice(a: str, b: str) -> float:
    ta, tb = _trigrams(a), _trigrams(b)
    return 2 * len(ta & tb) / (len(ta) + len(tb)) if ta and tb else 0.0


def _sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if len(a) >= 3 and (b.startswith(a) or a.startswith(b)):
        return 0.92
    base = max(SequenceMatcher(None, a, b).ratio(), _dice(a, b))
    return base * (min(len(a), len(b)) / max(len(a), len(b)))  # penalise les longueurs trop differentes


def score_query(query: str, variants: list[str]) -> float:
    q = normalize(query)
    if not q:
        return 0.0
    best = 0.0
    for v in variants:
        best = max(best, _sim(q, v))
        for qt in q.split():  # mot a mot, legerement penalise
            for vt in v.split():
                best = max(best, 0.9 * _sim(qt, vt))
    return best


@dataclass(frozen=True)
class Match:
    food: Food
    score: float


class FoodIndex:
    def __init__(self, foods: dict[str, Food]):
        self._variants = {
            fid: [normalize(f.name)] + [normalize(s) for s in f.synonyms] for fid, f in foods.items()
        }
        self._foods = foods

    def search(self, query: str, limit: int = 5, min_score: float = 0.6) -> list[Match]:
        scored = [Match(self._foods[fid], score_query(query, vs)) for fid, vs in self._variants.items()]
        scored = [m for m in scored if m.score >= min_score]
        scored.sort(key=lambda m: (-m.score, m.food.id))
        return scored[:limit]
