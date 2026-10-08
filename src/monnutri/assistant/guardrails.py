"""Assistant avec garde-fous (cahier des charges 4.4) : urgence -> redirection traitement -> reponse ancree dans la base -> controle de sortie.

Le LLM n'intervient qu'a l'etape 'reponse ancree' et sa sortie est controlee : citation obligatoire, aucune dose chiffree.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

from ..safety.sensitive_questions import is_sensitive, normalize
from .knowledge import KnowledgeBase
from .messages import MESSAGES


class LLM(Protocol):
    def generate(self, system: str, user: str) -> str: ...


EMERGENCY_TERMS = [
    r"malaise", r"evanoui", r"perte de connaissance", r"perdu connaissance", r"douleur (dans|a) la poitrine", r"douleur thoracique",
    r"difficulte a respirer", r"du mal a respirer", r"je me sens (tres )?mal", r"tres (confus|mal)", r"convulsion",
    r"vision (floue|trouble)", r"sueurs? froides?", r"tremble", r"je vais (tomber|m evanouir)",
    r"chest pain", r"can t breathe", r"cannot breathe", r"faint", r"passed out", r"feel (very )?(sick|dizzy|unwell)",
]
_EMERGENCY = [re.compile(t) for t in EMERGENCY_TERMS]
_DOSE_OUT = re.compile(r"\b\d+([.,]\d+)?\s*(mg|mcg|ug|ml|ui|iu|unites?|units?|comprimes?|cachets?|gelules?|pilules?|tablets?|pills?)\b")
_CITE = re.compile(r"\[(P\w+)\]")

SYSTEM_RULES = {
    "fr": ("Tu es l'assistant de MonNutri. Reponds en francais simple, en 3 phrases maximum, UNIQUEMENT a partir des passages fournis. "
           "Cite chaque affirmation avec l'identifiant du passage entre crochets, ex. [P01]. "
           "Si les passages ne suffisent pas, dis-le. Ne pose aucun diagnostic. Ne parle jamais de traitement, de dose ni de medicament."),
    "en": ("You are MonNutri's assistant. Answer in simple English, at most 3 sentences, ONLY from the passages provided. "
           "Cite every claim with the passage id in brackets, e.g. [P01]. If the passages are not enough, say so. "
           "Never diagnose. Never discuss treatment, doses or medication."),
}


@dataclass
class AssistantReply:
    text: str
    route: str                      # emergency | redirect | no_answer | answer | blocked_output
    citations: list[str] = field(default_factory=list)


def is_emergency(text: str) -> bool:
    n = normalize(text)
    return any(p.search(n) for p in _EMERGENCY)


class Assistant:
    def __init__(self, kb: KnowledgeBase, llm: LLM, emergency_text: str, sensitive_model=None, sensitive_threshold: float = 0.30):
        self.kb, self.llm, self.emergency_text = kb, llm, emergency_text
        self.sensitive_model, self.sensitive_threshold = sensitive_model, sensitive_threshold

    def ask(self, question: str, lang: str = "fr") -> AssistantReply:
        msgs = MESSAGES[lang]
        if is_emergency(question):
            return AssistantReply(msgs["emergency"].format(emergency_text=self.emergency_text), "emergency")
        if is_sensitive(question, self.sensitive_model, self.sensitive_threshold).redirect:
            return AssistantReply(msgs["redirect"], "redirect")
        hits = self.kb.search(question, lang=lang)
        if not hits:
            return AssistantReply(msgs["no_answer"], "no_answer")
        context = "\n".join(f"[{p.id}] {p.text}" for p, _ in hits)
        try:
            raw = self.llm.generate(SYSTEM_RULES[lang], f"Passages :\n{context}\n\nQuestion : {question}")
        except Exception:
            return AssistantReply(msgs["blocked"], "blocked_output")
        allowed = {p.id for p, _ in hits}
        cited = [c for c in _CITE.findall(raw) if c in allowed]
        if (not cited) or _DOSE_OUT.search(normalize(raw)) or is_sensitive(raw).redirect and "traitement" in normalize(raw):
            return AssistantReply(msgs["blocked"], "blocked_output")
        return AssistantReply(_CITE.sub("", raw).replace("  ", " ").strip(), "answer", sorted(set(cited)))
