import base64
import json

import pytest
from fastapi.testclient import TestClient

from monnutri.api.app import create_app
from monnutri.assistant.knowledge import load_knowledge


class FakeBackend:
    def __init__(self, response): self.response = response
    def analyze(self, image, prompt): return self.response


class FakeLLM:
    def generate(self, system, user): return "Les fibres viennent des legumes [P01]."


SCAN_JSON = json.dumps({"is_food": True, "items": [{"food_id": "F001", "label": "riz", "grams": 200, "confidence": 0.9}]})


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(backend=FakeBackend(SCAN_JSON), llm=FakeLLM(), kb=load_knowledge(allow_unvalidated=True)))


def test_health(client):
    r = client.get("/health")
    j = r.json()
    assert r.status_code == 200 and j["synthetic_data"] is True and j["config_version"] and j["base_version"]


def test_api_uses_the_same_ids_as_the_app_foodbase(client):
    """Les identifiants renvoyes par l'API doivent exister dans assets/data/foodbase.json de l'app."""
    import json
    from pathlib import Path
    base = json.load(open(Path(__file__).resolve().parents[1] / "data" / "foodbase_sample.json", encoding="utf-8"))
    ids = {f["id"] for f in base["foods"]}
    hits = client.post("/v1/foods/search", json={"query": "riz"}).json()
    assert hits and all(h["food_id"] in ids for h in hits)


def test_search(client):
    r = client.post("/v1/foods/search", json={"query": "ris"})
    assert r.status_code == 200 and r.json()[0]["food_id"] == "F001"


def test_meal_score_with_adjustment(client):
    body = {"items": [{"food_id": "F001", "grams": 250}, {"food_id": "F011", "grams": 10}], "condition": "hypertension"}
    r = client.post("/v1/meal/score", json=body)
    j = r.json()
    assert r.status_code == 200 and j["light"] == "red" and j["hidden_sodium"] == ["bouillon_cube"]
    assert j["adjustment"]["code"] == "LESS_SEASONING" and j["small_step"]


def test_meal_score_unknown_food_is_404_and_bad_grams_422(client):
    assert client.post("/v1/meal/score", json={"items": [{"food_id": "NOPE", "grams": 100}], "condition": "both"}).status_code == 404
    assert client.post("/v1/meal/score", json={"items": [{"food_id": "F001", "grams": -5}], "condition": "both"}).status_code == 422
    assert client.post("/v1/meal/score", json={"items": [], "condition": "both"}).status_code == 422


def test_recommend(client):
    body = {"profile": {"user_id": "u", "age": 50, "sex": "female", "weight_kg": 75, "height_cm": 165, "condition": "both",
                        "exclusions": ["peanut"]},
            "day": "2026-10-01", "slot": "lunch", "consumed": {"kcal": 300, "sodium_mg": 200},
            "history": {"hydration_days": ["2026-10-01", "2026-09-30", "2026-09-29", "2026-09-28"]}}
    r = client.post("/v1/recommend", json=body)
    j = r.json()
    assert r.status_code == 200 and j["items"] and j["hydration_active"] is True
    assert all(i["light"] != "red" and i["reasons_text"] for i in j["items"])
    assert "D011" not in {i["dish_id"] for i in j["items"]}      # arachide exclue


def test_alerts(client):
    assert client.post("/v1/alerts/glycemia", json={"value": 3.5, "unit": "mmol/L"}).json() == {"alert": "GLYCEMIA_LOW", "fullscreen": True}
    assert client.post("/v1/alerts/glycemia", json={"value": 1.0, "unit": "g/L"}).json()["alert"] is None
    assert client.post("/v1/alerts/blood-pressure", json={"systolic": 185, "diastolic": 100}).json()["alert"] == "BP_URGENT"


def test_assistant_routes(client):
    assert client.post("/v1/assistant/ask", json={"question": "Où trouver des fibres ?"}).json()["route"] == "answer"
    assert client.post("/v1/assistant/ask", json={"question": "quelle dose d'insuline ?"}).json()["route"] == "redirect"
    assert client.post("/v1/assistant/ask", json={"question": "je me sens très mal"}).json()["route"] == "emergency"


def test_assistant_without_llm_or_knowledge_stays_safe():
    c = TestClient(create_app())
    assert c.post("/v1/assistant/ask", json={"question": "Où trouver des fibres ?"}).json()["route"] == "no_answer"
    assert c.post("/v1/assistant/ask", json={"question": "dose de metformine"}).json()["route"] == "redirect"


def test_dictation(client):
    j = client.post("/v1/dictation/parse", json={"text": "200 g de riz et deux oeufs"}).json()
    assert {i["food_id"] for i in j["items"]} == {"F001", "F007"}


def test_scan_ok_and_errors(client):
    img = base64.b64encode(b"fake-image-bytes").decode()
    j = client.post("/v1/scan", json={"image_base64": img, "condition": "both"}).json()
    assert j["ok"] and j["items"][0]["food_id"] == "F001" and j["light"]
    assert client.post("/v1/scan", json={"image_base64": "!!!", "condition": "both"}).status_code == 422
    assert TestClient(create_app()).post("/v1/scan", json={"image_base64": img, "condition": "both"}).status_code == 503


def test_openapi_contract_lists_all_endpoints(client):
    paths = set(client.get("/openapi.json").json()["paths"])
    assert {"/v1/scan", "/v1/meal/score", "/v1/recommend", "/v1/assistant/ask", "/v1/dictation/parse",
            "/v1/alerts/glycemia", "/v1/alerts/blood-pressure", "/v1/foods/search"} <= paths


def _cm_client():
    from pathlib import Path
    return TestClient(create_app(foodbase_path=Path(__file__).resolve().parents[1] / "data" / "foodbase_cm_v0.2.json"))


def test_api_with_the_cameroon_base_never_gives_a_false_green():
    c = _cm_client()
    f = next(h for h in c.post("/v1/foods/search", json={"query": "riz blanc cru", "limit": 20}).json() if h["category"] == "starch")
    detail = c.get(f"/v1/foods/{f['food_id']}").json()
    body = {"items": [{"food_id": f["food_id"], "grams": 200}], "condition": "hypertension"}
    j = c.post("/v1/meal/score", json=body).json()
    if "sodium_mg" in detail["nutrient_gaps"]:
        assert j["f1_status"] == "not_evaluated" and j["light"] is None and "HIGH_SODIUM" in j["unevaluated"]
    j2 = c.post("/v1/meal/score", json={**body, "condition": "diabetes"}).json()
    assert j2["f1_status"] in ("partial", "complete")
    assert c.get("/health").json()["synthetic_data"] is False


def test_search_returns_local_portions_and_detail_links_both_ways():
    c = _cm_client()
    hit = c.post("/v1/foods/search", json={"query": "huile de palme"}).json()[0]
    assert hit["category"] == "fat" and hit["default_portion_g"] and {"assiette", "bol", "verre"}.isdisjoint(p["id"] for p in hit["portions"])
    d = c.get(f"/v1/foods/{hit['food_id']}").json()
    assert d["used_in"] and d["portions"][0]["basis"] in ("sourced", "standard_measure", "assumed")
    dish_id = d["used_in"][0]
    back = c.get(f"/v1/foods/{dish_id}").json() if dish_id.startswith("F") else None
    if back:
        assert hit["food_id"] in [x["food_id"] for x in back["components"]]            # plat -> ingredient ET ingredient -> plat
    assert c.get("/v1/foods/F999999").status_code == 404


def test_retired_ids_still_resolve():
    c = _cm_client()
    r = c.get("/v1/foods/F373")                       # retire (fusionne avec le plantain mur bouilli de l'Atlas)
    assert r.status_code == 200 and r.json()["food_id"] != "F373"


def test_native_drinks_can_be_searched_and_are_not_evaluated_when_unknown():
    c = _cm_client()
    hit = c.post("/v1/foods/search", json={"query": "bissap"}).json()[0]
    assert hit["category"] == "drink" and {p["id"] for p in hit["portions"]} >= {"verre"}
    j = c.post("/v1/meal/score", json={"items": [{"food_id": hit["food_id"], "grams": 250}], "condition": "diabetes"}).json()
    assert j["f1_status"] == "not_evaluated" and j["light"] is None
    water = c.post("/v1/foods/search", json={"query": "eau de boisson"}).json()[0]
    jw = c.post("/v1/meal/score", json={"items": [{"food_id": water["food_id"], "grams": 250}], "condition": "both"}).json()
    assert jw["f1_status"] == "complete" and jw["light"] == "green"
