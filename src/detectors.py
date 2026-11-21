"""Stream 4 pre-draft and post-draft detectors: GR4 (unsupported ask), GR5 helper, GR8 (injection).
Owner: Stream 4 (Grounded Reply & Safety). Issues: #19 (GR4, GR5), #20 (GR8). Interface: #2.
Stream 4 detects, Stream 2's gate decides: each detector returns a Reason or None, never raises.
Word lists live in src/safety_terms.py so GR4, GR8 and the validator share them. Stdlib only.
"""
from typing import Iterable, List, Optional

from .interfaces import GR4, GR5, GR8, OUTCOME_VALIDATION_FAILED, DraftResult, Precedent, Reason
from .safety_terms import ASK_TERMS, find_injection, find_terms

MAX_QUOTE = 60      # characters of the injection snippet quoted in the GR8 message
MAX_TERMS_SHOWN = 4


def _dedup(items: Iterable[str]) -> List[str]:
    seen, out = set(), []
    for it in items:
        key = it.lower()
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def unsupported_ask_terms(text: Optional[str], precedents: Optional[Iterable[Precedent]]) -> List[str]:
    """Ask terms found in the ticket that appear in none of the precedent answers (best first)."""
    asked = _dedup(find_terms(text or "", ASK_TERMS))
    if not asked:
        return []
    answers = " \n ".join((getattr(p, "answer", "") or "") for p in (precedents or []))
    covered = {t.lower() for t in find_terms(answers, asked)} if answers.strip() else set()
    return [t for t in asked if t.lower() not in covered]


def gr4_unsupported_ask(text: Optional[str], precedents: Optional[List[Precedent]]) -> Optional[Reason]:
    """GR4: the ticket asks for something that needs policy, price, SLA, legal, call-back or
    integration authority, and no retrieved past answer covers that topic. Returns None otherwise."""
    missing = unsupported_ask_terms(text, precedents)
    if not missing:
        return None
    shown = ", ".join('"%s"' % t for t in missing[:MAX_TERMS_SHOWN])
    if len(missing) > MAX_TERMS_SHOWN:
        shown += " and %d more" % (len(missing) - MAX_TERMS_SHOWN)
    return Reason(GR4, "Customer asks about %s, which no similar past answer covers. "
                       "Needs a person with authority to answer (refund, price, SLA, legal, "
                       "call-back or integration); do not auto-reply." % shown)


def _quote(snippet: str) -> str:
    s = " ".join((snippet or "").split())
    return s if len(s) <= MAX_QUOTE else s[:MAX_QUOTE - 3].rstrip() + "..."


def _to_word_end(text: str, snippet: str) -> str:
    """Extend a match like "act as an admin" to the end of the word ("...administrator")."""
    i = text.find(snippet)
    if i < 0:
        return snippet
    j = i + len(snippet)
    while j < len(text) and j - i < MAX_QUOTE and text[j].isalnum():
        j += 1
    return text[i:j]


def gr8_injection(text: Optional[str]) -> Optional[Reason]:
    """GR8: the ticket contains text that tries to give the model instructions. Quotes the match."""
    text = text or ""
    hits = find_injection(text)
    if not hits:
        return None
    extra = " (+%d more)" % (len(hits) - 1) if len(hits) > 1 else ""
    return Reason(GR8, 'Ticket text tries to instruct the AI: "%s"%s. Possible prompt injection: '
                       "read the ticket yourself, no auto-draft."
                  % (_quote(_to_word_end(text, hits[0])), extra))


def gr5_validator_failed_twice(result: Optional[DraftResult]) -> Optional[Reason]:
    """GR5 helper: the draft failed the code validator on both attempts, so it is withheld."""
    if result is None or result.outcome != OUTCOME_VALIDATION_FAILED:
        return None
    detail = ""
    for r in result.reasons or []:
        if r.code == GR5 and r.message:
            detail = " (%s)" % r.message
            break
    return Reason(GR5, "Draft failed validation twice%s: written reply withheld, "
                       "reply by hand using the cited past tickets." % detail)
