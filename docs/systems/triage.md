# triage

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate) (person not yet named; stream owner per interfaces.md)
- **Keywords:** triage, classify, type, queue, priority, confidence, language, detect_language, TriageResult

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Predicts type, queue and priority with confidences, and detects language from text. Not for the escalate decision (that is gate). Source: `src/triage.py`.

## Interfaces

- `triage(subject, body) -> TriageResult`: uses the trained classifier (`src/classifier.py`, #8) when `artifacts/triage_model.joblib` exists; otherwise the STUB `_stub_triage` (fixed fake values; body with 'outage' or 'ausfall' gives high + Incident). A model file that fails to load raises, so the pipeline escalates with GR7.
- `detect_language(text) -> Tuple[str, float]`: REAL (#10). Returns only en, de or unknown. Primary: lingua-language-detector 2.2.0 (team-approved, `requirements.txt`) in two parts: an en/de-only detector decides the language (top confidence below `LINGUA_CONF_FLOOR` 0.75 gives `unknown`); a wider detector (adds pt, es, fr, it, nl, pl) only flags text that is clearly another language (at least `OTHER_LANG_FLOOR` 0.9), which gives `unknown` instead of being forced into English. When the word list is confident of the other of en/de, the result is also `unknown` (English text full of German product names). Fallback: the word list alone, when lingua is missing or errors. About 1.7 ms per ticket. Never raises.
- `eval/language_report.py`: `python -m eval.language_report [n]` writes `artifacts/language_report.json` (kb_train only): detector vs the dataset's noisy `language` column, and the draft-language check through the shared pipeline with the harness's scripted model.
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

- Language results on kb_train (22,869, 2026-11-21): agrees with the `language` column on 99.97% of en-labelled rows. On de-labelled rows it reads 2,672 as English; a random 30 of those, read by hand (Claude, not a human rater), were all English text, so the label is wrong there (the known 1-in-8 problem). The 10 `unknown` are 7 Portuguese/Spanish/French tickets and 3 English tickets with German product names; the one en-labelled row read as German (TKT-16443) is German text.
- Draft language (#10 box 2), harness scripted model: en 141/141, de 142/142, unknown 6/6 drafted in English, operator override en to de 33/33. Tested in `tests/test_language.py::TestDraftLanguage`.
- [REVIEW NEEDED] G5 asks for 95% agreement with HUMAN hand labels on 50 bodies; the hand check above was done by Claude. A teammate should label 50 bodies to close G5 formally. Whether a real LLM obeys the language is checked live only (Stream 4 validator V9 rejects a wrong-language draft, which becomes GR5).
- [REVIEW NEEDED] classifier code is real (#8) but not trained until #3; triage() uses the STUB until the model file exists; language detection is real; re-check when the real module lands and the team agrees the interface.
