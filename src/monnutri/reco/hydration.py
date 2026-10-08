"""Hydratation : prise en compte UNIQUEMENT si l'utilisateur est regulier.

Absence de saisie != boit peu. Sans regularite, le moteur ignore totalement l'hydratation.
"""
from __future__ import annotations

from datetime import date, timedelta


def hydration_is_regular(log_days: set[date], today: date, cfg: dict) -> bool:
    h = cfg["hydration"]
    window = {today - timedelta(days=i) for i in range(h["window_days"])}
    return len(window & log_days) >= h["min_days"]


def hydration_policy(log_days: set[date], today: date, cfg: dict, offered_once: bool) -> str:
    """'active' (prise en compte) | 'offer_once' (proposer la fonction une seule fois) | 'silent'."""
    if hydration_is_regular(log_days, today, cfg):
        return "active"
    return "silent" if offered_once else "offer_once"
