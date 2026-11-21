# generator

- **Last reviewed:** 2026-11-21
- **Owner:** S4 (Generation & Validation) (person not yet named; stream owner per interfaces.md)
- **Keywords:** generator, draft, LLM, Gemini, citation, validator, GR4, GR8, injection, unsupported ask, DraftResult

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Writes a grounded draft reply from precedents, validates it, and provides two pre-draft detectors. Not for the escalate decision. Source: `src/generator.py`.

## Interfaces

- `gr4_unsupported_ask(text, precedents) -> Optional[Reason]`: refund, SLA, legal and similar asks. STUB uses a regex.
- `gr8_injection(text) -> Optional[Reason]`: prompt-injection patterns. STUB uses a regex.
- `draft(ticket, precedents, language) -> DraftResult`: validates, retries once. Outcomes: ok, model_unavailable, validation_failed (attempts=2).

## Connects to

- Uses: interfaces (types); an LLM in the real version (a PLAN proposal only)
- Used by: pipeline (calls detectors and draft); gate.finalize (reads outcome)

## Gotchas

- Every cited `[TKT-xxxxx]` must be among the retrieved precedents for this ticket (NV6).
- The validator rejects and never silently edits (FR-V1).
- LLM outage returns `model_unavailable`, `draft=None`, and never raises. Not an escalation.
- GR5 is derived by `finalize` from `outcome` and `attempts`; there is no `gr5` detector function.
- Detectors run before the gate and are passed in as `extra_reasons`.
- PII masking is internal to S4, not an interface.
- STUB bodies are placeholders.

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
