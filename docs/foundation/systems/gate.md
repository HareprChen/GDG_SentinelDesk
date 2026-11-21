# gate

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate) (person not yet named; stream owner per interfaces.md)
- **Keywords:** gate, finalize, escalate, auto-draft, GR1, GR2, GR3, GR5, GR6, threshold, tau, reasons

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Pure functions that decide Auto-Draft Ready or Escalate, with reasons. Two steps: `gate()` before drafting, `finalize()` after. Not for producing detectors (S4) or model calls. Source: `src/gate.py`.

## Interfaces

- `gate(ticket, triage, retrieval, extra_reasons=(), thresholds=None) -> GateDecision`: fixed order GR1, GR2, GR3, GR6, then extra reasons (GR4, GR8).
- `finalize(decision, draft, retrieval=None, thresholds=None) -> GateDecision`: fails closed. Adds GR5 on validation_failed, an unknown outcome, outcome ok with `valid` False or no text, no citation, a cited id not in `retrieval`, or a cited id below the retrieval floor; plus any GR-coded draft reason.
- Constants `CONF_FLOOR=0.45`, `RETRIEVAL_FLOOR=0.35`, `MIN_BODY_CHARS=10`, `GR1_FLOOR=0.5`: PLACEHOLDERS. `MIN_PRECEDENTS=3` (GR3, FR-R1). `Thresholds.tau_gr1` overrides `GR1_FLOOR` but is capped at it: a slider can make GR1 stricter, never softer (NV8).

## Connects to

- Uses: data (`clean`); interfaces (types, GR codes)
- Used by: pipeline; consumes detector reasons from generator

## Gotchas

- GR1 (high priority AND Incident) is mandatory per the brief; do not remove or soften it. GR1 fires when `p_high >= tau_gr1` AND `p_incident >= tau_gr1` (AND vs product is an open team choice).
- `finalize` is add-only: reasons are a superset, status never softer (NV8, FR-E3). The LLM cannot change status.
- `model_unavailable` is NOT an escalation (FR-C7); `validation_failed` and any draft that is not provably valid and grounded give GR5.
- Thresholds are placeholders; tune on kb_train cross-validation only (FR-E5).
- Empty body gives GR6 and usually GR3.
- GR3 fires when Stream 3 sets `gr3`, or when fewer than `MIN_PRECEDENTS` (3) precedents clear the similarity floor (PRD GR3: "fewer than 3 usable precedents"). Before 2026-11-21 it only checked the top result; found by Stream 6's `gr3` invariant.
- Status strings are exactly `Auto-Draft Ready` and `Escalate`.
- Gate timing split differs from PLAN and first_prompt (interfaces.md item 1).

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
