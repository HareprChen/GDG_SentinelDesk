# triage

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate) (person not yet named; stream owner per interfaces.md)
- **Keywords:** triage, classify, type, queue, priority, confidence, language, detect_language, TriageResult

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Predicts type, queue and priority with confidences, and detects language from text. Not for the escalate decision (that is gate). Source: `src/triage.py`.

## Interfaces

- `triage(subject, body) -> TriageResult`: STUB returns fixed fake values. Demo hook: body with 'outage' or 'ausfall' gives high + Incident so GR1 fires.
- `detect_language(text) -> Tuple[str, float]`: code in en, de, unknown. STUB uses German word hints.
- `conf_overall` proposed as min of the three confidences (FR-T1: team must write the rule down).

## Connects to

- Uses: data (`ticket_text`); interfaces (`TriageResult`)
- Used by: pipeline, gate (consumes result), generator (language)

## Gotchas

- Language is detected from subject and body only, never the dataset `language` column (FR-T2).
- Subject None, empty or whitespace must not crash.
- Probabilities `p_high`, `p_incident` are optional; GR1 should use them in the real version.
- STUB values are fake and constant; nothing here is a real model.
- May raise on a real model error; only pipeline catches (GR7).

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
