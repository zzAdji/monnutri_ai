"""Dérivations utilisées pour exploiter des études qui publient des valeurs PAR MATIÈRE SÈCHE et sans glucides ni énergie.

Méthodes classiques de composition des aliments (FAO/INFOODS) :
  - conversion matière sèche -> produit frais : valeur_fraîche = valeur_ms x MS% / 100
  - glucides « par différence » = 100 - (eau + protéines + lipides + cendres)   [inclut les fibres]
  - énergie (facteurs d'Atwater généraux) = 4 x (protéines + glucides) + 9 x lipides
  - somme des composants proximaux (SOP) : eau + protéines + lipides + cendres + glucides ; hors de 95-105 %, la ligne est suspecte.
Rien ici n'invente une valeur : une dérivation impossible ou incohérente renvoie None et un drapeau.
"""
from __future__ import annotations

from dataclasses import dataclass, field


def dw_to_fw(value_per_100g_dw: float, dry_matter_pct: float) -> float:
    return value_per_100g_dw * dry_matter_pct / 100.0


def atwater_kcal(protein_g: float, carbs_g: float, fat_g: float) -> float:
    return 4.0 * (protein_g + carbs_g) + 9.0 * fat_g


@dataclass
class Proximates:
    moisture_g: float
    protein_g: float
    fat_g: float
    ash_g: float
    carbs_by_diff_g: float | None
    kcal: float | None
    flags: list[str] = field(default_factory=list)


def proximates_from_dw(dry_matter_pct: float, protein_dw: float, fat_dw: float, ash_dw: float,
                       moisture_reported_pct: float | None = None) -> Proximates:
    """Proximaux pour 100 g de produit FRAIS à partir de valeurs par 100 g de matière sèche."""
    flags: list[str] = []
    moisture = 100.0 - dry_matter_pct
    if moisture_reported_pct is not None and abs(moisture_reported_pct - moisture) > 0.5:
        flags.append(f"MOISTURE_MISMATCH: humidité publiée {moisture_reported_pct:g} vs 100 - MS = {moisture:g}")
    protein, fat, ash = (dw_to_fw(v, dry_matter_pct) for v in (protein_dw, fat_dw, ash_dw))
    carbs = 100.0 - (moisture + protein + fat + ash)
    if carbs < -0.5:
        flags.append(f"SOP_OVER_100: eau + protéines + lipides + cendres = {100.0 - carbs:.1f} g/100 g, glucides par différence impossibles")
        return Proximates(moisture, protein, fat, ash, None, None, flags)
    carbs = max(0.0, carbs)
    return Proximates(moisture, protein, fat, ash, carbs, atwater_kcal(protein, carbs, fat), flags)
