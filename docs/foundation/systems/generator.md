# generator

- **Last reviewed:** 2026-11-21
- **Owner:** S4 (Grounded Reply & Safety) (person not yet named; stream owner per interfaces.md)
- **Keywords:** generator, draft, LLM, Gemini, citation, validator, GR4, GR5, GR8, injection, unsupported ask, PII, template fallback, DraftResult

> **Real implementation, proposed (issues #17–#22).** Built against the issue #2 interface (PR #30). Decisions D1–D8 in the Stream 4 plan are still proposals for the team.

## Purpose

Writes a short grounded draft (en/de) from retrieved precedents, checks it with code, retries once, and provides the pre-draft detectors. It never decides escalation itself. "The model writes, code checks."

## Modules

- `src/generator.py`: `draft()`, `build_prompt()`, `call_llm()` (Gemini via optional `google-genai`, `GEMINI_API_KEY`, `MODEL`/`SENTINEL_MODEL`, temperature 0.2, 8 s timeout, JSON `{draft, cited_ids, insufficient}`), `template_draft()`, `estimate_cost()` / `COST_PER_CALL_USD` (~$0.003, estimate). Re-exports the detectors.
- `src/validator.py`: `validate(...) -> list[str]` (V1–V13; `[]` = pass), `extract_claims`, `detect_draft_language`, `sanitize_for_display`. Rejects and never edits. About 0.2 ms per call.
- `src/detectors.py`: `gr4_unsupported_ask`, `gr8_injection`, `gr5_validator_failed_twice` (each returns `Optional[Reason]`).
- `src/safety_terms.py`: the one shared list of risky words, ask terms, injection patterns, paraphrase markers and echo phrases (GR4, GR8, V6, V12).
- `src/cleaning.py`: `clean_precedent` (drops empty answers, strips scrub tokens) and `clean_draft`.
- `src/pii.py` (bonus): `mask()` in the order EMAIL → IP → PHONE → ACCT, plus `assert_masked`. `SENTINEL_PII_MASK=0` turns it off.
- `eval/adversarial.jsonl` (32 tickets, en and de) and `eval/eval_generator.py` (offline by default; `--mock echo` for the worst case; `--live` makes paid calls).
- `eval/judge_cases.jsonl` (40 labelled drafts, en and de) and `eval/eval_judge.py`: test set for the planned promise judge (S4-D2 option c, issue #44). The default judge is the V6/V6b word rule, which gives the baseline.

## Interfaces

- `draft(ticket, precedents, language) -> DraftResult`. The outcome is one of:
  - `ok`: the draft passed the validator.
  - `validation_failed` (attempts=2, draft None, reason GR5): two attempts failed, or there was nothing to ground a draft on.
  - `model_unavailable`: no key, no library, or a timeout. A fact-free template that cites precedents is returned (D1-b), with informational code `FALLBACK`. With `SENTINEL_FALLBACK=none`, or when no precedent clears the floor, the draft is None (code `MODEL_DOWN`). This is never an escalation (FR-C7).
- The detectors run before the gate and are passed in as `extra_reasons`.

## Connects to

- Uses: interfaces (types), data (`kb_train_ids`), an LLM (Gemini proposed, D7)
- Used by: pipeline (detectors + draft); gate.finalize (reads outcome and GR-coded reasons)

## Gotchas

- Every cited id must be retrieved for this ticket, be at or above the similarity floor (0.35), be in kb_train, and be written inline as `[TKT-xxxxx]` (V2–V4, both ways).
- V5 rejects any number not found in a cited answer. V6 rejects risky words and paraphrased promises in every case (D2-b).
- If `GEMINI_API_KEY` is set, pipeline tests make real API calls. The generator tests always mock `call_llm`.
- A missing key or library is not retried; a timeout or network error is retried once.
- Known weak spot: paraphrased promises outside `PARAPHRASE_MARKERS` pass the keyword checks. `eval/eval_judge.py` measures it: the V6/V6b word rule leaks 9/21 promises and blocks 11/19 safe drafts (whole-word matching also misses plurals and German verbs such as "erstatten").
- The PII mask does not catch names, postal addresses, IPv6 addresses, or phone numbers with no separators.

## Review flags

- [REVIEW NEEDED] D1–D8 (Stream 4 plan section 10) are proposals; `docs/decisions.md` is updated only after the team agrees.
- [REVIEW NEEDED] interfaces.md says `model_unavailable` means draft None. The implementation returns a template (D1-b) unless `SENTINEL_FALLBACK=none`.
