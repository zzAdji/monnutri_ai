from datetime import date, timedelta

from monnutri.models import ActivityReport, Condition, UserProfile
from monnutri.scoring.needs import bmr_mifflin, daily_calorie_budget, effective_activity_factor

TODAY = date(2026, 10, 1)


def test_bmr_known_value():
    p = UserProfile("u", 30, "male", 70, 175, Condition.OTHER)
    assert bmr_mifflin(p) == 10 * 70 + 6.25 * 175 - 5 * 30 + 5


def test_no_report_is_sedentary_and_stale_report_decays(cfg):
    f = cfg["needs"]["activity_factors"]
    assert effective_activity_factor(None, TODAY, cfg) == f["sedentary"]
    fresh = ActivityReport("active", TODAY - timedelta(days=3))
    assert effective_activity_factor(fresh, TODAY, cfg) == f["active"]
    old = ActivityReport("active", TODAY - timedelta(days=20))
    assert f["sedentary"] < effective_activity_factor(old, TODAY, cfg) < f["active"]
    very_old = ActivityReport("active", TODAY - timedelta(days=200))
    assert effective_activity_factor(very_old, TODAY, cfg) == f["sedentary"]


def test_budget_never_below_floor(cfg):
    small = UserProfile("u", 70, "female", 40, 145, Condition.BOTH, goal="lose")
    assert daily_calorie_budget(small, None, TODAY, cfg) >= cfg["needs"]["calorie_floor"]["female"]


def test_activity_cannot_exceed_declared_factor(cfg):
    p = UserProfile("u", 30, "male", 70, 175, Condition.OTHER)
    active = ActivityReport("active", TODAY)
    expected = bmr_mifflin(p) * cfg["needs"]["activity_factors"]["active"]
    assert daily_calorie_budget(p, active, TODAY, cfg) == expected
