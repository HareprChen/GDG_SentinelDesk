# triage

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate) (person not yet named; stream owner per interfaces.md)
- **Keywords:** triage, classify, type, queue, priority, confidence, language, detect_language, TriageResult

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Predicts type, queue and priority with confidences, and detects language from text. Not for the escalate decision (that is gate). Source: `src/triage.py`.

## Interfaces

- `triage(subject, body) -> TriageResult`: uses the trained classifier (`src/classifier.py`, #8) when `artifacts/triage_model.joblib` exists; otherwise the STUB `_stub_triage` (fixed fake values; body with 'outage' or 'ausfall' gives high + Incident). A model file that fails to load raises, so the pipeline escalates with GR7.
- `detect_language(text) -> Tuple[str, float]`: REAL (#10). Primary: lingua-language-detector 2.2.0 (team-approved, pinned in `requirements.txt`), limited to en/de; top confidence below `LINGUA_CONF_FLOOR` (0.75, PLACEHOLDER) gives `unknown`. Fallback: a word list (words found only in English or only in German, plus umlauts as a capped hint; `LANG_CONF_FLOOR` 0.5 and `MIN_LANG_EVIDENCE` 3, PLACEHOLDERS), used when lingua is not installed or errors at run time. `LANG_BACKEND` says which is live. Never raises (None, NaN, empty, no letters).
- `conf_overall` proposed as min of the three confidences (FR-T1: team must write the rule down).

## Connects to

- Uses: classifier (saved model); data (`clean`, `ticket_text`); interfaces (`TriageResult`); lingua-language-detector (optional)
- Used by: pipeline, gate (consumes result), generator (language)

## Gotchas

- Language is detected from subject and body only, never the dataset `language` column (FR-T2). Tested by signature and by an English ticket with a German subject word (S20).
- `unknown` is honest, not an error: the generator writes English for `unknown`, and the operator can pick via `language_override` (FR-G4).
- The two word lists must not share a word (test enforces it). Words used in both languages (problem, system, team, support, login, update, error, was, also) are left out on purpose.
- Short tickets made only of product names ("VPN", "Login error") give `unknown`.
- lingua is optional at run time on purpose: without it everything still works on the word list (tests run both ways; lingua-only tests skip). The wheel is about 170 MB; install it before the demo, not on venue Wi-Fi.
- lingua gets single words the word list cannot ("Rechnung", "Invoice"); ambiguous tickets ("VPN Problem", "Reset password") score 0.6-0.7 and stay `unknown`.
- Subject None, empty or whitespace must not crash.
- Probabilities `p_high`, `p_incident` are required floats; GR1 runs on them.
- STUB values are fake and constant; nothing here is a real model.
- May raise on a real model error; only pipeline catches (GR7).

## Review flags

- [REVIEW NEEDED] G5 not measured yet: needs 50 hand-labelled bodies and the per-language draft check (#10 box 2) after #3 and Stream 4. Tune `LINGUA_CONF_FLOOR`, `LANG_CONF_FLOOR` and `MIN_LANG_EVIDENCE` on kb_train only; Stream 6's anchor suite (#43) will also check the language per ticket.
- [REVIEW NEEDED] classifier code is real (#8) but not trained until #3; triage() uses the STUB until the model file exists; language detection is real; re-check when the real module lands and the team agrees the interface.
