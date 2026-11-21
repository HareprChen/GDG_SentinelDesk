# eval (end-of-pipeline evaluation)

- **Last reviewed:** 2026-11-21 (round 1 review fixes)
- **Owner:** S6 (End-of-pipeline Evaluation): Lotto
- **Keywords:** eval, evaluation, anchors, golden, invariants, holdout, metrics, Macro-F1, recall, flag rate, report, run_e2e, harness

> **Proposed (issues #43, #6, #36; PRD section 7.6, EV1 to EV5).** Built against the PR #30 stubs. Numbers become real as Streams 1 to 4 land.

## Purpose

Scores the WHOLE pipeline, through the same `TriagePipeline.run` the console uses (NFR-14). It does three things: a golden anchor suite of hand-written tickets with expected behaviour, an invariant checker on every output, and a two-phase holdout run that writes the metrics report. It never builds or tunes a model, and it never chooses a threshold (thresholds are set on kb_train, FR-E5). Stream 4's `eval/eval_generator.py` and `adversarial.jsonl` stay Stream 4's files, but Stream 6 reuses the adversarial set read-only: `tests/test_anchors.py` runs every row through the harness and the invariants and asserts the `escalate` rows escalate, and `run_e2e predict --adversarial` runs it (live, with approval) and writes a summary.

## Interfaces

- `eval/invariants.py`: `check(result, kb_ids=None, thresholds=None, language_override=None) -> [Violation(kind, detail)]`; `shown_draft(result)`. Kinds are listed in the module docstring (status, reasons, gr1, gr3, gr6, gr7, gr8, escalated_draft, no_citation, citation, retrieval, placeholder, unsupported, url, commitment, language, subject, timing, caveat, triage, raised). It never raises. `commitment` fires on a risky word, paraphrased promise, echoed instruction or "we will process/contact" wording EVEN IF a cited answer says it (precedent, not policy, FR-G3, NV5). `unsupported` compares normalised (number, unit) pairs (percent, money, time spans, including "24h"); polite "we will process your request" wording is not a commitment, but "process your refund" still is via the risky-word list with the cited answers. `language` checks the draft TEXT with its own en/de stop-word detector, not just the label. The GR1 check caps the threshold at `GR1_FLOOR`, so a slider can only make GR1 stricter (NV8).
- `eval/harness.py`: `llm_mode(mode)` context manager (offline, offline_nofallback, grounded, grounded_fact, echo, rogue, crash, live; `grounded_fact` drafts the first sentence of the top precedent's answer so the invariants see a fact-bearing draft); `run_ticket(subject, body, mode, **pipeline_kwargs)`; `no_network()`; `stub_streams()` (streams whose module docstring still starts with "STUB").
- `eval/anchors.jsonl` + `eval/anchors.py`: `load()`, `run_anchor(anchor)`, `run_all()`. CLI: `python3 -m eval.anchors [-v]` (exit 1 on a hard fail). Anchor schema: `expect` (hard), `prefer` (soft), `needs` (streams whose real module `expect` depends on), `needs_by` (the same per check key, so one anchor can hold a hard `exclude` that works on stubs next to a `status` that needs S2/S3). `draft_excludes` matches whole words for alphabetic terms.
- `eval/run_e2e.py`: `predict(...)` then `score(...)`. CLI: `python3 -m eval.run_e2e predict [--limit N] [--llm offline|grounded|live --approve-cost]`, then `python3 -m eval.run_e2e score`. Writes `artifacts/eval/` (git-ignored): predictions.jsonl, predictions_template.jsonl, manifest.json, report.json, report.md. The manifest stores sha256 of both prediction files, of the sorted ticket ids and of `eval/bars.json`; `score` verifies them (and `data.split_hash()` once Stream 1 implements it).
- Pure metric helpers in run_e2e: `macro_f1`, `confusion`, `top_confusions`, `reliability`, `recall_at_flag`, `fmt_recall`, `gr1_curve`, `score_predictions`, `load_bars`, `apply_bars`, `predict_adversarial`.
- Tests: `tests/test_invariants.py`, `tests/test_anchors.py`, `tests/test_run_e2e.py`.

## Connects to

- Uses: pipeline (`TriagePipeline.run`, the only way tickets are scored), data (`load_split`, `split_hash`, `kb_train_ids`, `clean`, and `load_holdout_labels` once Stream 1 exposes it, #3), gate (`GR1_FLOOR`, `RETRIEVAL_FLOOR` for the invariants), generator (`call_llm` patched by the harness; `template_draft`, `estimate_cost`), safety_terms (`RISKY_TERMS`), interfaces (types, `CAVEAT`).
- Used by: console metrics panel (S5, reads `artifacts/eval/report.json`), demo step DM5, README.

## Gotchas

- Two phases on purpose (G8, NV1): `predict` refuses any holdout row with a column other than ticket_id, subject and body; `score` refuses to run before predictions and their manifest exist. Labels are read only through `data.load_holdout_labels()`.
- A recall is never printed without its flag rate: always use `fmt_recall` (G2). A test checks every recall line in report.md.
- The anchors' `needs` field turns a hard expectation into "pending" while that stream is still a stub. When a real module lands, its anchors become hard automatically. A new hard failure then is a real bug report for that stream, not a reason to loosen the anchor.
- "Still a stub" means the docstring starts with STUB, **or** the module exposes `model_path()` and that file does not exist yet. Stream 2's `triage` (PR #49) dropped its STUB docstring but uses `_stub_triage` until `artifacts/triage_model.joblib` is trained, so the S2 anchors stay pending until the model exists.
- The `escalated_draft` invariant follows the Q20 proposal (escalated tickets show no draft). If the team decides otherwise, change the invariant and this line together.
- `harness.llm_mode` patches `generator.call_llm` and `generator.draft`. If Stream 4 renames either, the harness breaks first.
- **Q6 bars are not decided**, so none ship. An optional `eval/bars.json` `{"g2_recall_min", "g2_flag_rate_max", "agreed_by", "date"}` is hashed by `predict`; `score` refuses if it changed since. Without it the report says "NO PRE-REGISTERED BARS (Q6): numbers are not judged"; with it each bar sits next to the whole gate's recall and total flag rate with pass/fail.
- `report.md` starts with "STUB RUN: not real metrics" while any stream is still a stub (NV9).
- A live run forces the template re-run off (it doubles the cost); `--live-template-test` keeps it and the printed call count includes it (NFR-9).
- `predict` deletes a stale `predictions_template.jsonl` when the template test is off, and `score` ignores or refuses a template file that does not match the manifest.
- Offline latency excludes the model call. G6 needs a live run, which the owner approves first (NFR-9).
- `--limit` samples rows; use it only for LLM runs. Classifier metrics are scored on the full holdout (PRD s.14).

## Review flags

- [REVIEW NEEDED] Built against stubs (2026-11-21): `data.load_holdout_labels()` does not exist yet (#3); `score` raises NotImplementedError until it does. The report has a `low_similarity_half` slice (top retrieved similarity at or below the median); the exact nearest-kb_train similarity per holdout row still waits on #4. The FR-T4 slice definitions (297 raw-length bodies, 83 VPN tickets) must be confirmed with Stream 1: the report's `short_body` and `vpn` slices are our reading of them.
- Cross-stream issues the eval exposed, fixed in PR #48 (2026-11-21): (1) `safety_terms.ASK_TERMS` no longer contains "invoice", "billing" or "rechnung", so AN19 (routine billing) is now a hard anchor; (2) `gate.gate` caps `Thresholds.tau_gr1` at `GR1_FLOOR`, so a slider cannot switch GR1 off (test_t5); (3) `gate.gate` raises GR3 when fewer than 3 precedents clear the floor, matching the `gr3` invariant.
