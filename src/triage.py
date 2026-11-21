"""STUB triage module. Owner: Stream 2 (Triage & Gate). Issues: #8, #9, #10, #11. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 2 replaces the STUB bodies. Inputs are subject and body ONLY (FR-T2). Never reads the
dataset's `language` column.
"""
from typing import Optional, Tuple

from .data import ticket_text
from .interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN, TriageResult

_DE_HINTS = (" der ", " die ", " und ", " nicht ", " ich ", " wir ", "ausfall", " bitte ")


def detect_language(text: str) -> Tuple[str, float]:
    """STUB. Returns (code, confidence); code in {"en","de","unknown"}. Text only."""
    t = " " + text.lower() + " "
    if len(t.strip()) < 3:
        return LANG_UNKNOWN, 0.0
    return (LANG_DE, 0.6) if any(h in t for h in _DE_HINTS) else (LANG_EN, 0.6)


def triage(subject: Optional[str], body: Optional[str]) -> TriageResult:
    """STUB (fake values). subject None/""/whitespace is fine. Raises only on a real model error.
    Demo hook: body containing 'outage' or 'ausfall' returns high + Incident so GR1 can be seen."""
    text = ticket_text(subject, body)
    lang, lang_conf = detect_language(text)
    low = text.lower()
    hot = "outage" in low or "ausfall" in low
    return TriageResult(
        type="Incident" if hot else "Request",
        queue="Technical Support",
        priority="high" if hot else "medium",
        conf_type=0.80, conf_queue=0.70, conf_priority=0.75, conf_overall=0.70,
        language=lang, language_conf=lang_conf,
        p_high=0.90 if hot else 0.20, p_incident=0.90 if hot else 0.10)
