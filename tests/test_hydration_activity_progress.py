from datetime import date, timedelta

from monnutri.models import DailySummary
from monnutri.reco.activity import should_ask_activity, snooze_date
from monnutri.reco.hydration import hydration_is_regular, hydration_policy
from monnutri.reco.progress import progress_state

TODAY = date(2026, 10, 1)


def days(*offsets):
    return {TODAY - timedelta(days=o) for o in offsets}


def test_hydration_regularity_threshold(cfg):
    assert hydration_is_regular(days(0, 1, 2, 3), TODAY, cfg)
    assert not hydration_is_regular(days(0, 1, 2), TODAY, cfg)
    assert not hydration_is_regular(days(0, 1, 2, 9), TODAY, cfg)  # hors fenetre de 7 jours


def test_hydration_policy_offer_once_then_silent(cfg):
    assert hydration_policy(set(), TODAY, cfg, offered_once=False) == "offer_once"
    assert hydration_policy(set(), TODAY, cfg, offered_once=True) == "silent"
    assert hydration_policy(days(0, 1, 2, 3), TODAY, cfg, offered_once=True) == "active"


def test_activity_question_weekly_and_snooze(cfg):
    assert should_ask_activity(TODAY, None, None, None, cfg)
    assert not should_ask_activity(TODAY, TODAY - timedelta(days=3), None, None, cfg)
    assert should_ask_activity(TODAY, TODAY - timedelta(days=7), None, None, cfg)
    snoozed = snooze_date(TODAY, cfg)
    assert not should_ask_activity(TODAY + timedelta(days=1), TODAY - timedelta(days=30), None, snoozed, cfg)
    assert should_ask_activity(snoozed, TODAY - timedelta(days=30), None, snoozed, cfg)


def _mk(offset_range, f1):
    return [DailySummary(TODAY - timedelta(days=o), 3, f1) for o in offset_range]


def test_progress_states(cfg):
    assert progress_state([], TODAY, cfg) == "start"
    assert progress_state(_mk(range(0, 4), 0.5), TODAY, cfg) == "start"
    improving = _mk(range(7, 14), 0.4) + _mk(range(0, 7), 0.7)
    assert progress_state(improving, TODAY, cfg) == "improving"
    declining = _mk(range(7, 14), 0.6) + _mk(range(0, 3), 0.6)
    assert progress_state(declining, TODAY, cfg) == "declining"
    steady = _mk(range(7, 14), 0.6) + _mk(range(0, 7), 0.6)
    assert progress_state(steady, TODAY, cfg) == "steady"
