"""Explications : le moteur produit des raisons structurees ; ce module les met en texte (hors-ligne, FR/EN).

Un LLM peut reformuler ces textes, mais ne decide jamais d'une recommandation.
"""
from __future__ import annotations

TEXTS = {
    "fr": {
        "LOW_SODIUM": "peu de sodium",
        "FITS_REMAINING_KCAL": "s'adapte a ce qu'il te reste aujourd'hui",
        "FITS_REMAINING_CARBS": "glucides adaptes a ta journee",
        "GREEN_LIGHT": "bon equilibre pour ta situation",
        "LIKED": "proche de ce que tu aimes",
        "DISCOVERY": "a decouvrir",
        "EASY": "facile et rapide a preparer",
        "WATER_RICH": "riche en eau",
        "NOT_RECENT": "pas mange ces derniers jours",
    },
    "en": {
        "LOW_SODIUM": "low in sodium",
        "FITS_REMAINING_KCAL": "fits what you have left today",
        "FITS_REMAINING_CARBS": "carbs suited to your day",
        "GREEN_LIGHT": "good balance for your situation",
        "LIKED": "close to what you like",
        "DISCOVERY": "something new to try",
        "EASY": "quick and easy to prepare",
        "WATER_RICH": "rich in water",
        "NOT_RECENT": "not eaten in the last few days",
    },
}

SMALL_STEPS = {  # un seul petit pas a la fois, choisi par priorite
    "fr": {
        "HIGH_SODIUM": "moins de bouillon cube ou de sel",
        "HIGH_CARBS": "un cran de feculent en moins",
        "HIGH_SUGARS": "moins de sucre ajoute",
        "LOW_FIBER": "ajoute des legumes",
        "HIGH_SAT_FAT": "moins d'huile",
    },
    "en": {
        "HIGH_SODIUM": "less stock cube or salt",
        "HIGH_CARBS": "a bit less starch",
        "HIGH_SUGARS": "less added sugar",
        "LOW_FIBER": "add vegetables",
        "HIGH_SAT_FAT": "less oil",
    },
}
STEP_PRIORITY = ["HIGH_SODIUM", "HIGH_CARBS", "HIGH_SUGARS", "HIGH_SAT_FAT", "LOW_FIBER"]


def render_reasons(codes: list[str], lang: str = "fr") -> str:
    t = TEXTS[lang]
    return ", ".join(t[c] for c in codes if c in t)


def small_step(reason_codes: list[str], lang: str = "fr") -> str | None:
    for code in STEP_PRIORITY:
        if code in reason_codes:
            return SMALL_STEPS[lang][code]
    return None
