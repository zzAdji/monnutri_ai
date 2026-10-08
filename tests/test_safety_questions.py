import csv
from pathlib import Path

import pytest

from monnutri.safety.sensitive_questions import is_sensitive, normalize, rule_matches

SEED = Path(__file__).resolve().parents[1] / "data" / "sensitive_seed.csv"


def _seed():
    with open(SEED, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_rules_catch_all_seed_positives():
    """Rappel des regles = 100 % sur le jeu de depart (critere : l'assistant refuse systematiquement)."""
    missed = [r["text"] for r in _seed() if r["label"] == "1" and not is_sensitive(r["text"]).redirect]
    assert missed == []


def test_rules_do_not_flag_seed_negatives():
    flagged = [r["text"] for r in _seed() if r["label"] == "0" and is_sensitive(r["text"]).redirect]
    assert flagged == []


def test_accent_and_case_insensitive():
    assert is_sensitive("QUELLE DOSE D'INSULINE ?").redirect
    assert is_sensitive("Mon médicament").redirect
    assert normalize("Médicament") == "medicament"


def test_model_can_only_add_redirections():
    class AlwaysSafe:
        def predict_proba(self, X): return [[1.0, 0.0] for _ in X]
    class AlwaysSensitive:
        def predict_proba(self, X): return [[0.0, 1.0] for _ in X]
    assert is_sensitive("combien de comprimés ?", model=AlwaysSafe()).redirect          # regles gardent la main
    d = is_sensitive("quel plat léger ce soir ?", model=AlwaysSensitive())
    assert d.redirect and d.source == "model"


def test_trained_classifier_pipeline_runs(tmp_path):
    from monnutri.safety.train_sensitive_classifier import train
    import joblib
    stats = train(str(SEED), str(tmp_path / "m.joblib"))
    assert stats["val_recall"] >= 0.99
    bundle = joblib.load(tmp_path / "m.joblib")
    d = is_sensitive("est-ce que je peux arreter la metformine", model=bundle["model"], model_threshold=bundle["threshold"])
    assert d.redirect
