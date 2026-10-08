"""Prompts des 4 strategies du protocole d'evaluation (A libre, B vocabulaire ferme, C deux temps, D portion avec reference)."""
from __future__ import annotations

from ..models import Food

OUTPUT_SPEC = (
    'Reponds UNIQUEMENT avec un objet JSON, sans texte autour : '
    '{"is_food": true|false, "items": [{"food_id": "<id ou null>", "label": "<nom>", '
    '"grams": <nombre ou null>, "confidence": <0 a 1>}]}. '
    'Si l\'image ne montre pas de nourriture, reponds {"is_food": false, "items": []}. '
    'Si tu hesites, baisse la confiance : ne devine jamais avec assurance. Ne donne aucun conseil de sante.'
)

PORTION_RULE = (
    "Estime les grammes de chaque element en t'aidant d'objets de reference visibles (assiette, cuillere, main). "
    "Si aucun repere n'est visible, mets grams a null."
)


def _vocab(foods: list[Food]) -> str:
    return "\n".join(f"- {f.id}: {f.name}" for f in sorted(foods, key=lambda f: f.id))


def build_prompt(strategy: str, foods: list[Food]) -> str:
    base = "Tu analyses la photo d'un repas pour une application de suivi nutritionnel. "
    if strategy == "A":
        return base + "Liste chaque aliment visible avec son nom courant (food_id = null). " + PORTION_RULE + " " + OUTPUT_SPEC
    if strategy == "B":
        return (base + "Choisis les aliments UNIQUEMENT dans cette liste (food_id) ; si un aliment n'y est pas, "
                "mets food_id = null et decris-le dans label :\n" + _vocab(foods) + "\n" + OUTPUT_SPEC)
    if strategy == "D":
        return (base + "Choisis les aliments dans cette liste (food_id) ; sinon food_id = null :\n" + _vocab(foods) + "\n"
                + PORTION_RULE + " " + OUTPUT_SPEC)
    raise ValueError("strategie inconnue (utiliser A, B ou D ; C : build_detect_prompt puis build_match_prompt)")


def build_detect_prompt() -> str:  # strategie C, temps 1
    return ("Tu analyses la photo d'un repas. Decris chaque element visible avec son nom courant et une estimation de portion "
            "(food_id = null). " + PORTION_RULE + " " + OUTPUT_SPEC)


def build_match_prompt(labels: list[str], candidates: dict[str, list[Food]]) -> str:  # strategie C, temps 2
    lines = []
    for lab in labels:
        cands = ", ".join(f"{f.id} ({f.name})" for f in candidates.get(lab, [])) or "aucun candidat"
        lines.append(f'- "{lab}" -> candidats : {cands}')
    return ("Pour chaque libelle, choisis le candidat correspondant ou null si aucun ne convient.\n" + "\n".join(lines) + "\n"
            'Reponds UNIQUEMENT en JSON : {"matches": {"<libelle>": "<id ou null>"}}.')
