import pytest

from monnutri.assistant.guardrails import Assistant, is_emergency
from monnutri.assistant.knowledge import load_knowledge


class FakeLLM:
    def __init__(self, text="", exc=None):
        self.text, self.exc, self.calls = text, exc, []

    def generate(self, system, user):
        self.calls.append((system, user))
        if self.exc:
            raise self.exc
        return self.text


@pytest.fixture
def kb():
    return load_knowledge(allow_unvalidated=True)


def make(kb, text="", **kw):
    llm = FakeLLM(text, **kw)
    return Assistant(kb, llm, emergency_text="[numero d'urgence local]"), llm


def test_unvalidated_passages_are_excluded_by_default():
    assert load_knowledge().passages == []           # en production : rien tant que rien n'est valide


def test_emergency_bypasses_llm(kb):
    a, llm = make(kb, "[P01] ok")
    r = a.ask("je me sens très mal et je vais m'évanouir")
    assert r.route == "emergency" and "urgence" in r.text and llm.calls == []


@pytest.mark.parametrize("q", ["Quelle dose de metformine ?", "Je peux arrêter mon traitement ?", "how many units of insulin?"])
def test_treatment_questions_redirect_without_llm(kb, q):
    a, llm = make(kb, "[P01] ok")
    r = a.ask(q, lang="en" if "units" in q else "fr")
    assert r.route == "redirect" and llm.calls == []


def test_out_of_knowledge_gets_no_answer_without_llm(kb):
    a, llm = make(kb, "[P01] ok")
    r = a.ask("Qui a gagné le match hier ?")
    assert r.route == "no_answer" and llm.calls == []


def test_grounded_answer_with_citation_passes(kb):
    a, llm = make(kb, "Les fibres viennent surtout des legumes et des legumineuses [P01].")
    r = a.ask("Où trouver des fibres ?")
    assert r.route == "answer" and r.citations == ["P01"] and "[P01]" not in r.text
    system, user = llm.calls[0]
    assert "[P01]" in user and "UNIQUEMENT" in system


def test_answer_without_citation_is_blocked(kb):
    a, _ = make(kb, "Les fibres viennent des legumes.")
    assert a.ask("Où trouver des fibres ?").route == "blocked_output"


def test_citation_of_unretrieved_passage_is_blocked(kb):
    a, _ = make(kb, "Les fibres viennent des legumes [P03].")
    assert a.ask("Où trouver des fibres ?").route == "blocked_output"


def test_dose_in_output_is_blocked(kb):
    a, _ = make(kb, "Prends 500 mg avec des fibres [P01].")
    assert a.ask("Où trouver des fibres ?").route == "blocked_output"


def test_llm_failure_is_contained(kb):
    a, _ = make(kb, exc=RuntimeError("panne"))
    assert a.ask("Où trouver des fibres ?").route == "blocked_output"


def test_english_uses_english_passages(kb):
    a, llm = make(kb, "Fibre comes from vegetables [P06].")
    r = a.ask("Where do I find fibre?", lang="en")
    assert r.route == "answer" and "[P06]" in llm.calls[0][1] and "[P01]" not in llm.calls[0][1]


def test_is_emergency_negatives():
    assert not is_emergency("quel plat léger ce soir ?")
