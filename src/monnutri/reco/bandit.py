"""Apprentissage v1.5 des preferences : bandit de Thompson (Beta-Bernoulli), applique APRES les filtres durs.

Il ne peut que reordonner des plats deja autorises : aucune maniere de faire sortir un plat du cadre de securite.
L'etat est un petit dictionnaire (stockable sur le telephone, par utilisateur).
"""
from __future__ import annotations

import random


class BetaBandit:
    def __init__(self, ignored_weight: float = 0.25, seed: int | None = None):
        self.params: dict[str, list[float]] = {}   # arm -> [alpha, beta]
        self.ignored_weight = ignored_weight
        self.rng = random.Random(seed)

    def update(self, arm: str, action: str) -> None:
        a, b = self.params.setdefault(arm, [1.0, 1.0])
        if action == "accepted":
            a += 1
        elif action == "refused":
            b += 1
        elif action == "ignored":
            b += self.ignored_weight   # ignorer ne veut pas dire refuser
        self.params[arm] = [a, b]

    def sample(self, arm: str) -> float:
        a, b = self.params.get(arm, [1.0, 1.0])
        return self.rng.betavariate(a, b)

    def mean(self, arm: str) -> float:
        a, b = self.params.get(arm, [1.0, 1.0])
        return a / (a + b)

    def rerank(self, base: list[tuple[str, float]], weight: float = 0.3) -> list[tuple[str, float]]:
        """base : [(dish_id, score_du_moteur)] DEJA filtre. Melange score du moteur et echantillon appris."""
        mixed = [(arm, (1 - weight) * s + weight * self.sample(arm)) for arm, s in base]
        return sorted(mixed, key=lambda t: (-t[1], t[0]))

    def to_dict(self) -> dict:
        return {"params": self.params, "ignored_weight": self.ignored_weight}

    @classmethod
    def from_dict(cls, d: dict, seed: int | None = None) -> "BetaBandit":
        b = cls(d.get("ignored_weight", 0.25), seed)
        b.params = {k: list(v) for k, v in d["params"].items()}
        return b
