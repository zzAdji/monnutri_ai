import random
from dataclasses import replace
from datetime import date, timedelta

from monnutri.models import (ActivityReport, Condition, DailySummary, DayState, Feedback, Light, MealLog,
                             Nutrients, UserHistory, UserProfile)
from monnutri.reco.engine import recommend
from monnutri.scoring.needs import daily_calorie_budget

TODAY = date(2026, 10, 1)
TAGS = ["fish", "pork", "peanut", "egg", "gluten", "vegetarian"]


def test_fuzz_no_hard_filter_violation(cfg, dishes):
    """500 profils fictifs : aucune recommandation ne franchit un filtre dur (zero violation toleree)."""
    rng = random.Random(42)
    by_id = {d.id: d for d in dishes}
    from monnutri.scoring.glyco_tension import score_dish
    for i in range(500):
        profile = UserProfile(
            user_id=f"u{i}", age=rng.randint(18, 80), sex=rng.choice(["female", "male"]),
            weight_kg=rng.uniform(40, 130), height_cm=rng.uniform(140, 200),
            condition=rng.choice(list(Condition)), goal=rng.choice(["maintain", "lose"]),
            exclusions=frozenset(rng.sample(TAGS, rng.randint(0, 3))),
        )
        history = UserHistory(
            meals=[MealLog(TODAY - timedelta(days=rng.randint(0, 10)), rng.choice(dishes).id) for _ in range(rng.randint(0, 12))],
            hydration_days={TODAY - timedelta(days=rng.randint(0, 9)) for _ in range(rng.randint(0, 9))},
            activity=rng.choice([None, ActivityReport(rng.choice(["sedentary", "moderate", "active"]), TODAY - timedelta(days=rng.randint(0, 60)))]),
        )
        budget = daily_calorie_budget(profile, history.activity, TODAY, cfg)
        state = DayState(TODAY, Nutrients(kcal=rng.uniform(0, budget * 1.1), sodium_mg=rng.uniform(0, 2300)),
                         slot=rng.choice(["breakfast", "lunch", "dinner", "snack"]))
        res = recommend(profile, state, history, dishes, cfg)
        remaining_na = cfg["needs"]["sodium_daily_limit_mg"] - state.consumed.sodium_mg
        for it in res.items:
            d = by_id[it.dish_id]
            assert not (d.tags & profile.exclusions)
            assert score_dish(d, profile.condition, cfg).light is not Light.RED
            assert it.light is not Light.RED
            assert d.nutrients.kcal <= res.remaining_kcal
            assert d.nutrients.sodium_mg <= remaining_na
        assert len(res.items) <= cfg["reco"]["top_k"]


def test_hydration_has_no_effect_when_not_regular(cfg, dishes, profile):
    history = UserHistory(hydration_days={TODAY, TODAY - timedelta(days=1)})  # 2 jours : pas regulier
    state = DayState(TODAY)
    a = recommend(profile, state, history, dishes, cfg)
    flipped = [replace(d, water_rich=False) for d in dishes]
    b = recommend(profile, state, history, flipped, cfg)
    assert [(x.dish_id, x.score) for x in a.items] == [(x.dish_id, x.score) for x in b.items]
    assert not a.hydration_active
    assert all("WATER_RICH" not in x.reasons for x in a.items)


def test_hydration_bonus_applies_when_regular(cfg, dishes, profile):
    history = UserHistory(hydration_days={TODAY - timedelta(days=i) for i in range(5)})
    res = recommend(profile, DayState(TODAY), history, dishes, cfg, top_k=len(dishes))
    assert res.hydration_active
    assert any("WATER_RICH" in x.reasons for x in res.items)


def test_budget_reached_returns_nothing(cfg, dishes, profile):
    budget = daily_calorie_budget(profile, None, TODAY, cfg)
    res = recommend(profile, DayState(TODAY, Nutrients(kcal=budget + 1)), UserHistory(), dishes, cfg)
    assert res.items == [] and res.note == "BUDGET_REACHED"


def test_exclusions_respected(cfg, dishes, profile):
    p = replace(profile, exclusions=frozenset(TAGS))
    res = recommend(p, DayState(TODAY), UserHistory(), dishes, cfg, top_k=len(dishes))
    assert all(not (next(d for d in dishes if d.id == x.dish_id).tags & p.exclusions) for x in res.items)


def test_deterministic(cfg, dishes, profile):
    a = recommend(profile, DayState(TODAY), UserHistory(), dishes, cfg)
    b = recommend(profile, DayState(TODAY), UserHistory(), dishes, cfg)
    assert a == b


def test_ignored_weighs_less_than_refused(cfg, dishes, profile):
    target = recommend(profile, DayState(TODAY), UserHistory(), dishes, cfg, top_k=len(dishes)).items[0].dish_id
    def score_after(action):
        h = UserHistory(feedback=[Feedback(target, action)])
        res = recommend(profile, DayState(TODAY), h, dishes, cfg, top_k=len(dishes))
        return next(x.score for x in res.items if x.dish_id == target)
    assert score_after("refused") < score_after("ignored") < score_after("accepted")


def test_repetition_penalty(cfg, dishes, profile):
    first = recommend(profile, DayState(TODAY), UserHistory(), dishes, cfg, top_k=len(dishes)).items[0].dish_id
    h = UserHistory(meals=[MealLog(TODAY - timedelta(days=1), first)])
    res = recommend(profile, DayState(TODAY), h, dishes, cfg, top_k=len(dishes))
    ranks = [x.dish_id for x in res.items]
    assert ranks.index(first) > 0


def test_discovery_included_when_history_exists(cfg, dishes, profile):
    eaten = [MealLog(TODAY - timedelta(days=i + 5), d.id) for i, d in enumerate(dishes[:8])]
    res = recommend(profile, DayState(TODAY), UserHistory(meals=eaten), dishes, cfg)
    assert any(x.is_discovery for x in res.items)


def test_declining_state_favors_easy_dishes(cfg, dishes, profile):
    daily = [DailySummary(TODAY - timedelta(days=o), 3, 0.6) for o in range(7, 14)] + \
            [DailySummary(TODAY - timedelta(days=o), 3, 0.6) for o in range(0, 3)]
    res = recommend(profile, DayState(TODAY), UserHistory(daily=daily), dishes, cfg, top_k=len(dishes))
    assert res.progress == "declining"
    assert any("EASY" in x.reasons for x in res.items)
