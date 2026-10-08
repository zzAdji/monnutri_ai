"""Base de connaissances validee + recherche de passages (TF-IDF, sans dependance)."""
from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from ..search.food_search import normalize

STOP = {"le", "la", "les", "un", "une", "des", "de", "du", "d", "l", "et", "ou", "a", "au", "aux", "en", "est", "que", "qui",
        "ce", "se", "sur", "pour", "dans", "par", "the", "of", "and", "is", "in", "to", "a", "an", "it", "ton", "ta", "tes", "mon", "ma", "mes",
        "je", "tu", "il", "on", "ne", "pas", "plus", "comment", "quoi", "what", "how", "my", "your", "i", "do", "does"}

DEFAULT_KB = Path(__file__).resolve().parents[3] / "data" / "knowledge_seed.json"


def tokens(text: str) -> list[str]:
    return [t for t in normalize(text).split() if t not in STOP and len(t) > 1]


def _stem(t: str) -> str:  # pluriels simples
    return t[:-1] if len(t) > 3 and t.endswith("s") else t


@dataclass(frozen=True)
class Passage:
    id: str
    text: str
    lang: str = "fr"
    topic: str = ""
    validated_by: str | None = None


class KnowledgeBase:
    def __init__(self, passages: list[Passage], allow_unvalidated: bool = False):
        # Garde-fou : en production, seuls les passages valides par un professionnel sont utilisables.
        self.passages = [p for p in passages if allow_unvalidated or p.validated_by]
        self._tf = [Counter(_stem(t) for t in tokens(p.text + " " + p.topic)) for p in self.passages]
        n = max(1, len(self.passages))
        df = Counter(t for tf in self._tf for t in tf)
        self._idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self._norm = [math.sqrt(sum((c * self._idf[t]) ** 2 for t, c in tf.items())) or 1.0 for tf in self._tf]

    def search(self, question: str, lang: str | None = None, limit: int = 3, min_score: float = 0.12) -> list[tuple[Passage, float]]:
        q = Counter(_stem(t) for t in tokens(question))
        qn = math.sqrt(sum((c * self._idf.get(t, 1.0)) ** 2 for t, c in q.items())) or 1.0
        out = []
        for p, tf, norm in zip(self.passages, self._tf, self._norm):
            if lang and p.lang != lang:
                continue
            dot = sum(c * self._idf.get(t, 1.0) * tf[t] * self._idf[t] for t, c in q.items() if t in tf)
            score = dot / (qn * norm)
            if score >= min_score:
                out.append((p, score))
        out.sort(key=lambda x: (-x[1], x[0].id))
        return out[:limit]


def load_knowledge(path: str | Path | None = None, allow_unvalidated: bool = False) -> KnowledgeBase:
    raw = json.load(open(path or DEFAULT_KB, encoding="utf-8"))
    ps = [Passage(p["id"], p["text"], p.get("lang", "fr"), p.get("topic", ""), p.get("validated_by")) for p in raw["passages"]]
    return KnowledgeBase(ps, allow_unvalidated=allow_unvalidated)
