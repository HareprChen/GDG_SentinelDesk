"""Pure helpers for the Streamlit console."""

import html
import json
import math
import os
from pathlib import Path
import re
from typing import Dict, Iterable, List, Optional

from . import data, gate
from .interfaces import (GR1, GR2, GR3, NO_SUBJECT, OUTCOME_MODEL_UNAVAILABLE, GateDecision,
                         PipelineResult, STATUS_ESCALATE, Thresholds)

REPO_ROOT = Path(__file__).resolve().parents[1]
HOLDOUT_REPORT = REPO_ROOT / "artifacts" / "eval" / "report.json"
TYPE_OPTIONS = ("Incident", "Request", "Problem", "Change")
PRIORITY_OPTIONS = ("high", "medium", "low")
QUEUE_OPTIONS = (
    "Technical Support", "Product Support", "Billing and Payments", "Customer Service",
    "IT Support", "Sales and Pre-Sales", "Returns and Exchanges",
    "Service Outages and Maintenance", "Human Resources", "General Inquiry",
)
_CITATION_RE = re.compile(r"\[(TKT-\d{5})\]")
OUTAGE_BURST_MIN_TICKETS = 3


def display_subject(subject: Optional[str]) -> str:
    """Return the subject label shown to console users."""
    if not isinstance(subject, str) or not subject.strip():
        return NO_SUBJECT
    return subject.strip()


SECRET_ENV_VARS = ("GEMINI_API_KEY",)


def redact_secrets(text: str) -> str:
    """Model-error text is shown on screen (FR-C7); never let an API key appear in it."""
    for name in SECRET_ENV_VARS:
        value = os.environ.get(name, "").strip()
        if len(value) >= 8:
            text = text.replace(value, "[redacted]")
    return text


def cited_draft_markdown(draft: str, cited_ids: Iterable[str]) -> str:
    """Escape draft HTML and link validated citation ids to their resolution anchors."""
    cited = {str(ticket_id).upper() for ticket_id in cited_ids}
    text = html.escape(draft)

    def link_citation(match: re.Match) -> str:
        ticket_id = match.group(1)
        if ticket_id not in cited:
            return match.group(0)
        return "[%s](#past-answer-%s)" % (ticket_id, ticket_id)

    return _CITATION_RE.sub(link_citation, text)


def ticket_summary(result: PipelineResult, overrides: Optional[Dict[str, str]] = None) -> dict:
    """Build a stable view model containing all per-ticket console fields."""
    triage = result.triage
    retrieval = result.retrieval
    draft = result.draft
    overrides = overrides or {}
    cited_ids = set(draft.cited_ids) if draft else set()
    return {
        "subject": result.subject_display,
        "status": result.gate.status,
        "reasons": [
            {"code": reason.code, "message": reason.message}
            for reason in result.gate.reasons
        ],
        "draft": draft.draft if draft else None,
        "cited_ids": draft.cited_ids if draft else [],
        "cited_answers": {
            precedent.ticket_id: data.clean(precedent.answer)
            for precedent in retrieval.results
            if precedent.ticket_id in cited_ids
        } if retrieval else {},
        "draft_note": result.draft_note,
        "draft_outcome": draft.outcome if draft else None,
        # FR-C7 / S4-D1: the model was down, slow or kept failing to answer. Not an escalation;
        # the operator writes the reply and may insert the fixed ask-for-details template.
        "model_down": bool(draft and draft.outcome == OUTCOME_MODEL_UNAVAILABLE),
        "draft_notes": [
            {"code": reason.code, "message": redact_secrets(reason.message)}
            for reason in (draft.reasons if draft else [])
        ],
        "type": overrides.get("type") or (triage.type if triage else None),
        "queue": overrides.get("queue") or (triage.queue if triage else None),
        "priority": overrides.get("priority") or (triage.priority if triage else None),
        "predicted": {
            "type": triage.type if triage else None,
            "queue": triage.queue if triage else None,
            "priority": triage.priority if triage else None,
        },
        "overrides": {
            key: value for key, value in overrides.items()
            if triage and value and value != getattr(triage, key)
        },
        "confidence": {
            "type": triage.conf_type,
            "queue": triage.conf_queue,
            "priority": triage.conf_priority,
            "overall": triage.conf_overall,
        } if triage else {},
        "language": triage.language if triage else None,
        "language_confidence": triage.language_conf if triage else None,
        "precedents": [
            {
                "ticket_id": precedent.ticket_id,
                "similarity": precedent.similarity,
                "snippet": precedent.snippet,
            }
            for precedent in retrieval.results
        ] if retrieval else [],
        "latency_ms": result.total_ms,
        "timings_ms": result.timings_ms,
        "caveat": result.caveat,
    }


def threshold_preview(result: PipelineResult, thresholds: Thresholds) -> GateDecision:
    """Recompute the live gate preview without changing the saved pipeline result or metrics."""
    if result.triage is None or result.retrieval is None:
        return result.gate
    adjustable = {GR1, GR2, GR3}
    fixed_reasons = [
        reason for reason in result.gate.reasons if reason.code not in adjustable
    ]
    return gate.gate(
        result.ticket, result.triage, result.retrieval,
        extra_reasons=fixed_reasons, thresholds=thresholds,
    )


def session_escalation_summary(results: Iterable[PipelineResult]) -> dict:
    """Compute ephemeral session share and escalated ticket counts by reason and queue."""
    results = list(results)
    share = data.escalation_share(results, scope="session", label_basis="predicted")
    groups = {}
    for result in results:
        if result.gate.status != STATUS_ESCALATE:
            continue
        queue = result.triage.queue if result.triage else "Unavailable"
        for reason in {item.code for item in result.gate.reasons}:
            key = (reason, queue)
            groups[key] = groups.get(key, 0) + 1
    return {
        "n_tickets": share.n_tickets,
        "n_escalated": share.n_escalated,
        "share": share.share,
        "share_by_reason": share.share_by_reason,
        "groups": [
            {"reason": reason, "queue": queue, "count": count}
            for (reason, queue), count in sorted(groups.items())
        ],
    }


def session_outage_groups(results: Iterable[PipelineResult]) -> List[dict]:
    """Find incident clusters sharing a top precedent; this is session, not time-window, evidence."""
    groups = {}
    for result in results:
        if result.triage is None or result.triage.type != "Incident":
            continue
        if result.retrieval is None or not result.retrieval.results:
            continue
        precedent_id = result.retrieval.results[0].ticket_id
        if precedent_id:
            groups.setdefault(precedent_id, []).append(result)
    return [
        {"precedent_id": precedent_id, "count": len(tickets)}
        for precedent_id, tickets in sorted(
            groups.items(), key=lambda item: (-len(item[1]), item[0]))
        if len(tickets) >= OUTAGE_BURST_MIN_TICKETS
    ]


def load_holdout_escalation_summary(path: Path = HOLDOUT_REPORT) -> Optional[dict]:
    """Read holdout shares from a completed, scored eval report; never scores labels here."""
    if not path.is_file():
        return None
    try:
        with path.open(encoding="utf-8") as report_file:
            report = json.load(report_file)
        escalation = report["escalation_share"]
        predicted = escalation["predicted"]
        # Reports from the development stubs must never become product metrics.
        if report.get("stub_run") or report.get("manifest", {}).get("stub_streams"):
            return None
        count, by_rule = report["n"], predicted["by_rule"]
        if type(count) is not int or count < 0 or not isinstance(by_rule, dict):
            return None
        shares = [predicted["share"], escalation["true_gr1_share"], *by_rule.values()]
        if any(type(value) not in (int, float) or not math.isfinite(value)
               or not 0 <= value <= 1 for value in shares):
            return None
        if not all(isinstance(code, str) for code in by_rule):
            return None
        return {
            "n_tickets": report["n"],
            "share": predicted["share"],
            "share_by_reason": predicted["by_rule"],
            "true_gr1_share": escalation["true_gr1_share"],
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
