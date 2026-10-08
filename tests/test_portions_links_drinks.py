import json
from pathlib import Path

import pytest

from monnutri.foodbase.dedup import dedup
from monnutri.foodbase.links import used_in_index
from monnutri.foodbase.portions import FORBIDDEN, check_portions, classify, portions_for

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def raw():
    return json.load(open(ROOT / "data" / "foodbase_cm_v0.2.json", encoding="utf-8"))


def by_name(raw, text):
    return next(f for f in raw["foods"] if f["names"]["fr"].lower().startswith(text.lower()))


# ---------- portions : mesures locales logiques ----------
def test_every_entry_has_logical_portions_with_one_default(raw):
    for e in raw["foods"] + raw["dishes"]:
        assert check_portions(e) == [], (e["id"], e["names"]["fr"])
        assert sum(1 for p in e["portions"] if p.get("default")) == 1


def test_no_absurd_units_anywhere(raw):
    """Jamais « une assiette d'huile » ni « un bol d'oignon » ni « un verre de riz »."""
    for f in raw["foods"]:
        ids = {p["id"].split("_gro")[0] for p in f["portions"]}
        if f["category"] in ("fat", "seasoning"):
            assert ids.isdisjoint({"assiette", "bol", "louche", "verre", "boule", "tasse"}), f["names"]["fr"]
        if f["category"] == "drink":
            assert ids <= {"verre", "tasse", "bol", "bouteille_33cl", "bouteille_50cl", "bouteille_65cl", "bouteille_1l", "verre_a_vin", "dose", "cuillere_soupe", "cuillere_cafe", "portion"}, f["names"]["fr"]
        if f["category"] in ("fruit", "vegetable", "protein", "starch"):
            assert "verre" not in ids or classify(f) in ("porridge", "soup"), f["names"]["fr"]


@pytest.mark.parametrize("name,cat,default_unit", [
    ("Huile de palme", "fat", "cuillere_soupe"), ("Sel de cuisine", "seasoning", "cuillere_cafe"), ("Jus d'orange", "drink", "verre"),
    ("Oignon", "vegetable", "piece"), ("Feuilles de manioc, crues", "vegetable", "poignee"), ("Bouillie de maïs", "starch", "bol"),
    ("Couscous de manioc", "starch", "boule"), ("Lait de vache entier", "dairy", "verre"),
])
def test_default_unit_makes_sense(name, cat, default_unit):
    e = {"names": {"fr": name}, "category": cat, "extras": {}}
    ps = portions_for(e)
    assert next(p for p in ps if p.get("default"))["id"] == default_unit
    e["portions"] = ps
    assert check_portions(e) == []


def test_validator_rejects_a_plate_of_oil():
    e = {"names": {"fr": "Huile"}, "category": "fat", "portions": [{"id": "assiette", "label_fr": "assiette", "grams": 200, "basis": "assumed", "default": True}]}
    assert any("illogique" in x for x in check_portions(e))
    e["portions"] = [{"id": "verre", "label_fr": "verre", "grams": 250, "basis": "assumed", "default": True}]
    assert any("illogique" in x for x in check_portions(e))


def test_fruit_portions_come_from_the_guide(raw):
    orange = next(f for f in raw["foods"] if f["category"] == "fruit" and f["names"]["fr"].lower().startswith("orange"))
    p = next(x for x in orange["portions"] if x.get("default"))
    assert p["grams"] == 150 and p["basis"] == "sourced" and p["source_id"] == "S2"


def test_assumed_portions_are_never_labelled_as_measured(raw):
    for e in raw["foods"] + raw["dishes"]:
        for p in e["portions"]:
            if p["basis"] == "assumed":
                assert "source_id" not in p
            if p["basis"] == "sourced":
                assert p.get("source_id") == "S2"


# ---------- liens plats <-> ingrédients ----------
def test_components_point_to_real_simple_foods(raw):
    ids = {f["id"]: f for f in raw["foods"]}
    n_linked = n_total = 0
    for e in raw["foods"] + raw["dishes"]:
        for c in e.get("components", []):
            n_total += 1
            if c.get("food_id"):
                n_linked += 1
                assert c["food_id"] in ids and ids[c["food_id"]]["category"] not in ("mixed_dish",), (e["id"], c)
            else:
                assert c["match"] in ("generic", "group", "unresolved") and c.get("note")
    assert n_total > 1000 and n_linked / n_total > 0.8


def test_guide_recipes_are_linked_with_quantities(raw):
    d = raw["dishes"][0]
    assert [c["grams"] for c in d["components"]][:3] == [150.0, 150.0, 10.0]
    rice = next(c for c in d["components"] if c["text"].lower().startswith("riz"))
    assert rice["food_id"] and "cru" in next(f for f in raw["foods"] if f["id"] == rice["food_id"])["names"]["fr"].lower()   # quantités CRUES -> riz cru
    assert any(c["match"] == "group" and c["candidates"] for c in d["components"])                                       # « poisson » : espèce non précisée


def test_reverse_index_is_consistent(raw):
    idx = used_in_index(raw["foods"], raw["dishes"])
    for ing, users in list(idx.items())[:200]:
        for u in users:
            e = next(x for x in raw["foods"] + raw["dishes"] if x["id"] == u)
            assert ing in [c.get("food_id") for c in e["components"]]
    palm = next(f for f in raw["foods"] if f["names"]["fr"].startswith("Huile de palme, rouge"))
    assert len(idx[palm["id"]]) >= 20


# ---------- boissons ----------
def test_drinks_are_present_tagged_and_honest(raw):
    drinks = [f for f in raw["foods"] if f["category"] == "drink"]
    assert len(drinks) >= 30
    natural = [f for f in drinks if "boisson_naturelle" in f["tags"]]
    assert len(natural) >= 20 and not any("whisky" in f["names"]["fr"].lower() for f in natural)
    water = next(f for f in drinks if f["names"]["fr"] == "Eau de boisson")
    assert water["nutrient_gaps"] == [] and water["per_100g"]["kcal"] == 0
    todo = [f for f in drinks if "a_documenter" in f["tags"]]
    assert {"Bissap (jus d'hibiscus)", "Jus de gingembre", "Jus de baobab", "Jus de tamarin", "Jus de corossol", "Infusion de citronnelle"} == {f["names"]["fr"] for f in todo}
    coco = next(f for f in drinks if f["names"]["fr"].lower().startswith("eau de coco"))
    assert coco["nutrient_gaps"] != list(coco["per_100g"]) and "a_documenter" not in coco["tags"]     # eau de coco : documentée par la table du Congo, pas créée en double
    assert all(set(f["nutrient_gaps"]) == {"kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"} for f in todo)
    assert any("palme" in f["names"]["fr"].lower() and "vin" in f["names"]["fr"].lower() for f in natural)


def test_pure_compounds_follow_chemistry(raw):
    salt = by_name(raw, "Sel de cuisine")
    assert salt["per_100g"]["sodium_mg"] == pytest.approx(39340, rel=1e-3) and salt["category"] == "seasoning"
    assert 22.99 / 58.44 * 100000 == pytest.approx(39340, rel=1e-3)


# ---------- fusion des doublons (cas synthétiques) ----------
def mk(name, src, key, kcal, gaps=(), sodium=0, cooking=None, id_=None):
    n = {k: 0 for k in ("kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg")}
    n.update(kcal=kcal, sodium_mg=sodium)
    return {"id": id_, "names": {"fr": name}, "synonyms": [], "category": "starch", "per_100g": n, "provenance": {"source_id": src, "confidence": "table"},
            "nutrient_gaps": sorted(set(("sugars_g", "sat_fat_g") + tuple(gaps))), "tags": [], "hidden_sodium_sources": [], "validation": {"status": "draft"},
            "quality_flags": [], "extras": {}, "_src": src, "_key": key, "_cooking": cooking}


def run(existing, incoming):
    pool, ledger, _ = dedup(existing, incoming)
    return pool, ledger


def test_same_food_from_two_sources_merges_and_fills_sodium():
    a = mk("RIZ BLANC, BOUILLI", "ATLAS", "ATLAS:F001", 130, gaps=("sodium_mg",), id_="F001")
    b = mk("Riz blanc, bouilli", "CBC", "CBC:1", 135, sodium=2)
    pool, ledger = run([a], [b])
    assert len(pool) == 1 and pool[0]["id"] == "F001"
    assert pool[0]["per_100g"]["sodium_mg"] == 2 and "sodium_mg" not in pool[0]["nutrient_gaps"]          # CBC plus complet : devient la référence
    assert pool[0]["alternatives"] and pool[0]["merged_from"][0]["key"] == "CBC:1"


def test_different_cooking_state_is_not_merged():
    pool, _ = run([mk("Carotte, crue", "ATLAS", "A:1", 40, id_="F001")], [mk("Carotte, bouillie", "CBC", "C:1", 35)])
    assert len(pool) == 2


def test_same_source_different_values_stay_separate_but_identical_rows_collapse():
    a = mk("Igname", "CBC", "C:1", 100)
    pool, _ = run([a], [mk("Igname", "CBC", "C:2", 110)])
    assert len(pool) == 2
    pool2, ledger2 = run([mk("Igname", "CBC", "C:1", 100)], [mk("Igname", "CBC", "C:2", 100)])
    assert len(pool2) == 1 and ledger2[-1]["decision"] == "duplicate_row"


def test_conflicting_sources_are_flagged_and_sodium_not_borrowed():
    a = mk("Ndolè", "ATLAS", "A:1", 374, gaps=("sodium_mg",), id_="F001")
    b = mk("Ndolè", "KOU", "K:1", 100, sodium=50)
    pool, _ = run([a], [b])
    assert any("SOURCES_DIVERGENTES" in q for q in pool[0]["quality_flags"])
    assert "sodium_mg" in pool[0]["nutrient_gaps"] or pool[0]["per_100g"]["kcal"] == 100            # pas de sodium emprunté à une recette 3,7 fois moins calorique
    assert pool[0]["per_100g"]["sodium_mg"] in (0, 50)


def test_without_salt_is_not_the_same_as_with_salt():
    pool, _ = run([mk("Oseille bouillie, sans sel", "ATLAS", "A:1", 20, id_="F001")], [mk("Oseille bouillie, avec sel", "CBC", "C:1", 20)])
    assert len(pool) == 2


def test_first_id_is_kept_and_retired_id_is_recorded():
    a, b = mk("Mil, grain", "ATLAS", "A:1", 350, id_="F001"), mk("Mil, grain", "KOM", "K:1", 340, id_="F002")
    pool, ledger = run([a, b], [])
    assert len(pool) == 1 and pool[0]["id"] == "F001" and ledger[-1]["retired_id"] == "F002"
