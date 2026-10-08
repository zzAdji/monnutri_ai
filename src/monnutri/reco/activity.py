"""Question periodique sur l'activite physique."""
from __future__ import annotations

from datetime import date, timedelta


def should_ask_activity(
    today: date,
    last_asked: date | None,
    last_answered: date | None,
    snoozed_until: date | None,
    cfg: dict,
) -> bool:
    """Une fois par semaine ; 'plus tard' repousse de quelques jours ; jamais deux fois le meme jour."""
    a = cfg["activity"]
    if snoozed_until is not None and today < snoozed_until:
        return False
    reference = max((d for d in (last_asked, last_answered) if d is not None), default=None)
    if reference is None:
        return True
    return today - reference >= timedelta(days=a["ask_every_days"])


def snooze_date(today: date, cfg: dict) -> date:
    return today + timedelta(days=cfg["activity"]["snooze_days"])
