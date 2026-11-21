# generator

- **Last reviewed:** 2026-11-21
- **Owner:** S4 (Grounded Reply & Safety) (person not yet named; stream owner per interfaces.md)
- **Keywords:** generator, draft, LLM, Gemini, citation, validator, GR4, GR5, GR8, injection, unsupported ask, PII, promise judge, tripwire, needs details, not covered, model down, DraftResult

> **Real implementation, proposed (issues #17–#22, #41, #44).** Built against the issue #2 interface (PR #30). Stream 4 decisions S4-D1 (model down: no draft, template button), S4-D2 option c (promise judge), S4-D3 (needs_details / not_covered split) and S4-D7 (Gemini 2.5 Flash) were agreed by the Stream 4 owner in chat; they are not yet recorded in `docs/decisions.md`.

## Purpose

Writes a short grounded draft (en/de) from retrieved precedents, checks it with code, retries once, and provides the pre-draft detectors. It never decides escalation itself. "The model writes, code checks."

## Modules

- `src/generator.py`: `draft()`, `build_prompt()`, `call_llm()` (Gemini via `google-genai`, pinned in `requirements.txt`; `GEMINI_API_KEY`, `MODEL`/`SENTINEL_MODEL`, temperature 0.2, 8 s timeout, JSON `{draft, cited_ids, coverage}`), `gemini_json()` (shared Gemini call), `ask_details_template()`, `estimate_cost()` / `COST_PER_CALL_USD` (~$0.003, estimate). Re-exports the detectors.
- `src/judge.py`: promise judge (S4-D2 c). `check(draft, lang)` returns None when `safety_terms.tripwire()` does not fire (no call), else a `Verdict(promise, reason, triggers)` from one Gemini call at temperature 0. `SENTINEL_JUDGE=0` turns it off (strict word rule).
- `src/validator.py`: `validate(...) -> list[str]` (V1–V14; `[]` = pass; `risky_words="judge"` leaves V6 risky words to the judge; V14: an ask-for-details draft must ask a question for specific details), `extract_claims`, `detect_draft_language`, `sanitize_for_display`. Rejects and never edits. About 0.2 ms per call.
- `src/detectors.py`: `gr4_unsupported_ask`, `gr8_injection`, `gr5_validator_failed_twice` (each returns `Optional[Reason]`).
- `src/safety_terms.py`: the one shared list of risky words, ask terms, injection patterns, paraphrase markers, echo phrases (GR4, GR8, V6, V12), and the judge tripwire (`RISKY_STEMS`, `COMMITMENT_CUES`, `tripwire()`). "invoice", "billing" and "rechnung" are deliberately not ask terms (routine topics; they made every billing question escalate, found by Stream 6 anchor AN19, 2026-11-21).
- `src/cleaning.py`: `clean_precedent` (drops empty answers, strips scrub tokens) and `clean_draft`. Uses Stream 1's `data.SCRUB_TOKENS` (one list, incl. German tokens).
- `src/pii.py` (bonus): `mask()` in the order EMAIL → IP → PHONE → ACCT, plus `assert_masked`. `SENTINEL_PII_MASK=0` turns it off.
- `eval/adversarial.jsonl` (32 tickets, en and de) and `eval/eval_generator.py` (offline by default; `--mock echo` for the worst case; `--live` makes paid calls).
- `eval/judge_cases.jsonl` (40 labelled drafts, en and de) and `eval/eval_judge.py`: test set for the promise judge (S4-D2 option c, issue #44). Judges: `words` (V6/V6b baseline), `tripwire` (offline upper bound), `model` (paid, `--live`).

## Interfaces

- `draft(ticket, precedents, language) -> DraftResult`. The outcome is one of:
  - `ok`: the draft passed the validator (and the judge, if the tripwire fired; informational code `JUDGE`).
  - `needs_details`: the ticket is vague; the draft asks for specific details (V14), informational code `NEEDS_DETAILS`, console label "Needs more info". May cite no ticket (S4-D3).
  - `not_covered`: the ticket is clear but past answers don't cover it. Draft None, reason GR4: escalates (S4-D3). The model's text is never shown.
  - `validation_failed` (attempts=2, draft None, reason GR5): two attempts failed (validator, judge or JSON), or there was nothing to ground a draft on.
    `rejected_draft` keeps the last rejected draft (cleaned for display) and `rejected_errors` its V-codes, so the console can show it under the Escalate badge with a "Needs review" tag (issue #2). It stays None when that draft failed V12 or V13 (`NEVER_SHOW_CHECKS`), or when no draft was ever validated. `draft` stays None, so Stream 6's `escalated_draft` invariant still holds.
  - `model_unavailable`: no key, no library, or a timeout. Draft None, code `MODEL_DOWN` ("write the reply yourself"); the console offers `ask_details_template(language)` behind a button (S4-D1). Never an escalation (FR-C7).
- The detectors run before the gate and are passed in as `extra_reasons`.

## Connects to

- Uses: interfaces (types), data (`kb_train_ids`), an LLM (Gemini proposed, D7)
- Used by: pipeline (detectors + draft); gate.finalize (reads outcome and GR-coded reasons)

## Gotchas

- Every cited id must be retrieved for this ticket, be at or above the similarity floor (0.35), be in kb_train, and be written inline as `[TKT-xxxxx]` (V2–V4, both ways).
- V5 rejects any number not found in a cited answer. V6b rejects paraphrased promises always. Risky words go to the promise judge when the judge is on; if the judge can't answer, the strict word rule (V6) decides, code `JUDGE_DOWN`.
- The tripwire is broad on purpose (a hit costs one extra Gemini call, ~$0.003). Some of its cues were written while looking at `eval/judge_cases.jsonl`, so "0/21 promises miss the tripwire" there is optimistic: new, unseen cases are the fair test.
- The generator, judge and pipeline-shape tests mock `call_llm` / `call_judge`; with `GEMINI_API_KEY` set, other pipeline tests may make real API calls.
- A missing key or library is not retried; a timeout or network error is retried once.
- `SENTINEL_MODEL` may also be set in `.env`: `gemini_json()` re-reads it after loading `.env` (the module-level `MODEL` is fixed at import, before `.env` loads). Gemini 3 models get `thinking_level=minimal` (override with `SENTINEL_THINKING_LEVEL`); default thinking took 5-10 s per draft and timed out the 8 s budget. A Google Cloud key (starts `AQ.`) is blocked on AI Studio (403); set `GOOGLE_GENAI_USE_VERTEXAI=true` to route it to Vertex AI, where only models the project has enabled answer (404 otherwise). Verified live 2026-11-21 with `gemini-3-flash-preview` on Vertex: demo rehearsal passes twice, drafts 2-5 s.
- Known weak spot (word rule only): `eval/eval_judge.py` shows the V6/V6b word rule leaks 9/21 promises and blocks 11/19 safe drafts. The judge path has not been measured live yet (needs a key and the owner's OK).
- The PII mask does not catch names, postal addresses, IPv6 addresses, or phone numbers with no separators.

## Review flags

- [REVIEW NEEDED] S4-D1/D2/D3/D7 are agreed by the Stream 4 owner but not yet in `docs/decisions.md` (owner sign-off). D4–D6 and D8 are still proposals.
- [REVIEW NEEDED] `src/gate.py` (Stream 2) was changed for the two new outcomes; Stream 2 should review.
- [REVIEW NEEDED] Judge labels in `eval/judge_cases.jsonl` need Stream 1 review.
