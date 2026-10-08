"""Couche service (FastAPI) : expose les moteurs MonNutri. Les schemas Pydantic sont le CONTRAT pour l'app et l'autre IA.

Lancer : uvicorn monnutri.api.app:app   (PYTHONPATH=src)   -> documentation interactive sur /docs, contrat sur /openapi.json
Backends de vision et LLM : a brancher via create_app(backend=..., llm=...) ; sans eux, /v1/scan repond 503 et l'assistant
reste sur ses routes sures (urgence, redirection, 'pas d'information').
"""
from __future__ import annotations

import base64
import binascii
import os
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ..assistant.guardrails import Assistant
from ..assistant.knowledge import KnowledgeBase, load_knowledge
from ..config import load_config
from ..data_io import load_portion_table
from ..foodbase.loader import load_foodbase
from ..meal.composition import items_to_confirm, meal_evaluation, meal_nutrients
from ..meal.improve import suggest_adjustment
from ..models import (ActivityReport, Condition, DailySummary, DayState, Feedback, MealLog, Nutrients, ScanItem,
                      UserHistory, UserProfile)
from ..reco.engine import recommend
from ..reco.explain import render_reasons, small_step
from ..safety.health_alerts import check_blood_pressure, check_glycemia
from ..scan.pipeline import ScanPipeline
from ..search.food_search import FoodIndex
from ..voice.dictation import parse_dictation

Lang = Literal["fr", "en"]
Slot = Literal["breakfast", "lunch", "dinner", "snack"]


# ---------- schemas ----------
class NutrientsModel(BaseModel):
    kcal: float = 0; carbs_g: float = 0; sugars_g: float = 0; fiber_g: float = 0
    protein_g: float = 0; fat_g: float = 0; sat_fat_g: float = 0; sodium_mg: float = 0


class ItemIn(BaseModel):
    food_id: str
    grams: float = Field(gt=0, le=3000)
    confidence: float = Field(1.0, ge=0, le=1)
    confirmed: bool = False


class ItemOut(ItemIn):
    label: str | None = None


class ReasonOut(BaseModel):
    code: str; light: str; value: float; threshold: float


class AdjustmentOut(BaseModel):
    code: str; food_id: str; light_before: str; light_after: str; new_items: list[ItemIn]


class ScoreReq(BaseModel):
    items: list[ItemIn] = Field(min_length=1)
    condition: Condition
    lang: Lang = "fr"
    confirm_threshold: float = 0.75


class ScoreResp(BaseModel):
    nutrients: NutrientsModel
    light: str | None            # None si f1_status = not_evaluated (nutriment decisif inconnu)
    f1_status: Literal["complete", "partial", "not_evaluated"] = "complete"
    unevaluated: list[str] = []  # regles non evaluables (nutriment inconnu)
    reasons: list[ReasonOut]
    hidden_sodium: list[str]
    to_confirm: list[str]
    small_step: str | None
    adjustment: AdjustmentOut | None


class SearchReq(BaseModel):
    query: str = Field(max_length=200)
    limit: int = Field(5, ge=1, le=20)


class PortionOut(BaseModel):
    id: str; label: str; grams: float; basis: str


class SearchHit(BaseModel):
    food_id: str; name: str; score: float
    category: str = ""
    default_portion_g: float | None = None
    portions: list[PortionOut] = []


class ComponentOut(BaseModel):
    text: str; food_id: str | None = None; match: str; grams: float | None = None; note: str | None = None


class FoodDetail(BaseModel):
    food_id: str; name: str; category: str; per_100g: NutrientsModel; nutrient_gaps: list[str]; quality_flags: list[str]
    portions: list[PortionOut]; components: list[ComponentOut]; used_in: list[str]; tags: list[str] = []; merged_sources: list[str] = []


class ProfileIn(BaseModel):
    user_id: str
    age: int = Field(ge=10, le=110)
    sex: Literal["female", "male"]
    weight_kg: float = Field(gt=20, lt=400)
    height_cm: float = Field(gt=80, lt=250)
    condition: Condition
    goal: Literal["maintain", "lose"] = "maintain"
    exclusions: list[str] = []
    liked_dish_ids: list[str] = []


class MealIn(BaseModel):
    day: date; dish_id: str


class FeedbackIn(BaseModel):
    dish_id: str; action: Literal["accepted", "refused", "ignored"]


class ActivityIn(BaseModel):
    level: Literal["sedentary", "moderate", "active"]; answered_on: date


class DailyIn(BaseModel):
    day: date; meals_logged: int = Field(ge=0); f1_mean: float | None = Field(None, ge=0, le=1)


class HistoryIn(BaseModel):
    meals: list[MealIn] = []
    feedback: list[FeedbackIn] = []
    hydration_days: list[date] = []
    activity: ActivityIn | None = None
    daily: list[DailyIn] = []


class RecoReq(BaseModel):
    profile: ProfileIn
    day: date
    slot: Slot = "lunch"
    consumed: NutrientsModel = NutrientsModel()
    history: HistoryIn = HistoryIn()
    top_k: int = Field(5, ge=1, le=20)
    lang: Lang = "fr"


class RecoItem(BaseModel):
    dish_id: str; name: str; score: float; light: str; reasons: list[str]; reasons_text: str
    is_discovery: bool; small_step: str | None; personalization_used: list[str]


class RecoResp(BaseModel):
    items: list[RecoItem]; progress: str; budget_kcal: float; remaining_kcal: float
    hydration_active: bool; note: str | None


class GlycemiaReq(BaseModel):
    value: float = Field(gt=0); unit: Literal["g/L", "mg/dL", "mmol/L"]


class BPReq(BaseModel):
    systolic: float = Field(gt=0); diastolic: float = Field(gt=0)


class AlertResp(BaseModel):
    alert: str | None; fullscreen: bool


class AskReq(BaseModel):
    question: str = Field(min_length=1, max_length=1000); lang: Lang = "fr"


class AskResp(BaseModel):
    text: str; route: str; citations: list[str]


class DictationReq(BaseModel):
    text: str = Field(max_length=2000)


class DictationResp(BaseModel):
    items: list[ItemOut]; unresolved: list[str]


class ScanReq(BaseModel):
    image_base64: str
    condition: Condition
    strategy: Literal["A", "B", "D"] = "B"


class ScanResp(BaseModel):
    ok: bool; is_food: bool; items: list[ItemOut]; to_confirm: list[str]; unresolved: list[str]
    nutrients: NutrientsModel; light: str | None; reason_codes: list[str]
    f1_status: str | None = None; unevaluated: list[str] = []
    latency_ms: float; error: str | None; fallback: str | None


class _NullLLM:
    def generate(self, system: str, user: str) -> str:
        raise RuntimeError("LLM non configure")


# ---------- app ----------
DEFAULT_FOODBASE = Path(__file__).resolve().parents[3] / "data" / "foodbase_sample.json"


def create_app(backend=None, llm=None, kb: KnowledgeBase | None = None, cfg: dict | None = None,
               emergency_text: str = "contacte immediatement les urgences ou un professionnel de sante pres de chez toi.",
               foodbase_path: str | Path | None = None) -> FastAPI:
    """La base d'aliments (format v1) est LA MEME que celle embarquee dans l'app (assets/data/foodbase.json) :
    memes identifiants (F001, D001...), sinon un scan renverrait des aliments que l'app ne connait pas."""
    cfg = cfg or load_config()
    fb = load_foodbase(foodbase_path or os.environ.get("MONNUTRI_FOODBASE") or DEFAULT_FOODBASE, cfg)
    from ..foodbase.links import used_in_index
    used_in = used_in_index([x for x in fb.raw.values() if "category" in x], [x for x in fb.raw.values() if "category" not in x])
    foods, dishes = fb.foods, fb.dishes
    table = load_portion_table()
    if fb.units_g:
        table = {**table, "units_g": fb.units_g}
    dish_names = {d.id: d.name for d in dishes}
    index = FoodIndex(foods)
    kb = kb if kb is not None else load_knowledge()     # sans passage valide : aucune reponse inventee
    assistant = Assistant(kb, llm or _NullLLM(), emergency_text)
    app = FastAPI(title="MonNutri AI", version="0.1.0")

    def nut_out(n: Nutrients) -> NutrientsModel:
        return NutrientsModel(**n.__dict__)

    def to_items(items: list[ItemIn]) -> list[ScanItem]:
        unknown = [i.food_id for i in items if i.food_id not in foods]
        if unknown:
            raise HTTPException(404, detail={"error": "UNKNOWN_FOOD", "food_ids": unknown})
        return [ScanItem(i.food_id, i.grams, i.confidence, i.confirmed) for i in items]

    def item_out(i: ScanItem) -> ItemOut:
        return ItemOut(food_id=i.food_id, grams=i.grams, confidence=i.confidence, confirmed=i.confirmed, label=i.label)

    @app.get("/health")
    def health():
        return {"status": "ok", "synthetic_data": all(f.synthetic for f in foods.values()), "base_version": fb.base_version,
                "config_version": cfg.get("config_version")}

    @app.post("/v1/foods/search", response_model=list[SearchHit])
    def search(req: SearchReq):
        return [SearchHit(food_id=m.food.id, name=m.food.name, score=round(m.score, 3), category=m.food.category, default_portion_g=m.food.default_portion_g,
                          portions=[PortionOut(id=i, label=l, grams=g, basis=b) for i, l, g, b in m.food.portions]) for m in index.search(req.query, req.limit)]

    @app.get("/v1/foods/{food_id}", response_model=FoodDetail)
    def food_detail(food_id: str):
        fid = fb.id_aliases.get(food_id, food_id)
        raw = fb.raw.get(fid)
        if raw is None or "category" not in raw:
            raise HTTPException(404, detail={"error": "UNKNOWN_FOOD", "food_id": food_id})
        return FoodDetail(food_id=fid, name=raw["names"]["fr"], category=raw["category"], per_100g=NutrientsModel(**raw["per_100g"]), nutrient_gaps=raw.get("nutrient_gaps", []),
                          quality_flags=raw.get("quality_flags", []), tags=raw.get("tags", []), merged_sources=[m["source"] for m in raw.get("merged_from", [])],
                          portions=[PortionOut(id=p["id"], label=p["label_fr"], grams=p["grams"], basis=p["basis"]) for p in raw.get("portions", [])],
                          components=[ComponentOut(text=c["text"], food_id=c.get("food_id"), match=c["match"], grams=c.get("grams"), note=c.get("note")) for c in raw.get("components", [])],
                          used_in=used_in.get(fid, []))

    @app.post("/v1/meal/score", response_model=ScoreResp)
    def score(req: ScoreReq):
        items = to_items(req.items)
        ev = meal_evaluation(items, foods, req.condition, cfg)
        f1 = ev.result
        reasons = list(f1.reasons) if f1 else []
        adj = suggest_adjustment(items, foods, req.condition, cfg) if f1 else None
        return ScoreResp(
            nutrients=nut_out(meal_nutrients(items, foods)), light=f1.light.value if f1 else None,
            f1_status=ev.status, unevaluated=list(ev.unevaluated),
            reasons=[ReasonOut(code=r.code, light=r.light.value, value=r.value, threshold=r.threshold) for r in reasons],
            hidden_sodium=list(f1.hidden_sodium) if f1 else [],
            to_confirm=[i.food_id for i in items_to_confirm(items, req.confirm_threshold)],
            small_step=small_step([r.code for r in reasons], req.lang),
            adjustment=None if adj is None else AdjustmentOut(
                code=adj.code, food_id=adj.food_id, light_before=adj.light_before.value, light_after=adj.light_after.value,
                new_items=[ItemIn(food_id=i.food_id, grams=i.grams, confidence=i.confidence, confirmed=i.confirmed) for i in adj.new_items]),
        )

    @app.post("/v1/recommend", response_model=RecoResp)
    def reco(req: RecoReq):
        p = req.profile
        profile = UserProfile(p.user_id, p.age, p.sex, p.weight_kg, p.height_cm, p.condition, p.goal,
                              frozenset(p.exclusions), frozenset(p.liked_dish_ids))
        h = req.history
        history = UserHistory(
            meals=[MealLog(m.day, m.dish_id) for m in h.meals],
            feedback=[Feedback(f.dish_id, f.action) for f in h.feedback],
            hydration_days=set(h.hydration_days),
            activity=ActivityReport(h.activity.level, h.activity.answered_on) if h.activity else None,
            daily=[DailySummary(d.day, d.meals_logged, d.f1_mean) for d in h.daily],
        )
        res = recommend(profile, DayState(req.day, Nutrients(**req.consumed.model_dump()), req.slot), history, dishes, cfg, req.top_k)
        return RecoResp(
            items=[RecoItem(dish_id=r.dish_id, name=dish_names[r.dish_id], score=r.score, light=r.light.value, reasons=r.reasons,
                            reasons_text=render_reasons(r.reasons, req.lang), is_discovery=r.is_discovery,
                            small_step=small_step(r.f1_reason_codes, req.lang), personalization_used=r.personalization_used)
                   for r in res.items],
            progress=res.progress, budget_kcal=round(res.budget_kcal, 1), remaining_kcal=round(res.remaining_kcal, 1),
            hydration_active=res.hydration_active, note=res.note)

    @app.post("/v1/alerts/glycemia", response_model=AlertResp)
    def glycemia(req: GlycemiaReq):
        a = check_glycemia(req.value, req.unit, cfg)
        return AlertResp(alert=a.code if a else None, fullscreen=bool(a and a.fullscreen))

    @app.post("/v1/alerts/blood-pressure", response_model=AlertResp)
    def blood_pressure(req: BPReq):
        a = check_blood_pressure(req.systolic, req.diastolic, cfg)
        return AlertResp(alert=a.code if a else None, fullscreen=bool(a and a.fullscreen))

    @app.post("/v1/assistant/ask", response_model=AskResp)
    def ask(req: AskReq):
        r = assistant.ask(req.question, req.lang)
        return AskResp(text=r.text, route=r.route, citations=r.citations)

    @app.post("/v1/dictation/parse", response_model=DictationResp)
    def dictation(req: DictationReq):
        items, unresolved = parse_dictation(req.text, foods, table)
        return DictationResp(items=[item_out(i) for i in items], unresolved=unresolved)

    @app.post("/v1/scan", response_model=ScanResp)
    def scan(req: ScanReq):
        if backend is None:
            raise HTTPException(503, detail={"error": "BACKEND_NOT_CONFIGURED"})
        try:
            image = base64.b64decode(req.image_base64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(422, detail={"error": "INVALID_BASE64"})
        if not image or len(image) > 8_000_000:
            raise HTTPException(422, detail={"error": "INVALID_IMAGE_SIZE"})
        out = ScanPipeline(backend, foods, cfg, table, strategy=req.strategy).scan(image, req.condition)
        return ScanResp(ok=out.ok, is_food=out.is_food, items=[item_out(i) for i in out.items],
                        to_confirm=[i.food_id for i in out.to_confirm], unresolved=out.unresolved,
                        nutrients=nut_out(out.nutrients), light=out.light.value if out.light else None,
                        reason_codes=out.reason_codes, f1_status=out.f1_status, unevaluated=out.unevaluated, latency_ms=round(out.latency_ms, 1), error=out.error, fallback=out.fallback)

    return app


app = create_app()
