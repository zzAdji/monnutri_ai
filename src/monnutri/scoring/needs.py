"""Calcul des besoins (cahier des charges 4.1) : Mifflin-St Jeor x facteur d'activite, plancher calorique."""
from __future__ import annotations

from datetime import date

from ..models import ActivityReport, UserProfile


def bmr_mifflin(profile: UserProfile) -> float:
    base = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age
    return base + 5 if profile.sex == "male" else base - 161


def effective_activity_factor(report: ActivityReport | None, today: date, cfg: dict) -> float:
    """Facteur d'activite effectif.

    - Pas de reponse -> facteur sedentaire (direction prudente : on ne surestime pas les besoins).
    - Reponse recente -> facteur declare.
    - Reponse ancienne -> le facteur glisse lineairement vers le sedentaire (la valeur vieillit).
    """
    factors = cfg["needs"]["activity_factors"]
    sedentary = factors["sedentary"]
    if report is None:
        return sedentary
    declared = factors[report.level]
    age_days = (today - report.answered_on).days
    fresh, decay = cfg["activity"]["fresh_days"], cfg["activity"]["decay_days"]
    if age_days <= fresh:
        return declared
    w = max(0.0, 1.0 - (age_days - fresh) / decay)
    return sedentary + (declared - sedentary) * w


def daily_calorie_budget(profile: UserProfile, report: ActivityReport | None, today: date, cfg: dict) -> float:
    """Budget calorique journalier, borne par le plancher et la perte maximale (non modifiables par l'utilisateur)."""
    tdee = bmr_mifflin(profile) * effective_activity_factor(report, today, cfg)
    target = tdee
    if profile.goal == "lose":
        target = tdee - cfg["needs"]["max_daily_deficit_kcal"]
    floor = cfg["needs"]["calorie_floor"][profile.sex]
    return max(target, floor)
