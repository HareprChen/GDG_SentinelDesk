# triage

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate) (person not yet named; stream owner per interfaces.md)
- **Keywords:** triage, classify, type, queue, priority, confidence, language, detect_language, TriageResult

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Predicts type, queue and priority with confidences, and detects language from text. Not for the escalate decision (that is gate). Source: `src/triage.py`.

## Interfaces

- `triage(subject, body) -> TriageResult`: STUB returns fixed fake values. Demo hook: body with 'outage' or 'ausfall' gives high + Incident so GR1 fires.
- `detect_language(text) -> Tuple[str, float]`: REAL (#10). Word-list detector, stdlib only: counts words found only in English or only in German (plus umlauts/ß as a capped hint). Returns `unknown` when there is no evidence, a tie, or confidence below `LANG_CONF_FLOOR` (0.5, PLACEHOLDER). Confidence = share of the winning language x min(1, hits / `MIN_LANG_EVIDENCE`=3, PLACEHOLDER). Never raises (None, NaN, empty).
- `conf_overall` proposed as min of the three confidences (FR-T1: team must write the rule down).

## Connects to

- Uses: data (`ticket_text`); interfaces (`TriageResult`)
- Used by: pipeline, gate (consumes result), generator (language)

## Gotchas

- Language is detected from subject and body only, never the dataset `language` column (FR-T2). Tested by signature and by an English ticket with a German subject word (S20).
- `unknown` is honest, not an error: the generator writes English for `unknown`, and the operator can pick via `language_override` (FR-G4).
- The two word lists must not share a word (test enforces it). Words used in both languages (problem, system, team, support, login, update, error, was, also) are left out on purpose.
- Short tickets made only of product names ("VPN", "Login error") give `unknown`.
- lingua-py (PRD ST6) is the proposed upgrade, pending team OK. A Python 3.14 Windows wheel exists (2.2.0, about 170 MB). Keep the word list as the fallback.
- Subject None, empty or whitespace must not crash.
- Probabilities `p_high`, `p_incident` are required floats; GR1 runs on them.
- STUB values are fake and constant; nothing here is a real model.
- May raise on a real model error; only pipeline catches (GR7).

## Review flags

- [REVIEW NEEDED] G5 not measured yet: needs 50 hand-labelled bodies and the per-language draft check (#10 box 2) after #3 and Stream 4. Tune `LANG_CONF_FLOOR` and `MIN_LANG_EVIDENCE` on kb_train only.
- [REVIEW NEEDED] triage() classifier is still a STUB (#8, #9); language detection is real; re-check when the real module lands and the team agrees the interface.
