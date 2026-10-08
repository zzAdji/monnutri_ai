"""Demo : python -m monnutri.demo  (plats SYNTHETIQUES : les resultats illustrent le moteur, pas des conseils)."""
from __future__ import annotations

from datetime import date, timedelta

from .config import load_config
from .data_io import load_dishes
from .models import (ActivityReport, Condition, DailySummary, DayState, Feedback, MealLog, Nutrients,
                     UserHistory, UserProfile)
from .reco.engine import recommend
from .reco.explain import render_reasons, small_step


def main() -> None:
    cfg, dishes = load_config(), load_dishes()
    names = {d.id: d.name for d in dishes}
    today = date(2026, 10, 1)
    profile = UserProfile("demo", 52, "female", 78, 163, Condition.BOTH, goal="lose",
                          exclusions=frozenset({"peanut"}))
    history = UserHistory(
        meals=[MealLog(today - timedelta(days=1), "T10"), MealLog(today - timedelta(days=2), "T13")],
        feedback=[Feedback("T02", "refused")],
        hydration_days={today - timedelta(days=i) for i in range(5)},
        activity=ActivityReport("moderate", today - timedelta(days=4)),
        daily=[DailySummary(today - timedelta(days=o), 3, 0.5 + (0.03 if o < 7 else 0)) for o in range(0, 14)],
    )
    state = DayState(today, Nutrients(kcal=350, sodium_mg=300), slot="lunch")
    res = recommend(profile, state, history, dishes, cfg)
    print(f"Budget {res.budget_kcal:.0f} kcal, reste {res.remaining_kcal:.0f} | etat: {res.progress} | hydratation active: {res.hydration_active}")
    for r in res.items:
        step = small_step(r.f1_reason_codes)
        print(f"- {names[r.dish_id]} [{r.light.value}] score={r.score}: {render_reasons(r.reasons)}" + (f" | petit pas : {step}" if step else ""))


if __name__ == "__main__":
    main()
