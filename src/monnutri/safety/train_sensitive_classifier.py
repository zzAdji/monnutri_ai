"""Entraine un petit classifieur FR/EN (TF-IDF caracteres + regression logistique) pour les questions sensibles.

Usage :
    python -m monnutri.safety.train_sensitive_classifier data/sensitive_seed.csv models/sensitive.joblib

CSV : colonnes `text,label` (label 1 = a rediriger vers un professionnel, 0 = reponse possible).
Le seuil est choisi pour garantir un RAPPEL >= cible sur un jeu de validation (puis a verifier sur un jeu de test).
"""
from __future__ import annotations

import csv
import sys

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .sensitive_questions import normalize


def load_csv(path: str) -> tuple[list[str], list[int]]:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return [normalize(r["text"]) for r in rows], [int(r["label"]) for r in rows]


def choose_threshold(y_true: np.ndarray, proba: np.ndarray, target_recall: float = 0.99) -> float:
    """Plus haut seuil qui conserve le rappel cible (donc le moins de faux positifs possible)."""
    best = 0.0
    for t in np.unique(np.concatenate([proba, [0.0]])):
        pred = proba >= t
        pos = y_true == 1
        recall = (pred & pos).sum() / max(1, pos.sum())
        if recall >= target_recall:
            best = max(best, float(t))
    return best


def train(csv_path: str, out_path: str, target_recall: float = 0.99, seed: int = 0) -> dict:
    X, y = load_csv(csv_path)
    X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=0.3, random_state=seed, stratify=y)
    model = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=1000)),
    ])
    model.fit(X_tr, y_tr)
    proba = model.predict_proba(X_val)[:, 1]
    thr = choose_threshold(np.array(y_val), proba, target_recall)
    pred = proba >= thr
    pos = np.array(y_val) == 1
    stats = {
        "n_train": len(X_tr), "n_val": len(X_val), "threshold": thr,
        "val_recall": float((pred & pos).sum() / max(1, pos.sum())),
        "val_false_positive_rate": float((pred & ~pos).sum() / max(1, (~pos).sum())),
    }
    joblib.dump({"model": model, "threshold": thr, "stats": stats}, out_path)
    return stats


if __name__ == "__main__":
    csv_path, out_path = sys.argv[1], sys.argv[2]
    print(train(csv_path, out_path))
