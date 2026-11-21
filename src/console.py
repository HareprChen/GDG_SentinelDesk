"""Pure helpers for the Streamlit console."""

from typing import Optional

from .interfaces import NO_SUBJECT, PipelineResult


def display_subject(subject: Optional[str]) -> str:
    """Return the subject label shown to console users."""
    if not isinstance(subject, str) or not subject.strip():
        return NO_SUBJECT
    return subject.strip()


def ticket_summary(result: PipelineResult) -> dict:
    """Build a small, stable view model for console rendering."""
    triage = result.triage
    return {
        "subject": result.subject_display,
        "status": result.gate.status,
        "reasons": [reason.message for reason in result.gate.reasons],
        "draft": result.draft.draft if result.draft else None,
        "draft_note": result.draft_note,
        "type": triage.type if triage else None,
        "queue": triage.queue if triage else None,
        "priority": triage.priority if triage else None,
        "language": triage.language if triage else None,
        "caveat": result.caveat,
    }
