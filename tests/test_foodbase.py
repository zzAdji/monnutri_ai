import copy
import json
import shutil
from pathlib import Path

import pytest

from monnutri.foodbase.csv_import import build_raw, import_folder
from monnutri.foodbase.loader import build_foodbase, load_foodbase
from monnutri.foodbase.validate import validate_base

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "foodbase_sample.json"


@pytest.fixture
def raw():
    return json.load(open(SAMPLE, encoding="utf-8"))


def errors(raw, cfg):
    return validate_base(raw, cfg).errors


def test_sample_is_valid_but_flagged_synthetic(raw, cfg):
    r = validate_base(raw, cfg)
    assert r.ok, r.errors
    assert any(w.startswith("SYNTHETIC") for w in r.warnings) and any(w.startswith("NOT_VALIDATED") for w in r.warnings)


def test_sample_matches_json_schema(raw):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.load(open(ROOT / "schemas" / "food_base.schema.json", encoding="utf-8"))
    jsonschema.validate(raw, schema)
    bad = copy.deepcopy(raw)
    bad["foods"][0]["per_100g"].pop("sodium_mg")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, schema)


def test_loader_computes_recipe_dish_and_derives_hidden_sodium(cfg):
    fb = load_foodbase(SAMPLE, cfg)
    d = next(x for x in fb.dishes if x.id == "D101")
    # riz 200 g + haricots 150 g + tomate 80 g + huile 10 g + bouillon cube 5 g (valeurs synthetiques)
    expected_kcal = 2 * 130 + 1.5 * 120 + 0.8 * 20 + 0.1 * 880 + 0.05 * 230
    assert d.nutrients.kcal == pytest.approx(expected_kcal)
    assert d.hidden_sodium_sources == frozenset({"bouillon_cube"}) and d.synthetic
    assert fb.dish_units_g["D101"] == {"boule": 180.0} and fb.units_g["louche"] == 100.0
    assert len(fb.dishes) == 15 and "F001" in fb.foods


def test_loaded_dishes_work_in_the_reco_engine(cfg):
    from datetime import date
    from monnutri.models import Condition, DayState, UserHistory, UserProfile
    from monnutri.reco.engine import recommend
    fb = load_foodbase(SAMPLE, cfg)
    p = UserProfile("u", 50, "female", 75, 165, Condition.BOTH)
    res = recommend(p, DayState(date(2026, 10, 1)), UserHistory(), fb.dishes, cfg)
    assert res.items


def test_invalid_bases_are_rejected(raw, cfg):
    def mutate(fn):
        r = copy.deepcopy(raw); fn(r); return errors(r, cfg)
    assert any("aliment inconnu" in e for e in mutate(lambda r: r["dishes"][-1]["recipe"].append({"food_id": "F999", "grams": 10})))
    assert any("exactement un" in e for e in mutate(lambda r: r["dishes"][-1].update(nutrients_per_portion=r["foods"][0]["per_100g"])))
    assert any("validated" in e for e in mutate(lambda r: r["foods"][0].update(validation={"status": "validated"})))
    assert any("hors registre" in e for e in mutate(lambda r: r["foods"][0].update(hidden_sodium_sources=["inconnu"])))
    assert any("id invalide" in e for e in mutate(lambda r: r["foods"][0].update(id="X1")))
    assert any("source_id inconnu" in e for e in mutate(lambda r: r["foods"][0]["provenance"].update(source_id="S99")))
    assert any("negatif" in e for e in mutate(lambda r: r["foods"][0]["per_100g"].update(kcal=-1)))
    assert any("schema_version" in e for e in mutate(lambda r: r.update(schema_version="0.9")))
    with pytest.raises(ValueError):
        bad = copy.deepcopy(raw); bad["foods"][0]["category"] = "nope"
        build_foodbase(bad, cfg)


def test_validated_with_reviewer_is_accepted(raw, cfg):
    raw["foods"][0]["validation"] = {"status": "validated", "by": "Dr Exemple, dieteticienne", "on": "2026-10-05"}
    assert validate_base(raw, cfg).ok


def test_quality_warnings(raw, cfg):
    raw["foods"][0]["per_100g"].update(kcal=900, sugars_g=50, carbs_g=10)
    w = " ".join(validate_base(raw, cfg).warnings)
    assert "incoherent" in w and "sucres > glucides" in w


# ---- import CSV ----
def test_templates_import_to_a_loadable_base(tmp_path, cfg):
    shutil.copytree(ROOT / "data" / "templates", tmp_path / "csv")
    out = tmp_path / "base.json"
    errs, warns = import_folder(tmp_path / "csv", out, "test-1", cfg)
    assert errs == [] and any("SYNTHETIC" in w for w in warns)
    fb = load_foodbase(out, cfg)
    assert fb.dishes[0].nutrients.kcal == pytest.approx(260) and fb.dish_units_g["D001"]["boule"] == 180


def test_csv_errors_report_file_and_line(tmp_path, cfg):
    shutil.copytree(ROOT / "data" / "templates", tmp_path / "csv")
    f = tmp_path / "csv" / "foods.csv"
    f.write_text(f.read_text(encoding="utf-8").replace(",130,", ",abc,"), encoding="utf-8")
    errs, _ = import_folder(tmp_path / "csv", tmp_path / "x.json", "t", cfg)
    assert any("foods.csv:2" in e and "nombre attendu" in e for e in errs)
    assert not (tmp_path / "x.json").exists()           # rien d'ecrit tant que la base est invalide


def test_csv_decimal_comma_and_synonym_lang(tmp_path, cfg):
    shutil.copytree(ROOT / "data" / "templates", tmp_path / "csv")
    f = tmp_path / "csv" / "foods.csv"
    f.write_text(f.read_text(encoding="utf-8").replace(",0.4,", ",\"0,4\","), encoding="utf-8")
    raw, errs = build_raw(tmp_path / "csv", "t")
    assert errs == [] and raw["foods"][0]["per_100g"]["fiber_g"] == 0.4
    assert {"text": "rice", "lang": "en"} in raw["foods"][0]["synonyms"]
