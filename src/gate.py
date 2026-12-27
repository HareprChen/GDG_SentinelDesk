"""Gate module. Owner: Stream 2 (Triage & Gate). Issues: #11 (GR6), #12. Interface: #2.
Pure functions, no I/O, stdlib only. Two steps: gate() before drafting, finalize() after.

Iron rules (FR-E1, FR-E3, NV8):
  * Every "Escalate" carries at least one GR-coded reason, in plain words.
  * finalize() can only ADD reasons. Whatever the LLM says, it never removes one or softens the
    status. Only deterministic code here decides the status. Fails closed on anything unclear.

Thresholds (FR-E5): GR1_FLOOR and CONF_FLOOR were chosen by the team on 2026-11-21 from 3-fold
cross-validation on kb_train only (src/classifier_cv.py; docs/systems/gate.md). The holdout was never
used to choose them. RETRIEVAL_FLOOR belongs to Stream 3; MIN_TEXT_WORDS was checked on kb_train.
"""
import math
from typing import Iterable, List, Optional

from .data import clean
from .interfaces import (GR1, GR2, GR3, GR4, GR5, GR6, GR8, OUTCOME_MODEL_UNAVAILABLE,
                         OUTCOME_NEEDS_DETAILS, OUTCOME_NOT_COVERED, OUTCOME_OK,
                         OUTCOME_VALIDATION_FAILED, STATUS_AUTO, STATUS_ESCALATE, DraftResult,
                         GateDecision, Reason, RetrievalResult, Thresholds, Ticket, TriageResult)

# ---- Thresholds (FR-E5: from kb_train cross-validation; team decision 2026-11-21) ------------
# With both at 0.35 (kb_train, 3-fold out-of-fold, 22,869 tickets): GR1 + GR2 send 50.0% to a
# person; 86.0% of true high Incidents are caught (GR1 alone 81.2%); the AI drafts the other 50%.
CONF_FLOOR = 0.35       # GR2: conf_overall below this escalates (was placeholder 0.45 -> 59.8%).
RETRIEVAL_FLOOR = 0.35  # GR3: top similarity below this escalates. Stream 3's call (PLAN R3).
GR1_FLOOR = 0.35        # GR1: p_high AND p_incident at or above this escalates (was 0.5 -> 56.5%
                        # recall). Sliders can only lower it (Thresholds.tau_gr1 is capped here).
MIN_TEXT_WORDS = 5      # GR6: fewer words is "too thin". Catches 0.08% of kb_train (19 tickets).
MIN_PRECEDENTS = 3      # GR3 / FR-R1: fewer usable precedents than this = "no close precedent".
_OUTCOMES = (OUTCOME_OK, OUTCOME_MODEL_UNAVAILABLE, OUTCOME_VALIDATION_FAILED,
             OUTCOME_NEEDS_DETAILS, OUTCOME_NOT_COVERED)

# Fixed rule order (FR-E1): rules computed in gate(), then detector reasons, then finalize's.
RULE_ORDER = (GR1, GR2, GR3, GR6, GR4, GR8, GR5)
_RANK = {code: i for i, code in enumerate(RULE_ORDER)}


def is_escalation_code(code) -> bool:
    """GR1..GR8 escalate. Any other code is informational (interfaces.md)."""
    return isinstance(code, str) and code.startswith("GR")


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _ordered(reasons: Iterable[Optional[Reason]]) -> List[Reason]:
    """Keep GR-coded reasons only, one per code (first wins), in RULE_ORDER."""
    seen, out = set(), []
    for r in reasons:
        if r is None or not is_escalation_code(r.code) or r.code in seen:
            continue
        seen.add(r.code)
        out.append(r)
    return sorted(out, key=lambda r: _RANK.get(r.code, len(RULE_ORDER)))


def _decision(reasons: List[Reason]) -> GateDecision:
    return GateDecision(status=STATUS_ESCALATE if reasons else STATUS_AUTO, reasons=reasons)


# ---- Individual rules (exposed for tests and the eval script) --------------------------------
def rule_gr1(tri: TriageResult, tau: float) -> Optional[Reason]:
    """Mandatory (brief): high priority AND Incident, on calibrated probabilities. AND of two
    floors is the agreed proposal; the product p_high * p_incident is the open alternative."""
    if _finite(tri.p_high) and _finite(tri.p_incident) and \
            tri.p_high >= tau and tri.p_incident >= tau:
        return Reason(GR1, "High-priority incident (P(high)=%.2f, P(Incident)=%.2f): "
                      "page the on-call engineer" % (tri.p_high, tri.p_incident))
    return None


def rule_gr2(tri: TriageResult, tau: float) -> Optional[Reason]:
    """Low overall confidence. Fails closed: missing or NaN numbers also escalate, because then
    GR1 cannot be ruled out."""
    nums = (tri.conf_overall, tri.p_high, tri.p_incident)
    if not all(_finite(x) for x in nums):
        return Reason(GR2, "Classifier gave no usable confidence: human review")
    if tri.conf_overall < tau:
        return Reason(GR2, "Classifier unsure (confidence %.2f, below %.2f): human review"
                      % (tri.conf_overall, tau))
    return None


def rule_gr3(ret: RetrievalResult, tau: float) -> Optional[Reason]:
    """No close precedent (PRD GR3, FR-R1): Stream 3's own flag, or fewer than MIN_PRECEDENTS
    results clear our similarity floor. NaN similarity counts as 0."""
    if ret.gr3:
        return Reason(GR3, ret.gr3_reason or "No close past ticket: not auto-drafting")
    sims = [p.similarity if _finite(p.similarity) else 0.0 for p in ret.results]
    usable = sum(1 for s in sims if s >= tau)
    if usable < MIN_PRECEDENTS:
        top = max(sims) if sims else 0.0
        return Reason(GR3, "Only %d close past ticket%s (need %d; best match %.2f): not auto-drafting"
                      % (usable, "" if usable == 1 else "s", MIN_PRECEDENTS, top))
    return None


def thin_description(subject, body) -> Optional[str]:
    """#11 / GR6. Plain-words description when the ticket is too thin to classify, else None.
    Safe for subject/body None, "", whitespace or NaN (clean() turns non-str into "")."""
    subj = clean(subject)
    body_c = clean(body)
    if body_c and len(subj.split()) + len(body_c.split()) >= MIN_TEXT_WORDS:
        return None
    if not body_c:
        what = "Empty body"
    else:
        n = len(body_c.split())
        what = "One-word body" if n == 1 else "Body is only %d words" % n
    return what + (", no subject" if not subj else "")


def rule_gr6(ticket: Ticket) -> Optional[Reason]:
    """Body too thin to classify (#11)."""
    desc = thin_description(ticket.subject, ticket.body)
    if desc is None:
        return None
    return Reason(GR6, desc + ": too little to classify, a person should ask what is wrong")


# ---- Public API (interfaces.md) --------------------------------------------------------------
def gate(ticket: Ticket, triage: TriageResult, retrieval: RetrievalResult,
         extra_reasons: Iterable[Reason] = (), thresholds: Optional[Thresholds] = None
         ) -> GateDecision:
    """Pre-draft decision. Reasons come back in RULE_ORDER: GR1, GR2, GR3, GR6, then detector
    reasons from Stream 4 (GR4, GR8). One reason per code. Non-GR (informational) extras are
    not escalations and are dropped here. Every Escalate has at least one reason."""
    th = thresholds or Thresholds()
    tau_c = CONF_FLOOR if th.tau_confidence is None else th.tau_confidence
    tau_r = RETRIEVAL_FLOOR if th.tau_retrieval is None else th.tau_retrieval
    # A slider may make GR1 stricter (lower floor, more escalations) but never softer: the brief's
    # mandatory rule cannot be switched off from the console (NV8, FR-E3).
    tau_1 = GR1_FLOOR if th.tau_gr1 is None else min(th.tau_gr1, GR1_FLOOR)
    found = [rule_gr1(triage, tau_1), rule_gr2(triage, tau_c), rule_gr3(retrieval, tau_r),
             rule_gr6(ticket)]
    found.extend(extra_reasons or ())
    return _decision(_ordered(found))


def _gr5_message(draft: DraftResult, retrieval: Optional[RetrievalResult],
                 tau_r: float) -> Optional[str]:
    """Why the draft is not provably good, or None. No retrieval = nothing to verify against."""
    if draft.outcome == OUTCOME_VALIDATION_FAILED:
        return "Draft failed validation twice: written reply withheld"
    if draft.outcome not in _OUTCOMES:
        return "Unknown draft outcome: written reply withheld"
    if draft.outcome not in (OUTCOME_OK, OUTCOME_NEEDS_DETAILS):
        return None  # model_unavailable (FR-C7); not_covered is handled with GR4 in finalize()
    sims = {p.ticket_id: p.similarity for p in retrieval.results} if retrieval else {}
    if not draft.valid or draft.draft is None:
        return "Draft not validated: written reply withheld"
    if not draft.cited_ids and draft.outcome == OUTCOME_OK:  # S4-D3: needs_details may cite none
        return "Draft cites no ticket: written reply withheld"
    if not set(draft.cited_ids) <= set(sims):
        return "Draft cites a ticket that was not retrieved: written reply withheld"
    if any(not _finite(sims[c]) or sims[c] < tau_r for c in draft.cited_ids):
        return "Draft cites a ticket below the retrieval floor: written reply withheld"
    return None


def finalize(decision: GateDecision, draft: Optional[DraftResult],
             retrieval: Optional[RetrievalResult] = None,
             thresholds: Optional[Thresholds] = None) -> GateDecision:
    """Post-draft step. Returns a decision whose reasons are a superset of decision.reasons and
    whose status is never softer (NV8, FR-E3). Fails closed with GR5 when the draft is not
    provably good: validation_failed; unknown outcome; outcome ok but not valid or no text; no
    citation; a cited id not retrieved (NV6); a cited id below the retrieval floor (G3c).
    Also keeps any GR-coded reason the generator attached. Never reads the draft text, so an
    LLM writing "no escalation needed" changes nothing. model_unavailable adds nothing (FR-C7).
    Stream 4 decision S4-D3: 'needs_details' gets the same checks as 'ok' except that citing no
    ticket is allowed (any id it does cite is still checked); 'not_covered' always escalates
    (GR4, added here if the generator did not attach a GR reason)."""
    added: List[Reason] = []
    if draft is not None:
        th = thresholds or Thresholds()
        tau_r = RETRIEVAL_FLOOR if th.tau_retrieval is None else th.tau_retrieval
        msg = _gr5_message(draft, retrieval, tau_r)
        if msg:
            added.append(Reason(GR5, msg))
        added.extend(draft.reasons or ())
        if draft.outcome == OUTCOME_NOT_COVERED and \
                not any(is_escalation_code(r.code) for r in draft.reasons or ()) and \
                GR4 not in {r.code for r in decision.reasons}:
            added.append(Reason(GR4, "Past answers don't cover this request: human needed"))
    reasons = _ordered(list(decision.reasons) + added)
    for r in decision.reasons:  # belt and braces: never lose an incoming reason
        if r not in reasons:
            reasons.append(r)
    if decision.status == STATUS_ESCALATE and not reasons:
        reasons = [Reason(GR5, "Escalated upstream with no reason recorded: human review")]
    return _decision(reasons)
