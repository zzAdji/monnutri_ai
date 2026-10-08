"""Moteur de recommandation de plats v1 : filtres durs -> score transparent -> diversite -> explication.

Principe : les regles de securite decident de ce qui est permis, le classement choisit parmi le permis,
un LLM ne fait que reformuler. Le moteur est deterministe (testable) et tourne hors-ligne.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from ..models import Dish, DayState, LIGHT_VALUE, Light, UserHistory, UserProfile
from ..scoring.glyco_tension import F1Result
from ..scoring.needs import daily_calorie_budget
from .filters import passes_hard_filters
from .hydration import hydration_is_regular
from .progress import progress_state


@dataclass
class Recommendation:
    dish_id: str
    score: float
    light: Light
    reasons: list[str]
    is_discovery: bool
    personalization_used: list[str]
    f1_reason_codes: list[str] = field(default_factory=list)  # pour proposer un petit pas (F2)
    data_status: str = "complete"                             # complete | partial (nutriments inconnus non decisifs)


@dataclass
class RecoResult:
    items: list[Recommendation]
    progress: str
    budget_kcal: float
    remaining_kcal: float
    hydration_active: bool
    note: str | None = None


def _closeness(value: float, target: float) -> float:
    return max(0.0, 1.0 - abs(value - target) / target) if target > 0 else 0.0


def _preference(dish: Dish, profile: UserProfile, history: UserHistory, ignored_weight: float) -> float:
    pos = 1.0 if dish.id in profile.liked_dish_ids else 0.0
    neg = 0.0
    for fb in history.feedback:
        if fb.dish_id != dish.id:
            continue
        if fb.action == "accepted":
            pos += 1
        elif fb.action == "refused":
            neg += 1
        elif fb.action == "ignored":
            neg += ignored_weight  # ignorer ne veut pas dire refuser
    return (pos + 1) / (pos + neg + 2)


def recommend(
    profile: UserProfile,
    day_state: DayState,
    history: UserHistory,
    dishes: list[Dish],
    cfg: dict,
    top_k: int | None = None,
) -> RecoResult:
    rc = cfg["reco"]
    w = rc["weights"]
    today = day_state.day
    k = top_k or rc["top_k"]

    budget = daily_calorie_budget(profile, history.activity, today, cfg)
    remaining_kcal = budget - day_state.consumed.kcal
    remaining_na = cfg["needs"]["sodium_daily_limit_mg"] - day_state.consumed.sodium_mg
    progress = progress_state(history.daily, today, cfg)
    hydr = hydration_is_regular(history.hydration_days, today, cfg)

    if remaining_kcal <= 0:
        return RecoResult([], progress, budget, remaining_kcal, hydr, note="BUDGET_REACHED")

    share = rc["meal_shares"].get(day_state.slot, 0.3)
    target_kcal = min(remaining_kcal, share * budget)
    target_carbs = rc["carb_energy_share"] * target_kcal / 4.0

    last_eaten = {}
    for m in history.meals:
        if m.dish_id not in last_eaten or m.day > last_eaten[m.dish_id]:
            last_eaten[m.dish_id] = m.day
    has_history = bool(history.meals)
    rep_window = timedelta(days=rc["repetition_days"])

    scored: list[tuple[float, Dish, F1Result, list[str], bool, list[str]]] = []
    for dish in dishes:
        ok, f1 = passes_hard_filters(dish, profile, remaining_kcal, remaining_na, cfg)
        if not ok:
            continue
        fit_kcal = _closeness(dish.nutrients.kcal, target_kcal)
        fit_carbs = _closeness(dish.nutrients.carbs_g, target_carbs)
        fit = (fit_kcal + fit_carbs) / 2
        pref = _preference(dish, profile, history, rc["ignored_weight"])
        eaten_recently = dish.id in last_eaten and (today - last_eaten[dish.id]) < rep_window
        hydration_bonus = w["hydration_bonus"] if (hydr and dish.water_rich) else 0.0
        easy = progress == "declining" and dish.prep_minutes <= rc["easy_minutes"]

        score = (
            w["fit"] * fit
            + w["f1"] * LIGHT_VALUE[f1.light]
            + w["preference"] * pref
            + w["availability"] * dish.availability
            - (w["repetition_penalty"] if eaten_recently else 0.0)
            + hydration_bonus
            + (w["easy_bonus"] if easy else 0.0)
        )

        reasons: list[str] = []
        if dish.nutrients.sodium_mg < cfg["f1"]["sodium_mg"]["orange"] * 0.5:
            reasons.append("LOW_SODIUM")
        if fit_kcal >= 0.7:
            reasons.append("FITS_REMAINING_KCAL")
        if fit_carbs >= 0.7:
            reasons.append("FITS_REMAINING_CARBS")
        if f1.light is Light.GREEN:
            reasons.append("GREEN_LIGHT")
        if pref > 0.65:
            reasons.append("LIKED")
        if easy:
            reasons.append("EASY")
        if hydration_bonus:
            reasons.append("WATER_RICH")
        if has_history and dish.id not in last_eaten:
            reasons.append("DISCOVERY")
        elif not eaten_recently:
            reasons.append("NOT_RECENT")

        used = ["profile"]
        if has_history or history.feedback:
            used.append("history")
        if progress != "start":
            used.append("progress")
        if hydration_bonus:
            used.append("hydration")
        if history.activity is not None:
            used.append("activity")
        is_disc = has_history and dish.id not in last_eaten
        scored.append((score, dish, f1, reasons, is_disc, used))

    scored.sort(key=lambda t: (-t[0], t[1].id))  # deterministe
    chosen = scored[:k]

    # Diversite : au moins k // discovery_every plats jamais manges (toujours dans le cadre des filtres durs).
    n_disc = k // rc["discovery_every"] if has_history else 0
    if n_disc and sum(1 for t in chosen if t[4]) < n_disc:
        extras = [t for t in scored[k:] if t[4]]
        missing = n_disc - sum(1 for t in chosen if t[4])
        for extra in extras[:missing]:
            # remplace le moins bien classe des plats non-decouverte
            for idx in range(len(chosen) - 1, -1, -1):
                if not chosen[idx][4]:
                    chosen[idx] = extra
                    break
        chosen.sort(key=lambda t: (-t[0], t[1].id))

    items = [
        Recommendation(
            dish_id=d.id,
            score=round(s, 4),
            light=f1.light,
            reasons=reasons,
            is_discovery=disc,
            personalization_used=used,
            f1_reason_codes=[r.code for r in f1.reasons],
            data_status="partial" if d.gaps else "complete",
        )
        for s, d, f1, reasons, disc, used in chosen
    ]
    note = None if items else "NO_SAFE_DISH"
    return RecoResult(items, progress, budget, remaining_kcal, hydr, note=note)
