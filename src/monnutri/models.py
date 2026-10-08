"""Structures de donnees partagees par les moteurs."""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import date, datetime
from enum import Enum


class Condition(str, Enum):
    DIABETES = "diabetes"
    HYPERTENSION = "hypertension"
    BOTH = "both"
    OTHER = "other"


class Light(str, Enum):
    GREEN = "green"
    ORANGE = "orange"
    RED = "red"


LIGHT_VALUE = {Light.GREEN: 1.0, Light.ORANGE: 0.5, Light.RED: 0.0}
LIGHT_RANK = {Light.GREEN: 0, Light.ORANGE: 1, Light.RED: 2}


@dataclass(frozen=True)
class Nutrients:
    kcal: float = 0.0
    carbs_g: float = 0.0
    sugars_g: float = 0.0
    fiber_g: float = 0.0
    protein_g: float = 0.0
    fat_g: float = 0.0
    sat_fat_g: float = 0.0
    sodium_mg: float = 0.0

    def __add__(self, other: "Nutrients") -> "Nutrients":
        return Nutrients(**{f.name: getattr(self, f.name) + getattr(other, f.name) for f in fields(self)})

    def scaled(self, factor: float) -> "Nutrients":
        return Nutrients(**{f.name: getattr(self, f.name) * factor for f in fields(self)})


@dataclass(frozen=True)
class Dish:
    id: str
    name: str
    nutrients: Nutrients                     # pour la portion de reference
    tags: frozenset[str] = frozenset()       # ex. "fish", "pork", "vegetarian"
    hidden_sodium_sources: frozenset[str] = frozenset()  # ex. "bouillon_cube", "poisson_fume"
    water_rich: bool = False
    availability: float = 1.0                # 0..1, disponibilite locale
    prep_minutes: int = 30
    synthetic: bool = False                  # True = valeur d'exemple, PAS une donnee validee
    gaps: frozenset[str] = frozenset()       # nutriments INCONNUS dans la source (valeur 0.0 = 'inconnu', pas 'zero')


@dataclass
class UserProfile:
    user_id: str
    age: int
    sex: str                                 # "female" | "male"
    weight_kg: float
    height_cm: float
    condition: Condition
    goal: str = "maintain"                   # "maintain" | "lose"
    exclusions: frozenset[str] = frozenset() # tags exclus
    liked_dish_ids: frozenset[str] = frozenset()


@dataclass
class MealLog:
    day: date
    dish_id: str


@dataclass
class Feedback:
    dish_id: str
    action: str                              # "accepted" | "refused" | "ignored"
    at: datetime | None = None


@dataclass
class ActivityReport:
    level: str                               # "sedentary" | "moderate" | "active"
    answered_on: date


@dataclass
class DailySummary:
    day: date
    meals_logged: int
    f1_mean: float | None = None             # moyenne des feux du jour (vert=1, orange=.5, rouge=0)
    within_budget: bool | None = None


@dataclass
class DayState:
    day: date
    consumed: Nutrients = field(default_factory=Nutrients)
    slot: str = "lunch"                      # breakfast | lunch | dinner | snack


@dataclass
class UserHistory:
    meals: list[MealLog] = field(default_factory=list)
    feedback: list[Feedback] = field(default_factory=list)
    hydration_days: set[date] = field(default_factory=set)
    activity: ActivityReport | None = None
    daily: list[DailySummary] = field(default_factory=list)


@dataclass(frozen=True)
class Food:
    """Aliment simple, valeurs pour 100 g. `category` : starch | protein | vegetable | fat | seasoning | fruit | other."""
    id: str
    name: str
    per_100g: Nutrients
    category: str = "other"
    synonyms: frozenset[str] = frozenset()
    tags: frozenset[str] = frozenset()
    hidden_sodium_sources: frozenset[str] = frozenset()
    synthetic: bool = False
    gaps: frozenset[str] = frozenset()       # nutriments INCONNUS dans la source
    default_portion_g: float | None = None   # portion par defaut en grammes (mesure locale logique)
    portions: tuple = ()                     # ((id, libelle, grammes, base), ...)


@dataclass
class ScanItem:
    """Element d'un repas (issu d'un scan, d'une dictee ou d'une saisie)."""
    food_id: str
    grams: float
    confidence: float = 1.0
    confirmed: bool = False
    label: str | None = None
