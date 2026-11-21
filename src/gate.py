"""STUB gate module. Owner: Stream 2 (Triage & Gate). Issues: #12. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Pure functions, no I/O. Two steps: gate() before drafting, finalize() after. finalize() can only
ADD reasons (NV8, FR-E3). Stream 2 owns thresholds; values below are PLACEHOLDERS from PLAN.md,
not tuned (FR-E5: tune on kb_train CV only).
"""
from typing import Iterable, Optional

from .data import clean
from .interfaces import (GR1, GR2, GR3, GR5, GR6, OUTCOME_VALIDATION_FAILED, STATUS_AUTO,
                         STATUS_ESCALATE, DraftResult, GateDecision, Reason, RetrievalResult,
                         Thresholds, Ticket, TriageResult)

CONF_FLOOR = 0.45       # PLACEHOLDER (PLAN R2). GR2.
RETRIEVAL_FLOOR = 0.35  # PLACEHOLDER (PLAN R3). GR3.
MIN_BODY_CHARS = 10     # PLACEHOLDER. GR6.


def _decision(reasons: list) -> GateDecision:
    return GateDecision(status=STATUS_ESCALATE if reasons else STATUS_AUTO, reasons=reasons)


def gate(ticket: Ticket, triage: TriageResult, retrieval: RetrievalResult,
         extra_reasons: Iterable[Reason] = (), thresholds: Optional[Thresholds] = None
         ) -> GateDecision:
    """Pre-draft decision. Fixed order GR1, GR2, GR3, GR6, then extra_reasons (GR4/GR8 detectors
    from Stream 4, passed in by the pipeline). Every Escalate has at least one reason."""
    th = thresholds or Thresholds()
    tau_c = CONF_FLOOR if th.tau_confidence is None else th.tau_confidence
    tau_r = RETRIEVAL_FLOOR if th.tau_retrieval is None else th.tau_retrieval
    reasons = []
    # GR1 (mandatory, brief). STUB uses predicted labels; real version uses probabilities.
    if triage.priority == "high" and triage.type == "Incident":
        reasons.append(Reason(GR1, "High-priority incident: page the on-call engineer"))
    if triage.conf_overall < tau_c:
        reasons.append(Reason(GR2, "Classifier uncertain: human review"))
    top = retrieval.results[0].similarity if retrieval.results else 0.0
    if retrieval.gr3 or top < tau_r:
        reasons.append(Reason(GR3, retrieval.gr3_reason or "No grounded precedent: not auto-drafting"))
    if len(clean(ticket.body)) < MIN_BODY_CHARS:
        reasons.append(Reason(GR6, "Body too thin to classify"))
    reasons.extend(extra_reasons)
    return _decision(reasons)


def finalize(decision: GateDecision, draft: Optional[DraftResult]) -> GateDecision:
    """Post-draft step. Returns a decision whose reasons are a superset of decision.reasons and
    whose status is never softer. May add: GR5 if the validator failed, plus any GR-coded reason
    the generator attached. A model outage (outcome 'model_unavailable') adds nothing (FR-C7)."""
    reasons = list(decision.reasons)
    have = {r.code for r in reasons}
    if draft is not None:
        if draft.outcome == OUTCOME_VALIDATION_FAILED and GR5 not in have:
            reasons.append(Reason(GR5, "Draft failed validation twice: written reply withheld"))
            have.add(GR5)
        for r in draft.reasons:
            if r.code.startswith("GR") and r.code not in have:
                reasons.append(r)
                have.add(r.code)
    if decision.status == STATUS_ESCALATE and not reasons:  # cannot happen; belt and braces
        reasons = list(decision.reasons)
    return _decision(reasons)
