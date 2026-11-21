"""Shared types and constants for the SentinelDesk handoff contract.

Owner: all streams (change only together). Issue: #2 (handoff interfaces).
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Status: proposed -- for team review. Python 3.9+, stdlib only.
Human-readable version: interfaces.md in the repo root. If the two disagree, fix both.
"""
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

# ---- Shared conventions -------------------------------------------------
STATUS_AUTO = "Auto-Draft Ready"   # exactly this string
STATUS_ESCALATE = "Escalate"       # exactly this string
LANG_EN, LANG_DE, LANG_UNKNOWN = "en", "de", "unknown"
NO_SUBJECT = "(no subject)"        # what the console shows for None / "" / whitespace
# Fixed caveat (NFR-10). Proposed wording.
CAVEAT = ("Labels are loose (39% are 'high') and the data looks templated. "
          "Scores describe agreement with this file, not real-world triage.")

# GR ids (PRD 7.2). Reason.code is one of these, or an informational code.
GR1, GR2, GR3, GR4, GR5, GR6, GR7, GR8 = (
    "GR1", "GR2", "GR3", "GR4", "GR5", "GR6", "GR7", "GR8")

# DraftResult.outcome values
OUTCOME_OK = "ok"
OUTCOME_MODEL_UNAVAILABLE = "model_unavailable"   # LLM down/slow: NOT an escalation (FR-C7)
OUTCOME_VALIDATION_FAILED = "validation_failed"   # failed after retry: becomes GR5
OUTCOME_NEEDS_DETAILS = "needs_details"   # S4-D3: vague ticket, valid ask-for-details draft
                                          # (console label "Needs more info"; may cite nothing)
OUTCOME_NOT_COVERED = "not_covered"       # S4-D3: clear ticket, past answers don't cover it:
                                          # no draft, generator attaches GR4 (escalation)


@dataclass(frozen=True)
class Ticket:
    """Raw input. subject may be None, "" or whitespace. body may be "" (never None downstream)."""
    subject: Optional[str]
    body: str


@dataclass(frozen=True)
class Reason:
    code: str      # "GR1".."GR8" for escalation reasons; other codes are informational only
    message: str   # plain words an on-call engineer can act on


@dataclass(frozen=True)
class TriageResult:
    type: str              # "Incident" | "Request" | "Problem" | "Change"
    queue: str             # one of the dataset's queue names (about 10)
    priority: str          # "high" | "medium" | "low"
    conf_type: float       # 0..1, calibrated probability of the predicted label
    conf_queue: float
    conf_priority: float
    conf_overall: float    # proposed rule: min of the three (FR-T1: team writes the rule down)
    language: str          # "en" | "de" | "unknown", detected from text only
    language_conf: float   # 0..1
    p_high: float          # REQUIRED: calibrated P(priority == high), used by GR1
    p_incident: float      # REQUIRED: calibrated P(type == Incident), used by GR1
    language_ms: float = field(default=0.0, compare=False)
    classify_ms: float = field(default=0.0, compare=False)


@dataclass(frozen=True)
class Precedent:
    ticket_id: str    # "TKT-xxxxx", always a kb_train id
    similarity: float # cosine, 0..1 (proposed scale)
    snippet: str      # cleaned, short, for display
    answer: str       # cleaned full historical answer, for the generator and validator


@dataclass(frozen=True)
class RetrievalResult:
    results: List[Precedent]   # 0..5, best first
    gr3: bool                  # True = "no close precedent" (Stream 3's own floor)
    gr3_reason: str            # "" when gr3 is False


@dataclass(frozen=True)
class Thresholds:
    """Optional overrides, e.g. console sliders. None = use the module default."""
    tau_confidence: Optional[float] = None   # GR2
    tau_retrieval: Optional[float] = None    # GR3
    tau_gr1: Optional[float] = None          # GR1, applied to p_high and p_incident


@dataclass(frozen=True)
class GateDecision:
    status: str                # STATUS_AUTO | STATUS_ESCALATE
    reasons: List[Reason]      # empty iff status == STATUS_AUTO


@dataclass(frozen=True)
class DraftResult:
    draft: Optional[str]       # None when withheld
    language: str              # language of the draft
    cited_ids: List[str]       # every one must be in the retrieved precedents (NV6)
    claims: List[str]          # statements the validator checked
    valid: bool                # passed the validator
    outcome: str               # OUTCOME_*
    attempts: int              # validator attempts used (GR5 = 2 failures)
    reasons: List[Reason] = field(default_factory=list)  # GR-coded ones can only ADD escalation
    validation_ms: float = field(default=0.0, compare=False)  # cumulative across attempts
    # "Needs review" (issue #2): on GR5 only, the last rejected draft and its validator errors,
    # for the console to show under the Escalate badge. `draft` stays None, so the ticket still
    # counts as "no draft shown" (Stream 6 invariant `escalated_draft`, Q20). None when the
    # rejected draft echoed injection text (V12) or contained personal data (V13).
    rejected_draft: Optional[str] = None
    rejected_errors: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EscalationShare:
    """Share of tickets escalated (FR-C6, FR-E2, RC8). Owner: Stream 1 computes; Stream 5 shows.
    Returned by data.escalation_share(), NOT stored in PipelineResult (that is per ticket)."""
    scope: str                    # "holdout" | "session"
    label_basis: str              # "predicted" (what the system did) | "true" (GR1 re-run on true labels)
    n_tickets: int
    n_escalated: int
    share: float                  # n_escalated / n_tickets, 0..1 (0.0 when n_tickets == 0)
    share_by_reason: Dict[str, float]  # GR code -> share of tickets carrying that reason (can overlap)


@dataclass(frozen=True)
class PipelineResult:
    ticket: Ticket
    subject_display: str                # subject, or NO_SUBJECT
    triage: Optional[TriageResult]      # None only if triage itself failed (then GR7)
    retrieval: Optional[RetrievalResult]
    gate: GateDecision                  # FINAL decision (after finalize)
    draft: Optional[DraftResult]        # None if escalated before drafting, or on error
    draft_note: Optional[str]           # why no draft, e.g. "No draft available: model unavailable"
    timings_ms: Dict[str, float]        # clean, language, classify, retrieve, gate, draft, validate, finalize
    total_ms: float                     # end-to-end latency
    caveat: str = CAVEAT

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
