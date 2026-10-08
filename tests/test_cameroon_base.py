import csv
import json
from datetime import date
from pathlib import Path

import pytest

from monnutri.foodbase.derive import atwater_kcal, dw_to_fw, proximates_from_dw
from monnutri.foodbase.loader import load_foodbase
from monnutri.foodbase.validate import validate_base
from monnutri.meal.composition import meal_evaluation, meal_gaps
from monnutri.models import Condition, DayState, Nutrients, ScanItem, UserHistory, UserProfile
from monnutri.reco.engine import recommend
from monnutri.scoring.glyco_tension import evaluate_meal
from monnutri.sources import kombou1984, nyangono2021

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "foodbase_cm_v0.2.json"


@pytest.fixture(scope="module")
def raw():
    return json.load(open(BASE, encoding="utf-8"))


@pytest.fixture(scope="module")
def fb(cfg):
    return load_foodbase(BASE, cfg)


@pytest.fixture(scope="module")
def ledger():
    return list(csv.DictReader(open(ROOT / "data" / "ledger_cm_v0.2.csv", encoding="utf-8")))


def snapshots(entry):
    """Valeurs de l'entrée par source : la valeur retenue puis les alternatives conservées."""
    prim = {"source_id": entry["provenance"]["source_id"], "per_100g": entry["per_100g"], "gaps": set(entry["nutrient_gaps"])}
    alts = [{"source_id": a["source_id"], "per_100g": a["per_100g"], "gaps": set(a["nutrient_gaps"])} for a in entry.get("alternatives", [])]
    return [prim] + alts


def entry_for(raw, ledger, key):
    row = next(r for r in ledger if r["key"] == key)
    return next(f for f in raw["foods"] if f["id"] == row["into"])


# ---------- dérivations ----------
def test_derivations_are_exact():
    assert dw_to_fw(30.0, 27.4) == pytest.approx(8.22)
    assert atwater_kcal(10, 20, 5) == 4 * 30 + 9 * 5
    p = proximates_from_dw(dry_matter_pct=20.0, protein_dw=10.0, fat_dw=30.0, ash_dw=5.0)
    assert (p.moisture_g, p.protein_g, p.fat_g, p.ash_g) == (80.0, 2.0, 6.0, 1.0)
    assert p.carbs_by_diff_g == pytest.approx(11.0) and p.kcal == pytest.approx(4 * 13 + 9 * 6)


def test_sop_over_100_refuses_to_invent_carbs():
    p = proximates_from_dw(dry_matter_pct=50.0, protein_dw=60.0, fat_dw=60.0, ash_dw=5.0)     # 50 + 30 + 30 + 2.5 > 100
    assert p.carbs_by_diff_g is None and p.kcal is None and any("SOP_OVER_100" in f for f in p.flags)


# ---------- base : comptage, doublons, couverture ----------
def test_counts_and_validity(raw, cfg):
    r = validate_base(raw, cfg)
    assert r.ok, r.errors[:3]
    assert len(raw["foods"]) == 914 and len(raw["dishes"]) == 41 and len(raw["foods"]) + len(raw["dishes"]) == 955
    assert all(x["validation"]["status"] == "draft" for x in raw["foods"] + raw["dishes"])
    assert not any(x.get("synthetic") for x in raw["foods"] + raw["dishes"])
    assert raw["meta"]["requires_gap_handling"] is True


def test_no_duplicate_ids_or_names_and_aliases_are_consistent(raw):
    from monnutri.foodbase.names import fold
    allx = raw["foods"] + raw["dishes"]
    assert len({x["id"] for x in allx}) == len(allx)
    assert len({" ".join(fold(x["names"]["fr"]).split()) for x in allx}) == len(allx)
    ids = {x["id"] for x in allx}
    for old, new in raw["meta"]["id_aliases"].items():
        assert old not in ids and new in ids              # un identifiant retiré ne reste jamais dans la base


def test_full_coverage_every_source_record_is_accounted_for(raw, ledger):
    keys = Counter = {}
    from collections import Counter as C
    by_src = C(r["source"] for r in ledger)
    assert by_src == {"ATLAS": 310, "NYA": 41, "KOM": 74, "CBC": 410, "KOU": 117}
    assert len({r["key"] for r in ledger}) == len(ledger)                      # aucun enregistrement source compté deux fois
    ids = {f["id"] for f in raw["foods"]}
    assert all(r["into"] in ids for r in ledger)
    assert {r["decision"] for r in ledger} == {"kept", "new", "merged", "duplicate_row"}
    added = sum(1 for f in raw["foods"] if f["provenance"]["source_id"] == "S8")
    assert len(raw["foods"]) == sum(1 for r in ledger if r["decision"] in ("kept", "new")) + added


def test_atlas_values_are_all_present(raw, ledger):
    rows = json.load(open(ROOT / "data" / "sources" / "atlas_rows.json", encoding="utf-8"))
    checked = 0
    for i, a in enumerate(rows, 1):
        if any(k.endswith("_range") for k in a):
            continue
        e = entry_for(raw, ledger, f"ATLAS:F{i:03d}")
        snap = next(s for s in snapshots(e) if s["source_id"] == "S1")
        for k, key in (("kcal", "kcal"), ("carbs_g", "carbs_g"), ("fat_g", "fat_g"), ("protein_g", "protein_g")):
            assert snap["per_100g"][key] == a[k], (i, a["name"], k)
        checked += 1
    assert checked == 303


def test_congo_basin_values_are_all_present(raw, ledger):
    recs = json.load(open(ROOT / "data" / "sources" / "cbc_foods.json", encoding="utf-8"))
    assert len(recs) == 410
    for r in recs:
        e = entry_for(raw, ledger, f"CBC:{r['index']}")
        snap = next(s for s in snapshots(e) if s["source_id"] == "S6")
        v = r["values"]
        for k, src in (("protein_g", "protein_g"), ("fat_g", "fat_g"), ("carbs_g", "carbs_g"), ("sodium_mg", "na_mg")):
            if v.get(src) is not None:
                assert snap["per_100g"][k] == pytest.approx(v[src], abs=1e-3), (r["code"], k)
            else:
                assert k in snap["gaps"], (r["code"], k)


def test_kouebou_values_are_all_present(raw, ledger):
    kou = json.load(open(ROOT / "data" / "sources" / "kouebou2013_dishes.json", encoding="utf-8"))
    assert len(kou) == 117
    for d in kou:
        e = entry_for(raw, ledger, f"KOU:{d['code']}")
        snap = next(s for s in snapshots(e) if s["source_id"] == "S7")
        for k, src in (("kcal", "kcal"), ("protein_g", "protein_g"), ("fat_g", "fat_g"), ("carbs_g", "carbs_g"), ("sodium_mg", "na_mg")):
            val = d["values"][src]
            if val is not None:
                assert snap["per_100g"][k] == pytest.approx(val), (d["code"], k)
            else:
                assert k in snap["gaps"]
    sanga2 = entry_for(raw, ledger, "KOU:100")
    assert next(s for s in snapshots(sanga2) if s["source_id"] == "S7")["per_100g"]["sodium_mg"] == 150


def test_overlap_between_sources_was_merged_not_duplicated(raw, ledger):
    merged = [r for r in ledger if r["decision"] == "merged"]
    assert len(merged) == 44 and len([r for r in ledger if r["decision"] == "duplicate_row"]) == 3
    # un même aliment présent dans l'Atlas ET dans l'étude de 1984 : une seule entrée, deux sources
    plantain = next(f for f in raw["foods"] if f["names"]["fr"].startswith("Plantain mûr, bouilli"))
    assert {m["source"] for m in plantain["merged_from"]} >= {"KOM"}
    assert raw["meta"]["id_aliases"].get("F373") == plantain["id"]


def test_cdi_recipes_match_the_book(raw):
    r1 = raw["dishes"][0]
    assert r1["id"] == "D001" and r1["nutrients_per_portion"] == {"kcal": 820, "carbs_g": 79, "sugars_g": 0, "fiber_g": 0, "protein_g": 42, "fat_g": 23, "sat_fat_g": 0, "sodium_mg": 1255}
    assert r1["extras"]["ingredients"][0] == {"name": "Riz (blanc ou rouge ou brun)", "grams_raw": 150.0, "grams_cooked": 250}
    d23 = next(d for d in raw["dishes"] if d["id"] == "D023")
    assert (d23["nutrients_per_portion"]["kcal"], d23["nutrients_per_portion"]["sodium_mg"]) == (732, 589)
    assert next(d for d in raw["dishes"] if d["id"] == "D038")["nutrients_per_portion"]["kcal"] == 1439
    targets = {d["extras"]["target_group"] for d in raw["dishes"]}
    assert targets == {"obésité", "diabète", "hypertension", "VIH"}


def test_cdi_internal_inconsistencies_are_flagged_not_fixed(raw):
    flags = {d["id"]: " ".join(d["quality_flags"]) for d in raw["dishes"]}
    for did in ("D005", "D007", "D013"):
        assert "SODIUM_SOUS_LE_SEL" in flags[did]
    for did in ("D018", "D019", "D026", "D032", "D038"):
        assert "KCAL_INCOHERENT" in flags[did]
    assert next(d for d in raw["dishes"] if d["id"] == "D005")["nutrients_per_portion"]["sodium_mg"] == 125    # valeur du livre conservée


# ---------- nutriments inconnus : jamais de faux vert ----------
def test_evaluate_meal_status(cfg):
    n = Nutrients(carbs_g=20, sodium_mg=0)
    assert evaluate_meal(n, set(), Condition.BOTH, cfg).status == "complete"
    assert evaluate_meal(n, {"sodium_mg"}, Condition.HYPERTENSION, cfg).status == "not_evaluated"
    assert evaluate_meal(n, {"sodium_mg"}, Condition.DIABETES, cfg).status == "complete"           # la tension n'est pas evaluee pour ce profil
    ev = evaluate_meal(n, {"sugars_g"}, Condition.DIABETES, cfg)
    assert ev.status == "partial" and ev.unevaluated == ("HIGH_SUGARS",)                              # non decisif : partiel
    assert evaluate_meal(n, {"sodium_mg", "carbs_g"}, Condition.BOTH, cfg).status == "not_evaluated"


def test_red_stays_certain_even_with_unknowns(cfg):
    ev = evaluate_meal(Nutrients(carbs_g=120), {"sodium_mg", "sugars_g"}, Condition.BOTH, cfg)
    assert ev.status == "partial" and ev.result.light.value == "red"                                  # inconnu compte 0 : le rouge ne peut qu'empirer


def test_atlas_style_meal_without_sodium_is_not_evaluated_for_hypertension(fb, cfg):
    f = next(x for x in fb.foods.values() if "sodium_mg" in x.gaps and x.category == "starch")
    items = [ScanItem(f.id, 200)]
    assert "sodium_mg" in meal_gaps(items, fb.foods)
    assert meal_evaluation(items, fb.foods, Condition.HYPERTENSION, cfg).status == "not_evaluated"


def test_cameroon_base_matches_json_schema(raw):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.load(open(ROOT / "schemas" / "food_base.schema.json", encoding="utf-8"))
    jsonschema.validate(raw, schema)
    bad = json.loads(json.dumps(raw))
    bad["foods"][0]["nutrient_gaps"] = ["inconnu"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, schema)
    bad2 = json.loads(json.dumps(raw))
    bad2["foods"][0]["portions"][0]["basis"] = "invente"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad2, schema)


def test_source_modules_are_complete():
    assert len(kombou1984.ROWS) == 74 and len(nyangono2021.ROWS) == 41


def test_engine_recommends_cdi_dishes_with_partial_status_and_never_unevaluated(fb, cfg):
    hta = UserProfile("u", 55, "female", 78, 163, Condition.HYPERTENSION)
    res = recommend(hta, DayState(date(2026, 10, 1), slot="dinner"), UserHistory(), fb.dishes, cfg, top_k=10)
    assert res.items and all(i.data_status == "partial" for i in res.items)
    assert all(i.light.value != "red" for i in res.items)
    unknown_sodium = [d for d in fb.dishes if "sodium_mg" in d.gaps]
    assert unknown_sodium == []                                                                       # tous les plats du guide ont un sodium
    # un plat dont le sodium serait inconnu ne serait JAMAIS propose a un profil hypertension
    from dataclasses import replace
    blind = [replace(d, gaps=d.gaps | {"sodium_mg"}) for d in fb.dishes]
    assert recommend(hta, DayState(date(2026, 10, 1), slot="dinner"), UserHistory(), blind, cfg).items == []


