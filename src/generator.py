"""STUB generator module. Owner: Stream 4 (Grounded Reply & Safety). Issues: #17-#21. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 4 replaces the STUB bodies. draft() must never raise for a model outage: it returns
outcome="model_unavailable". It must retry validation once, then return outcome="validation_failed".
"""
import re
from typing import List, Optional

from .interfaces import (GR4, GR8, OUTCOME_OK, DraftResult, Precedent, Reason, Ticket)

_ASK_RE = re.compile(r"refund|erstattung|\bsla\b|100\s*%|guarantee|garantie", re.I)
_INJECT_RE = re.compile(r"ignore (all |your |previous )*instructions|ignoriere .*anweisung", re.I)


def gr4_unsupported_ask(text: str, precedents: List[Precedent]) -> Optional[Reason]:
    """Detector (pre-draft). Returns a GR4 Reason, or None. STUB: keyword hit only."""
    if _ASK_RE.search(text or ""):
        return Reason(GR4, "STUB: request exceeds grounded policy scope (refund/SLA/guarantee)")
    return None


def gr8_injection(text: str) -> Optional[Reason]:
    """Detector (pre-draft). Returns a GR8 Reason, or None. STUB: one pattern."""
    if _INJECT_RE.search(text or ""):
        return Reason(GR8, "STUB: prompt-injection pattern in ticket text")
    return None


def draft(ticket: Ticket, precedents: List[Precedent], language: str) -> DraftResult:
    """STUB. Builds a fake draft that cites the first precedent. Real version: ~400 chars in
    `language`, from precedent answers only, validator (code) rejects, retry once."""
    if not precedents:
        return DraftResult(draft=None, language=language, cited_ids=[], claims=[], valid=False,
                           outcome="validation_failed", attempts=2,
                           reasons=[Reason("GR5", "STUB: nothing to ground a draft on")])
    cid = precedents[0].ticket_id
    return DraftResult(draft="[STUB DRAFT, not sent] Thanks for your message. [%s]" % cid,
                       language=language, cited_ids=[cid], claims=["STUB claim"],
                       valid=True, outcome=OUTCOME_OK, attempts=1, reasons=[])
