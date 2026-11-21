"""STUB gate module. Owner: Stream 2 (Triage & Gate). Issues: #12. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Pure functions, no I/O. Two steps: gate() before drafting, finalize() after. finalize() can only
ADD reasons (NV8, FR-E3). Stream 2 owns thresholds; values below are PLACEHOLDERS from PLAN.md,
not tuned (FR-E5: tune on kb_train CV only).
"""
from typing import Iterable, Optional

from .data import clean
from .interfaces import (GR1, GR2, GR3, GR4, GR5, GR6, OUTCOME_MODEL_UNAVAILABLE,
                         OUTCOME_NEEDS_DETAILS, OUTCOME_NOT_COVERED, OUTCOME_OK,
                         OUTCOME_VALIDATION_FAILED, STATUS_AUTO, STATUS_ESCALATE, DraftResult,
                         GateDecision, Reason, RetrievalResult, Thresholds, Ticket, TriageResult)

CONF_FLOOR = 0.45       # PLACEHOLDER (PLAN R2). GR2.
RETRIEVAL_FLOOR = 0.35  # PLACEHOLDER (PLAN R3). GR3.
MIN_BODY_CHARS = 10     # PLACEHOLDER. GR6.
GR1_FLOOR = 0.5         # PLACEHOLDER, NOT TUNED. To be set by kb_train cross-validation (FR-E5).
_OUTCOMES = (OUTCOME_OK, OUTCOME_MODEL_UNAVAILABLE, OUTCOME_VALIDATION_FAILED,
             OUTCOME_NEEDS_DETAILS, OUTCOME_NOT_COVERED)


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
    tau_1 = GR1_FLOOR if th.tau_gr1 is None else th.tau_gr1
    reasons = []
    # GR1 (mandatory, brief) on probabilities. AND of the two floors is a proposal; a product
    # p_high * p_incident is the open alternative (interfaces.md). Team choice.
    if triage.p_high >= tau_1 and triage.p_incident >= tau_1:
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


def finalize(decision: GateDecision, draft: Optional[DraftResult],
             retrieval: Optional[RetrievalResult] = None,
             thresholds: Optional[Thresholds] = None) -> GateDecision:
    """Post-draft step. Returns a decision whose reasons are a superset of decision.reasons and
    whose status is never softer (NV8). Fails closed: adds GR5 if the draft is not provably
    good, i.e. outcome validation_failed; outcome not a known OUTCOME_*; outcome ok but
    draft.valid is False or draft.draft is None; or outcome ok and a cited id was not retrieved
    (NV6), or cites no ticket, or cites one whose similarity is below the GR3 floor (G3c); (no retrieval given means nothing can be verified, so any citation fails). Also keeps
    any GR-coded reason the generator attached. A model outage (outcome 'model_unavailable')
    adds nothing (FR-C7). Stream 4 decision S4-D3: 'needs_details' gets the same checks as 'ok'
    except that citing no ticket is allowed (any id it does cite is still checked);
    'not_covered' always escalates (GR4, added here if the generator did not attach one)."""
    reasons = list(decision.reasons)
    have = {r.code for r in reasons}
    if draft is not None:
        th = thresholds or Thresholds()
        tau_r = RETRIEVAL_FLOOR if th.tau_retrieval is None else th.tau_retrieval
        sims = {p.ticket_id: p.similarity for p in retrieval.results} if retrieval else {}
        retrieved = set(sims)
        msg = None
        if draft.outcome == OUTCOME_VALIDATION_FAILED:
            msg = "Draft failed validation twice: written reply withheld"
        elif draft.outcome not in _OUTCOMES:
            msg = "Unknown draft outcome: written reply withheld"
        elif draft.outcome == OUTCOME_NOT_COVERED:
            if not any(r.code.startswith("GR") for r in draft.reasons) and GR4 not in have:
                reasons.append(Reason(GR4, "Past answers don't cover this request: human needed"))
                have.add(GR4)
        elif draft.outcome in (OUTCOME_OK, OUTCOME_NEEDS_DETAILS):
            if not draft.valid or draft.draft is None:
                msg = "Draft not validated: written reply withheld"
            elif not draft.cited_ids and draft.outcome == OUTCOME_OK:
                msg = "Draft cites no ticket: written reply withheld"
            elif not set(draft.cited_ids) <= retrieved:
                msg = "Draft cites a ticket that was not retrieved: written reply withheld"
            elif any(sims[c] < tau_r for c in draft.cited_ids):
                msg = "Draft cites a ticket below the retrieval floor: written reply withheld"
        if msg and GR5 not in have:
            reasons.append(Reason(GR5, msg))
            have.add(GR5)
        for r in draft.reasons:
            if r.code.startswith("GR") and r.code not in have:
                reasons.append(r)
                have.add(r.code)
    return _decision(reasons)
