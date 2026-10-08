import pytest

from monnutri.models import Condition, Light, Nutrients
from monnutri.safety.health_alerts import (check_blood_pressure, check_glycemia, gl_to_mgdl, mgdl_to_mmol,
                                           to_g_per_l)
from monnutri.scoring.glyco_tension import score_meal


def test_green_orange_red(cfg):
    assert score_meal(Nutrients(carbs_g=40, fiber_g=6, sodium_mg=300), Condition.BOTH, cfg).light is Light.GREEN
    assert score_meal(Nutrients(carbs_g=65, fiber_g=6), Condition.BOTH, cfg).light is Light.ORANGE
    assert score_meal(Nutrients(sodium_mg=1200), Condition.BOTH, cfg).light is Light.RED


def test_condition_specific(cfg):
    heavy_carbs = Nutrients(carbs_g=100, fiber_g=8)
    assert score_meal(heavy_carbs, Condition.HYPERTENSION, cfg).light is Light.GREEN
    assert score_meal(heavy_carbs, Condition.DIABETES, cfg).light is Light.RED
    salty = Nutrients(sodium_mg=1200)
    assert score_meal(salty, Condition.DIABETES, cfg).light is Light.GREEN
    assert score_meal(salty, Condition.OTHER, cfg).light is Light.RED  # 'autre' : prudence


def test_worst_reason_wins_and_reasons_listed(cfg):
    r = score_meal(Nutrients(carbs_g=65, fiber_g=2, sodium_mg=1100), Condition.BOTH, cfg)
    assert r.light is Light.RED
    assert {x.code for x in r.reasons} >= {"HIGH_CARBS", "LOW_FIBER", "HIGH_SODIUM"}


def test_hidden_sodium_flag(cfg):
    r = score_meal(Nutrients(sodium_mg=800), Condition.HYPERTENSION, cfg, ("bouillon_cube",))
    assert r.hidden_sodium == ("bouillon_cube",)
    r2 = score_meal(Nutrients(sodium_mg=100), Condition.HYPERTENSION, cfg, ("bouillon_cube",))
    assert r2.hidden_sodium == ()


def test_unit_conversions():
    assert gl_to_mgdl(0.7) == pytest.approx(70)
    assert mgdl_to_mmol(180) == pytest.approx(10)
    assert to_g_per_l(70, "mg/dL") == pytest.approx(0.7)
    assert to_g_per_l(3.9, "mmol/L") == pytest.approx(0.702, abs=1e-3)


def test_glycemia_low_alert_is_strict_and_unit_independent(cfg):
    assert check_glycemia(0.70, "g/L", cfg) is None          # 'sous 0,70'
    assert check_glycemia(0.69, "g/L", cfg).code == "GLYCEMIA_LOW"
    assert check_glycemia(69, "mg/dL", cfg).code == "GLYCEMIA_LOW"
    assert check_glycemia(3.8, "mmol/L", cfg).code == "GLYCEMIA_LOW"
    assert check_glycemia(5.0, "mmol/L", cfg) is None


def test_glycemia_high_needs_doctor_threshold(cfg):
    assert check_glycemia(5.0, "g/L", cfg) is None           # seuil non fixe -> pas d'alerte inventee
    cfg2 = {**cfg, "alerts": {**cfg["alerts"], "glycemia_high_g_per_l": 3.0}}
    assert check_glycemia(3.2, "g/L", cfg2).code == "GLYCEMIA_HIGH"


def test_blood_pressure_alert_either_value(cfg):
    assert check_blood_pressure(180, 90, cfg).code == "BP_URGENT"
    assert check_blood_pressure(150, 120, cfg).code == "BP_URGENT"
    assert check_blood_pressure(179, 119, cfg) is None
