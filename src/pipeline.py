"""STUB pipeline module. Owner: Stream 5 (Console, Integration & Demo). Issue: #25. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
The one orchestrator. Calls the other streams' functions in the agreed order, times each step,
and never raises: any exception becomes an Escalate with GR7 (never an auto-draft).
"""
import dataclasses
import time
from typing import Optional

from . import data, generator, gate as gate_mod, retriever, triage as triage_mod
from .interfaces import (GR5, GR7, NO_SUBJECT, STATUS_AUTO, STATUS_ESCALATE, GateDecision,
                         PipelineResult, Reason, Thresholds, Ticket)


class TriagePipeline:
    def run(self, subject: Optional[str], body: Optional[str],
            thresholds: Optional[Thresholds] = None,
            language_override: Optional[str] = None) -> PipelineResult:
        """Full path. Order: clean -> triage (incl. language) -> retrieve -> detectors -> gate ->
        draft (only if Auto-Draft Ready) -> finalize. Safe for any subject/body input."""
        t0 = time.perf_counter()
        timings = {name: 0.0 for name in (
            "clean", "language", "classify", "retrieve", "gate", "draft", "validate", "finalize")}
        # pandas reads empty cells as float NaN: anything that is not a str counts as empty.
        ticket = Ticket(subject=subject if isinstance(subject, str) else None,
                        body=body if isinstance(body, str) else "")
        subject_display = NO_SUBJECT
        tri = ret = drf = decision = None
        note = None
        try:
            t = time.perf_counter()
            subj_clean = data.clean(subject)
            subject_display = subj_clean if subj_clean else NO_SUBJECT
            text = data.ticket_text(subject, body)
            timings["clean"] = (time.perf_counter() - t) * 1000

            t = time.perf_counter()
            tri = triage_mod.triage(subject, body)
            triage_ms = (time.perf_counter() - t) * 1000
            timings["language"] = min(triage_ms, tri.language_ms)
            timings["classify"] = max(0.0, triage_ms - timings["language"])
            lang = language_override or tri.language

            t = time.perf_counter()
            ret = retriever.retrieve(text, k=5)
            timings["retrieve"] = (time.perf_counter() - t) * 1000

            t = time.perf_counter()
            extra = [r for r in (generator.gr4_unsupported_ask(text, ret.results),
                                 generator.gr8_injection(text)) if r]
            decision = gate_mod.gate(ticket, tri, ret, extra, thresholds)
            timings["gate"] = (time.perf_counter() - t) * 1000

            if decision.status == STATUS_AUTO:
                t = time.perf_counter()
                drf = generator.draft(ticket, ret.results, lang)
                draft_and_validate_ms = (time.perf_counter() - t) * 1000
                timings["validate"] = min(draft_and_validate_ms, drf.validation_ms)
                timings["draft"] = max(0.0, draft_and_validate_ms - timings["validate"])
            else:
                note = "Draft withheld: escalated before drafting"

            t = time.perf_counter()
            final = gate_mod.finalize(decision, drf, ret, thresholds)
            timings["finalize"] = (time.perf_counter() - t) * 1000
            gr5 = [r for r in final.reasons if r.code == GR5]
            if drf is not None and gr5:  # rejected text must never reach the console
                drf = dataclasses.replace(drf, draft=None)
                note = "Draft withheld: " + gr5[0].message
            elif drf is not None and drf.draft is None:
                note = "No draft available: " + drf.outcome.replace("_", " ")
        except Exception as exc:  # GR7: any unhandled error escalates, never auto-drafts
            kept = list(decision.reasons) if decision is not None else []
            final = GateDecision(STATUS_ESCALATE, kept + [
                Reason(GR7, "System error (%s): escalate" % type(exc).__name__)])
            drf = None
            note = "No draft available: system error"
        return PipelineResult(ticket=ticket, subject_display=subject_display, triage=tri,
                              retrieval=ret, gate=final, draft=drf, draft_note=note,
                              timings_ms=timings, total_ms=(time.perf_counter() - t0) * 1000)


def run(subject: Optional[str], body: Optional[str], **kwargs) -> PipelineResult:
    """Convenience wrapper around TriagePipeline().run()."""
    return TriagePipeline().run(subject, body, **kwargs)
