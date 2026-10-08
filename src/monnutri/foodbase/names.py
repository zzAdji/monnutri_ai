"""Normalisation des noms d'aliments et détection de doublons (même aliment + même état de cuisson)."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

STOP = {"de", "du", "des", "d", "la", "le", "les", "l", "au", "aux", "a", "et", "en", "avec", "sans", "ou", "un", "une", "the", "of", "and", "with", "in"}
STATE_WORDS = {
    "cru": "raw", "crue": "raw", "crus": "raw", "crues": "raw", "raw": "raw", "frais": "raw", "fraiche": "raw", "fraiches": "raw",
    "bouilli": "boiled", "bouillis": "boiled", "boiled": "boiled", "cuit": "boiled", "cuite": "boiled", "cuits": "boiled", "cuites": "boiled", "cooked": "boiled", "eau": None,
    "frit": "fried", "frite": "fried", "frits": "fried", "frites": "fried", "fried": "fried",
    "grille": "grilled", "grillee": "grilled", "grilles": "grilled", "grillees": "grilled", "grilled": "grilled", "roti": "grilled", "rotie": "grilled", "roasted": "grilled",
    "fume": "smoked", "fumee": "smoked", "fumes": "smoked", "smoked": "smoked", "seche": "dried", "sec": "dried", "seches": "dried", "dried": "dried", "sechee": "dried",
    "braise": "stewed", "braisee": "stewed", "etuve": "stewed", "etuvee": "stewed", "stewed": "stewed", "vapeur": "steamed", "steamed": "steamed", "four": "baked", "baked": "baked",
}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("œ", "oe").replace("’", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def singular(t: str) -> str:
    return t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t


def tokens(name: str) -> list[str]:
    folded = re.sub(r"\bsans (\w+)", r"no\1", fold(name))          # « sans sel » != « avec sel »
    return [singular(t) for t in folded.split() if t not in STOP and (len(t) > 1 or t.isdigit())]


def split_state(name: str, cooking: str | None = None) -> tuple[frozenset[str], str]:
    """-> (mots du nom sans les mots d'état, état de cuisson). L'état vient du champ de cuisson s'il existe, sinon du nom."""
    toks = tokens(name)
    states = {STATE_WORDS[t] for t in toks if STATE_WORDS.get(t)}
    core = frozenset(t for t in toks if t not in STATE_WORDS)
    if cooking:
        c = fold(cooking).strip()
        cs = {STATE_WORDS[w] for w in c.split() if STATE_WORDS.get(w)}
        states = cs or states
    return core, ("+".join(sorted(states)) if states else "unspecified")


def similarity(a: str, b: str) -> float:
    ca, _ = split_state(a); cb, _ = split_state(b)
    if not ca or not cb:
        return 0.0
    jac = len(ca & cb) / len(ca | cb)
    seq = SequenceMatcher(None, " ".join(sorted(ca)), " ".join(sorted(cb))).ratio()
    return max(jac, 0.9 * seq)
