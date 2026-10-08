import random

import pytest

from monnutri.insights.correlations import Observation, group_insights
from monnutri.reco.bandit import BetaBandit
from monnutri.voice.dictation import parse_dictation


# ---- bandit ----
def test_bandit_learns_preferences_in_simulation():
    true_p = {"a": 0.9, "b": 0.6, "c": 0.5, "d": 0.3, "e": 0.2, "f": 0.1}
    env, bandit = random.Random(1), BetaBandit(seed=2)
    base = [(k, 0.5) for k in true_p]
    shown_p = []
    for _ in range(400):
        top2 = [k for k, _ in bandit.rerank(base, weight=1.0)[:2]]
        shown_p.append(sum(true_p[k] for k in top2) / 2)
        for k in top2:
            bandit.update(k, "accepted" if env.random() < true_p[k] else "refused")
    early, late = sum(shown_p[:50]) / 50, sum(shown_p[-100:]) / 100
    assert late > early + 0.1 and late > 0.65


def test_ignored_counts_less_than_refused():
    b = BetaBandit(ignored_weight=0.25)
    b.update("x", "ignored"); b.update("y", "refused")
    assert b.mean("x") > b.mean("y")


def test_bandit_only_reorders_given_candidates_and_roundtrips():
    b = BetaBandit(seed=0)
    for _ in range(20):
        b.update("z", "accepted")
    out = b.rerank([("a", 0.5), ("b", 0.5)])
    assert {k for k, _ in out} == {"a", "b"}                    # 'z' n'apparait jamais : il n'etait pas autorise
    b2 = BetaBandit.from_dict(b.to_dict())
    assert b2.mean("z") == b.mean("z")


# ---- correlations ----
def _obs(rng, group, mu, n):
    return [Observation(group, rng.gauss(mu, 0.15)) for _ in range(n)]


def test_detects_real_difference_and_stays_cautious():
    rng = random.Random(3)
    obs = _obs(rng, "A", 0.55, 12) + _obs(rng, "B", 0.25, 12) + _obs(rng, "C", 0.25, 12)
    ins = group_insights(obs)
    a = next(i for i in ins if i.group == "A")
    assert a.direction == "HIGHER" and a.ci_low > 0 and a.diff > 0.2


def test_no_insight_without_difference_or_with_few_data():
    rng = random.Random(4)
    obs = _obs(rng, "A", 0.3, 15) + _obs(rng, "B", 0.3, 15)
    assert group_insights(obs) == []
    small = _obs(rng, "A", 0.9, 3) + _obs(rng, "B", 0.1, 3)
    assert group_insights(small) == []                           # trop peu de donnees : on se tait


# ---- dictee ----
def test_dictation_grams_units_and_counts(foods, units):
    items, unresolved = parse_dictation("j'ai mangé 200 g de riz et deux oeufs avec une demi assiette de haricots", foods, units)
    by = {i.food_id: i for i in items}
    assert by["F01"].grams == 200 and by["F01"].confidence >= 0.9
    assert by["F07"].grams == 2 * units["default_grams_by_category"]["protein"] and by["F07"].confidence <= 0.5
    assert by["F04"].grams == 0.5 * units["units_g"]["assiette"]
    assert unresolved == []


def test_dictation_unknown_and_typos(foods, units):
    items, unresolved = parse_dictation("deux louches de ris, un peu de blablabla", foods, units)
    assert [i.food_id for i in items] == ["F01"] and items[0].grams == 200
    assert unresolved == ["blablabla"]


def test_dictation_empty(foods, units):
    assert parse_dictation("", foods, units) == ([], [])
