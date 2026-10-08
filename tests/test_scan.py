import json

import pytest

from monnutri.models import Condition, Light
from monnutri.scan.pipeline import ScanPipeline, ShadowRunner, summarize_shadow
from monnutri.scan.prompts import build_detect_prompt, build_match_prompt, build_prompt
from monnutri.scan.schema import parse_model_output


class Fake:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.prompts = response, exc, []

    def analyze(self, image, prompt):
        self.prompts.append(prompt)
        if self.exc:
            raise self.exc
        return self.response


def js(items, is_food=True):
    return json.dumps({"is_food": is_food, "items": items})


def pipe(backend, foods, cfg, units, **kw):
    return ScanPipeline(backend, foods, cfg, units, **kw)


# ---- lecture robuste ----
def test_parse_fenced_json_and_clamps(foods):
    text = "Voici :\n```json\n" + js([{"food_id": "F01", "label": "riz", "grams": 200, "confidence": 1.7},
                                      {"food_id": "ZZZ", "label": "truc", "grams": -5, "confidence": "0.4"}]) + "\n```"
    p = parse_model_output(text, set(foods))
    assert p.ok and len(p.detections) == 2
    assert p.detections[0].confidence == 1.0 and p.detections[0].food_id == "F01"
    assert p.detections[1].food_id is None and p.detections[1].grams is None and p.detections[1].confidence == 0.4


@pytest.mark.parametrize("bad", ["", "pas du json", "{broken", "[1,2]", '{"items": "oops"}'])
def test_parse_garbage_never_crashes(foods, bad):
    assert parse_model_output(bad, set(foods)).ok is False


def test_parse_not_food(foods):
    p = parse_model_output(js([], is_food=False), set(foods))
    assert p.ok and not p.is_food


def test_parse_missing_confidence_means_to_confirm(foods):
    p = parse_model_output(js([{"food_id": "F01", "label": "riz", "grams": 100}]), set(foods))
    assert p.detections[0].confidence == 0.0


# ---- prompts ----
def test_prompts_contain_vocabulary_and_rules(foods):
    b = build_prompt("B", list(foods.values()))
    assert "F01: riz" in b and "JSON" in b and "conseil de sante" in b
    assert "reference" in build_prompt("D", list(foods.values()))
    assert "F01" not in build_prompt("A", list(foods.values()))
    assert "null" in build_detect_prompt()
    assert "candidats" in build_match_prompt(["ris"], {"ris": [foods["F01"]]})
    with pytest.raises(ValueError):
        build_prompt("Z", [])


# ---- pipeline ----
def test_pipeline_happy_path(foods, cfg, units):
    fake = Fake(js([{"food_id": "F01", "label": "riz", "grams": 200, "confidence": 0.9},
                    {"food_id": None, "label": "plantin", "grams": 150, "confidence": 0.95}]))
    out = pipe(fake, foods, cfg, units).scan(b"img", Condition.BOTH)
    assert out.ok and {i.food_id for i in out.items} == {"F01", "F03"} and out.light is not None
    plantain = next(i for i in out.items if i.food_id == "F03")
    assert plantain.confidence < 0.95            # plafonnee par la qualite de la correspondance
    assert out.nutrients.kcal > 0


def test_unknown_portion_forces_confirmation(foods, cfg, units):
    fake = Fake(js([{"food_id": "F01", "label": "riz", "grams": None, "confidence": 0.99}]))
    out = pipe(fake, foods, cfg, units).scan(b"img", Condition.BOTH)
    assert out.items[0].grams == units["default_grams_by_category"]["starch"]
    assert [i.food_id for i in out.to_confirm] == ["F01"]


def test_unresolved_label_is_reported_not_invented(foods, cfg, units):
    fake = Fake(js([{"food_id": None, "label": "xqzvw", "grams": 100, "confidence": 0.9}]))
    out = pipe(fake, foods, cfg, units).scan(b"img", Condition.BOTH)
    assert out.ok and out.items == [] and out.unresolved == ["xqzvw"]


def test_backend_failure_falls_back_to_manual(foods, cfg, units):
    out = pipe(Fake(exc=TimeoutError()), foods, cfg, units).scan(b"img", Condition.BOTH)
    assert not out.ok and out.fallback == "MANUAL_ENTRY" and out.error == "BACKEND_ERROR"


def test_invalid_output_falls_back_to_manual(foods, cfg, units):
    out = pipe(Fake("n'importe quoi"), foods, cfg, units).scan(b"img", Condition.BOTH)
    assert not out.ok and out.fallback == "MANUAL_ENTRY"


def test_not_food_photo(foods, cfg, units):
    out = pipe(Fake(js([], False)), foods, cfg, units).scan(b"img", Condition.BOTH)
    assert out.ok and not out.is_food and out.fallback == "NOT_FOOD"


def test_latency_measured_with_injected_clock(foods, cfg, units):
    ticks = iter([0.0, 2.5, 3.0, 4.0])
    out = pipe(Fake(js([])), foods, cfg, units, clock=lambda: next(ticks)).scan(b"img", Condition.BOTH)
    assert out.latency_ms == pytest.approx(2500)


# ---- mode ombre ----
def test_shadow_never_affects_user_and_is_compared(foods, cfg, units):
    good = js([{"food_id": "F01", "label": "riz", "grams": 100, "confidence": 0.9}])
    salty = js([{"food_id": "F01", "label": "riz", "grams": 100, "confidence": 0.9},
                {"food_id": "F11", "label": "cube", "grams": 20, "confidence": 0.9}])
    runner = ShadowRunner(pipe(Fake(good), foods, cfg, units), pipe(Fake(salty), foods, cfg, units))
    out = runner.scan(b"i", Condition.HYPERTENSION)
    assert [i.food_id for i in out.items] == ["F01"]           # l'utilisateur voit le principal
    s = summarize_shadow(runner.records)
    assert s["same_items_rate"] == 0 and s["light_disagreement_rate"] == 1.0


def test_shadow_crash_is_contained(foods, cfg, units):
    class Boom(ScanPipeline):
        def scan(self, *a, **k): raise RuntimeError("boom")
    good = js([{"food_id": "F01", "label": "riz", "grams": 100, "confidence": 0.9}])
    runner = ShadowRunner(pipe(Fake(good), foods, cfg, units), Boom(Fake(good), foods, cfg, units))
    assert runner.scan(b"i", Condition.BOTH).ok
    assert summarize_shadow(runner.records)["n_comparable"] == 0
