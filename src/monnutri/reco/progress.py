"""Etat de progression : pilote le ton des conseils (demarrage / progres / baisse / stable)."""
from __future__ import annotations

from datetime import date, timedelta

from ..models import DailySummary


def _window(daily: list[DailySummary], end: date, days: int) -> list[DailySummary]:
    start = end - timedelta(days=days - 1)
    return [d for d in daily if start <= d.day <= end and d.meals_logged > 0]


def _mean_f1(items: list[DailySummary]) -> float | None:
    vals = [d.f1_mean for d in items if d.f1_mean is not None]
    return sum(vals) / len(vals) if vals else None


def progress_state(daily: list[DailySummary], today: date, cfg: dict) -> str:
    p = cfg["progress"]
    active_days = [d.day for d in daily if d.meals_logged > 0]
    if not active_days or (today - min(active_days)).days < p["start_days"]:
        return "start"
    last = _window(daily, today, 7)
    prev = _window(daily, today - timedelta(days=7), 7)
    reg_last, reg_prev = len(last), len(prev)
    if reg_prev - reg_last >= p["reg_drop_days"]:
        return "declining"
    f_last, f_prev = _mean_f1(last), _mean_f1(prev)
    if f_last is not None and f_prev is not None and reg_last >= reg_prev and f_last > f_prev + p["f1_delta"]:
        return "improving"
    return "steady"
