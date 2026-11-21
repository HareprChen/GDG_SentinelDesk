"""Pure helpers for the Streamlit console."""

from typing import Optional

from .interfaces import NO_SUBJECT, PipelineResult


def display_subject(subject: Optional[str]) -> str:
    """Return the subject label shown to console users."""
    if not isinstance(subject, str) or not subject.strip():
        return NO_SUBJECT
    return subject.strip()


def ticket_summary(result: PipelineResult) -> dict:
    """Build a stable view model containing all per-ticket console fields."""
    triage = result.triage
    retrieval = result.retrieval
    draft = result.draft
    return {
        "subject": result.subject_display,
        "status": result.gate.status,
        "reasons": [
            {"code": reason.code, "message": reason.message}
            for reason in result.gate.reasons
        ],
        "draft": draft.draft if draft else None,
        "cited_ids": draft.cited_ids if draft else [],
        "draft_note": result.draft_note,
        "type": triage.type if triage else None,
        "queue": triage.queue if triage else None,
        "priority": triage.priority if triage else None,
        "confidence": {
            "type": triage.conf_type,
            "queue": triage.conf_queue,
            "priority": triage.conf_priority,
            "overall": triage.conf_overall,
        } if triage else {},
        "language": triage.language if triage else None,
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
