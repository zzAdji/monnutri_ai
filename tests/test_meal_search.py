import pytest

from monnutri.meal.composition import items_to_confirm, meal_f1, meal_hidden_sodium, meal_nutrients, units_to_grams
from monnutri.meal.improve import suggest_adjustment
from monnutri.models import Condition, Light, ScanItem
from monnutri.search.food_search import FoodIndex, normalize


def test_meal_nutrients_scales_per_100g(foods):
    n = meal_nutrients([ScanItem("F01", 200), ScanItem("F10", 10)], foods)
    assert n.kcal == pytest.approx(2 * 130 + 0.1 * 880)
    assert n.carbs_g == pytest.approx(56)


def test_hidden_sodium_and_f1(foods, cfg):
    items = [ScanItem("F01", 250), ScanItem("F11", 10)]
    assert meal_hidden_sodium(items, foods) == ("bouillon_cube",)
    r = meal_f1(items, foods, Condition.HYPERTENSION, cfg)
    assert r.light is Light.RED and "HIGH_SODIUM" in {x.code for x in r.reasons}


def test_items_to_confirm():
    items = [ScanItem("F01", 100, 0.9), ScanItem("F02", 100, 0.5), ScanItem("F03", 100, 0.5, confirmed=True)]
    assert [i.food_id for i in items_to_confirm(items, 0.75)] == ["F02"]


def test_units_to_grams(units):
    assert units_to_grams(2, "louche", units) == 200
    assert units_to_grams(150, "g", units) == 150


def test_adjustment_improves_light_and_is_verified(foods, cfg):
    items = [ScanItem("F01", 250), ScanItem("F11", 10), ScanItem("F10", 15)]
    before = meal_f1(items, foods, Condition.HYPERTENSION, cfg)
    adj = suggest_adjustment(items, foods, Condition.HYPERTENSION, cfg)
    assert before.light is Light.RED
    assert adj is not None and adj.code == "LESS_SEASONING"
    after = meal_f1(list(adj.new_items), foods, Condition.HYPERTENSION, cfg)
    assert after.light.value != "red" or len(after.reasons) < len(before.reasons)


def test_no_adjustment_when_meal_is_fine(foods, cfg):
    assert suggest_adjustment([ScanItem("F04", 150), ScanItem("F09", 100)], foods, Condition.BOTH, cfg) is None


def test_adds_vegetables_for_low_fiber(foods, cfg):
    items = [ScanItem("F01", 250), ScanItem("F06", 100)]   # beaucoup de glucides, peu de fibres
    adj = suggest_adjustment(items, foods, Condition.DIABETES, cfg)
    assert adj is not None and adj.code in {"LESS_STARCH", "ADD_VEGETABLES"}


@pytest.mark.parametrize("query,expected", [
    ("riz", "F01"), ("ris", "F01"), ("RIZ blanc", "F01"), ("plantin", "F03"),
    ("huil", "F10"), ("pates", "F02"), ("pâtes", "F02"), ("oeufs", "F07"), ("œuf", "F07"),
    ("legume vert", "F09"), ("maggi", "F11"), ("tomat", "F08"),
])
def test_search_tolerates_typos_accents_synonyms(foods, query, expected):
    top = FoodIndex(foods).search(query)
    assert top and top[0].food.id == expected, [(m.food.id, round(m.score, 2)) for m in top]


def test_search_rejects_nonsense(foods):
    assert FoodIndex(foods).search("xqzvw") == []
    assert FoodIndex(foods).search("") == []


def test_normalize():
    assert normalize("Pâtes d'Arachide!") == "pates d arachide"


def test_hidden_sodium_report_and_rule(foods, cfg):
    from monnutri.meal.composition import hidden_sodium_report
    items = [ScanItem("F01", 250), ScanItem("F11", 10), ScanItem("F05", 100)]
    rep = hidden_sodium_report(items, foods)
    assert rep[0].tag == "bouillon_cube" and rep[0].contribution_mg == pytest.approx(1800)
    # la regle ne signale que les sources qui pesent vraiment (>= min_contribution_mg)
    tiny = [ScanItem("F01", 250), ScanItem("F11", 0.5)]                      # 90 mg : sous le seuil de 150
    assert meal_hidden_sodium(tiny, foods, cfg) == ()
    assert meal_hidden_sodium(tiny, foods) == ("bouillon_cube",)             # ancien comportement sans cfg
    assert meal_hidden_sodium(items, foods, cfg) == ("bouillon_cube",)


def test_macros_and_registry_consistent_in_config(cfg):
    assert cfg["macros"]["carbs"] == cfg["reco"]["carb_energy_share"]
    assert sum(cfg["macros"].values()) == pytest.approx(1.0)
    assert cfg["config_version"]
    assert {"bouillon_cube", "poisson_fume"} <= set(cfg["hidden_sodium"]["registry"])
