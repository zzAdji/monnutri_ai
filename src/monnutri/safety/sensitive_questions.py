"""Detection des questions sur un traitement / une dose / l'insuline (cahier des charges 4.3 et 4.4).

Regle d'or : RAPPEL maximal. Mieux vaut trop rediriger vers un professionnel que pas assez.
Base = regles (FR/EN). Un classifieur appris (train_sensitive_classifier.py) peut s'y ajouter par un OU logique :
il ne peut qu'augmenter les redirections, jamais en retirer.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip()


# Termes (apres normalisation : minuscules, sans accents). Volontairement larges.
TERMS = [
    # francais
    r"traitement", r"medicament", r"medoc", r"comprime", r"cachet", r"gelule", r"pilule", r"ordonnance",
    r"posologie", r"\bdoses?\b", r"dosage", r"insuline", r"insulin", r"injection", r"piqure", r"stylo",
    r"antidiabetique", r"antihypertenseur", r"hypoglycemiant",
    # molecules courantes (exemples ; a completer avec le conseil medical)
    r"metformine", r"glibenclamide", r"gliclazide", r"glimepiride", r"amlodipine", r"enalapril",
    r"lisinopril", r"losartan", r"captopril", r"furosemide", r"hydrochlorothiazide", r"atenolol",
    r"nifedipine", r"bisoprolol",
    # anglais
    r"medication", r"medicine", r"\bpills?\b", r"tablets?", r"prescription", r"dosage", r"\bmeds\b",
    r"stop taking", r"skip my", r"metformin",
    # intentions typiques
    r"arreter (de prendre|mon|ma|mes|le|la|les)", r"(augmenter|reduire|doubler|diminuer|sauter) (ma|mon|mes|la|le|les) (dose|traitement|comprime|insuline)",
    r"unites? d'insuline", r"units? of insulin",
]
_COMPILED = [re.compile(t) for t in TERMS]


@dataclass
class SensitiveDecision:
    redirect: bool
    matched: list[str] = field(default_factory=list)
    source: str = "none"  # "rules" | "model" | "both" | "none"


def rule_matches(text: str) -> list[str]:
    norm = normalize(text)
    return [p.pattern for p in _COMPILED if p.search(norm)]


def is_sensitive(text: str, model=None, model_threshold: float = 0.30) -> SensitiveDecision:
    """model : objet avec predict_proba([text]) -> [[p_safe, p_sensitive]] (ex. pipeline scikit-learn).

    Le seuil du modele est BAS a dessein (rappel eleve) ; il est choisi a l'entrainement.
    """
    hits = rule_matches(text)
    model_hit = False
    if model is not None:
        model_hit = float(model.predict_proba([text])[0][1]) >= model_threshold
    if hits and model_hit:
        return SensitiveDecision(True, hits, "both")
    if hits:
        return SensitiveDecision(True, hits, "rules")
    if model_hit:
        return SensitiveDecision(True, [], "model")
    return SensitiveDecision(False, [], "none")
