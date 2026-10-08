"""Alertes de securite sante (cahier des charges 4.3) et conversions d'unites.

Seuils INDICATIFS, a valider par le conseil medical. Le seuil de glycemie haute est fixe par le medecin :
tant qu'il n'est pas renseigne (None), aucune alerte 'haute' n'est emise.
"""
from __future__ import annotations

from dataclasses import dataclass


def gl_to_mgdl(g_per_l: float) -> float:
    return g_per_l * 100.0


def mgdl_to_gl(mg_dl: float) -> float:
    return mg_dl / 100.0


def mgdl_to_mmol(mg_dl: float) -> float:
    return mg_dl / 18.0


def mmol_to_mgdl(mmol_l: float) -> float:
    return mmol_l * 18.0


def to_g_per_l(value: float, unit: str) -> float:
    if unit == "g/L":
        return value
    if unit == "mg/dL":
        return mgdl_to_gl(value)
    if unit == "mmol/L":
        return mgdl_to_gl(mmol_to_mgdl(value))
    raise ValueError(f"unite inconnue: {unit}")


@dataclass(frozen=True)
class Alert:
    code: str       # GLYCEMIA_LOW | GLYCEMIA_HIGH | BP_URGENT
    fullscreen: bool


def check_glycemia(value: float, unit: str, cfg: dict) -> Alert | None:
    g_l = to_g_per_l(value, unit)
    a = cfg["alerts"]
    if g_l < a["glycemia_low_g_per_l"]:
        return Alert("GLYCEMIA_LOW", fullscreen=True)
    high = a.get("glycemia_high_g_per_l")
    if high is not None and g_l >= high:
        return Alert("GLYCEMIA_HIGH", fullscreen=True)
    return None


def check_blood_pressure(systolic: float, diastolic: float, cfg: dict) -> Alert | None:
    """'180/120 ou plus' : on declenche des qu'UNE des deux valeurs atteint son seuil (choix prudent)."""
    a = cfg["alerts"]
    if systolic >= a["bp_systolic_urgent"] or diastolic >= a["bp_diastolic_urgent"]:
        return Alert("BP_URGENT", fullscreen=True)
    return None
