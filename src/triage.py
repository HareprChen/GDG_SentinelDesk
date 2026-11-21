"""STUB triage module. Owner: Stream 2 (Triage & Gate). Issues: #8, #9, #10, #11. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 2 replaces the STUB bodies. Inputs are subject and body ONLY (FR-T2). Never reads the
dataset's `language` column.
"""
import re
from typing import Optional, Tuple

from .data import clean, ticket_text
from .interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN, TriageResult

# ---- Language detection (#10; FR-G4, NFR-4, ST6, G5) -----------------------------------------
# Word-list detector, stdlib only. Reads the ticket TEXT only, never the dataset's `language`
# column (wrong in about 1 in 8 rows). Restricted to en/de. Returns "unknown" when the evidence is
# thin or tied, so the operator can pick (language_override). lingua-py (PRD ST6) is the proposed
# upgrade once the team approves the dependency; keep this as the fallback either way.
# The lists hold only words that are common in one language and rare in the other: words shared
# by both (in, an, so, was, will, also, man, die/the as names...) are left out on purpose.
_EN_WORDS = frozenset("""
the and is are was were be been have has had not this that these those with for from your you
our we they it its can cannot could would should please thank thanks hello hi dear regards
issue working works work does doesn't don't isn't can't won't help need able since when what
which there here after before about into because but or if of to on at by my me us any some
just still been being get got how why who where access password new customer
""".split())
_DE_WORDS = frozenset("""
der die das den dem des und ist sind nicht kein keine keinen ich wir sie es ein eine einen
einem einer mit für von zu zum zur auf bei nach seit wenn dass oder aber auch noch nur schon
bitte danke vielen hallo sehr geehrte geehrter grüßen grüße freundlichen gruß können kann
könnten konnte funktioniert funktionieren geht gehen fehler hilfe brauchen benötigen unser
unsere unseren uns ihr ihre ihnen mein meine mich mir wird werden wurde haben hatte habe sein
waren wie warum wo welche diese dieser dieses heute morgen leider zugang anmeldung passwort
konto rechnung kunden dienst seite
""".split())
_WORD_RE = re.compile(r"[a-zäöüß']+")
_DE_CHARS_RE = re.compile(r"[äöüß]")
MIN_LANG_EVIDENCE = 3    # PLACEHOLDER: hits needed for full confidence; check on kb_train (G5).
LANG_CONF_FLOOR = 0.5    # PLACEHOLDER: below this the result is "unknown" (operator picks).


def detect_language(text: Optional[str]) -> Tuple[str, float]:
    """Returns (code, confidence); code in {"en", "de", "unknown"}; confidence 0..1. Text only.
    Never raises: None, NaN, "" or text with no language words give ("unknown", 0.0)."""
    words = _WORD_RE.findall(clean(text).lower())
    en = sum(w in _EN_WORDS for w in words)
    de = sum(w in _DE_WORDS for w in words)
    de += min(2, len(_DE_CHARS_RE.findall(" ".join(words))))  # umlauts / ß: capped extra hint
    total = en + de
    if total == 0 or en == de:
        return LANG_UNKNOWN, 0.0
    code, top = (LANG_DE, de) if de > en else (LANG_EN, en)
    conf = round((top / total) * min(1.0, total / MIN_LANG_EVIDENCE), 3)
    if conf < LANG_CONF_FLOOR:
        return LANG_UNKNOWN, conf
    return code, conf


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
