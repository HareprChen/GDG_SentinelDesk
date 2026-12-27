# pipeline

- **Last reviewed:** 2026-11-21
- **Owner:** S5 (Console, Integration & Demo) (person not yet named; stream owner per interfaces.md)
- **Keywords:** pipeline, TriagePipeline, run, orchestrator, console, PipelineResult, timings, GR7, caveat, latency

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

The one orchestrator: calls every stream in the agreed order, times each step and never raises. Not for model logic. Source: `src/pipeline.py`.

## Interfaces

- `TriagePipeline().run(subject, body, thresholds=None, language_override=None) -> PipelineResult`, plus module-level `run(subject, body, **kwargs)`.
- Order: ticket_text, triage, retrieve, detectors, gate, draft (only if Auto-Draft Ready), finalize(decision, draft, retrieval, thresholds); on GR5 the draft text is dropped and `draft_note` set.
- `PipelineResult.to_dict()` and `timings_ms` keys: clean, triage, retrieve, gate, draft, finalize.

## Connects to

- Uses: data, triage, retriever, generator, gate, interfaces
- Used by: console (S5), eval script

## Gotchas

- Any exception becomes Escalate with GR7 (reasons already collected are kept, GR7 appended); never an auto-draft. `run` never raises, including for NaN subject or body.
- Escalated tickets get no draft (open question, interfaces.md item 11).
- `draft_note` explains a missing draft (outage vs escalated vs system error).
- If a stream changes a signature, this wiring breaks first; keep names exact.
- Console shows `(no subject)` for a blank subject, but the `Escalate` value stays unchanged.

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
