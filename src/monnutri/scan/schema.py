"""Lecture ROBUSTE de la sortie d'un modele de vision (JSON attendu, mais jamais garanti)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class Detection:
    label: str
    food_id: str | None
    grams: float | None
    confidence: float


@dataclass
class ParsedScan:
    ok: bool
    is_food: bool = True
    detections: list[Detection] = field(default_factory=list)
    error: str | None = None


def _extract_json(text: str) -> dict | None:
    text = re.sub(r"```(?:json)?", "", text or "")
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def _num(x) -> float | None:
    if isinstance(x, bool):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def parse_model_output(text: str, known_ids: set[str], max_grams: float = 1500.0) -> ParsedScan:
    """Attendu : {"is_food": bool, "items": [{"food_id"?, "label", "grams"?, "confidence"}]}.

    - JSON invalide -> ok=False (l'app bascule en saisie manuelle).
    - confiance bornee a [0, 1] ; absente -> 0.0 (donc 'a confirmer').
    - grammes negatifs / aberrants -> None (portion inconnue, a confirmer).
    - food_id inconnu -> None (on tentera une recherche par libelle).
    """
    obj = _extract_json(text)
    if obj is None:
        return ParsedScan(ok=False, error="INVALID_JSON")
    if obj.get("is_food") is False:
        return ParsedScan(ok=True, is_food=False)
    raw_items = obj.get("items")
    if not isinstance(raw_items, list):
        return ParsedScan(ok=False, error="NO_ITEMS_FIELD")
    dets: list[Detection] = []
    for it in raw_items:
        if not isinstance(it, dict):
            continue
        label = str(it.get("label") or it.get("food_id") or "").strip()
        fid = it.get("food_id") if it.get("food_id") in known_ids else None
        if not label and fid is None:
            continue
        g = _num(it.get("grams"))
        if g is not None and not (0 < g <= max_grams):
            g = None
        c = _num(it.get("confidence"))
        c = 0.0 if c is None else min(1.0, max(0.0, c))
        dets.append(Detection(label=label or (fid or ""), food_id=fid, grams=g, confidence=c))
    return ParsedScan(ok=True, is_food=True, detections=dets)
