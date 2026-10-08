"""F6 (v1.5) : motifs personnels, ex. 'ta glycemie monte davantage apres tel type de repas'.

Statistique simple et prudente : difference de moyennes avec intervalle bootstrap, taille minimale d'echantillon,
et SEULEMENT un constat d'association (jamais de cause, jamais de conseil medical).
"""
from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    group: str      # ex. categorie de repas
    delta: float    # ex. variation de glycemie apres le repas (g/L)


@dataclass(frozen=True)
class Insight:
    group: str
    diff: float
    ci_low: float
    ci_high: float
    n_group: int
    n_rest: int
    direction: str  # "HIGHER" | "LOWER" (association observee, pas une cause)


def _mean(xs): return sum(xs) / len(xs)


def group_insights(obs: list[Observation], min_n: int = 6, n_boot: int = 1000, seed: int = 0, alpha: float = 0.05) -> list[Insight]:
    by: dict[str, list[float]] = defaultdict(list)
    for o in obs:
        by[o.group].append(o.delta)
    rng = random.Random(seed)
    out = []
    for g in sorted(by):
        a = by[g]
        rest = [x for k, v in by.items() if k != g for x in v]
        if len(a) < min_n or len(rest) < min_n:
            continue
        diffs = sorted(_mean([rng.choice(a) for _ in a]) - _mean([rng.choice(rest) for _ in rest]) for _ in range(n_boot))
        lo, hi = diffs[int(n_boot * alpha / 2)], diffs[int(n_boot * (1 - alpha / 2)) - 1]
        if lo > 0 or hi < 0:
            out.append(Insight(g, _mean(a) - _mean(rest), lo, hi, len(a), len(rest), "HIGHER" if lo > 0 else "LOWER"))
    return out
