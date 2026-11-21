# console

- **Last reviewed:** 2026-11-21
- **Owner:** S5 (Console, Integration & Demo)
- **Keywords:** console, Streamlit, app, UI, operator, display, ticket_summary, display_subject, demo, model-down, offline, demo_bundle

> **Console and offline demo (issues #23, #24, #27, #29, #33, #34; PRs #53, #55, #58, #60).** Renders a pasted ticket through the one pipeline, with citations linked to cleaned historical answers from `kb_train`, a model-down state (FR-C7, S4-D1) and an offline demo bundle (NFR-8).

## Purpose

The operator console judges use in the live demo. `app.py` is the Streamlit page; `src/console.py` holds pure helpers so the view logic is testable without Streamlit. `src/demo_bundle.py` prepares a machine to run the demo with no network. Not for any triage, gate or draft logic: it only calls `src.pipeline.run` and displays the result. Tests: `tests/test_console.py`, `tests/test_model_down.py`, `tests/test_offline_demo.py`, `tests/test_demo_bundle.py`.

## Interfaces

- The form exposes `Reply language` (automatic, English, German) and passes its choice through
  `run(..., language_override=...)`. Detection and confidence remain visible separately from
  the operator's choice. The model-down template uses that same selected language; every
  generated draft is labelled "Draft, not sent" (FR-G1/FR-G4).
- `load_holdout_escalation_summary` returns `None` for missing, invalid/incomplete or stub-run
  reports. The console explains the unavailable metrics instead of crashing or showing stub
  scores as real measurements (EV5/NV9).

- `display_subject(subject) -> str`: the subject label; None, "" or whitespace shows `NO_SUBJECT` ("(no subject)", NFR-5).
- `ticket_summary(result: PipelineResult) -> dict`: the view model. Subject, status, reasons as {code, message}, draft text and draft_note, cited_ids, type, queue, priority, confidence per head and overall, detected language, total latency and per-step timings, retrieved precedents (ticket_id, similarity, snippet), and the caveat.
- `ticket_summary` also returns `draft_outcome`, `model_down` (True when the draft outcome is `model_unavailable`) and `draft_notes` (the draft's informational reasons, such as `MODEL_DOWN` with its cause; any `GEMINI_API_KEY` value is replaced by `[redacted]` via `redact_secrets`).
- Model-down state (FR-C7, S4-D1): when `model_down`, the draft area shows "No draft available: model unavailable. Write the reply yourself...", the `MODEL_DOWN` cause, an "Insert ask-for-details template" button that fills `generator.ask_details_template(language)` into an editable reply box (key `reply_editor`, cleared on each new ticket). The badge, triage, confidence and precedents render as normal; model-down is not an escalation.
- `python -m src.demo_bundle check | pack <file> | unpack <file> [--overwrite]` (NFR-8): `check` lists every local file the demo loads (canonical raw CSV hash, split files and split hash, triage model, retrieval index and embedding cache when the retriever defines them, required packages) and runs one ticket through `run` with `SENTINEL_OFFLINE=1`; exit 1 if a required item is missing or the ticket hits GR7. `pack` writes `data/` and `artifacts/` plus a SHA-256 manifest into a `.tar.gz`; `unpack` verifies every entry (regular files under `data/` or `artifacts/` only, listed in the manifest, hash match) before writing, keeps differing local files unless `--overwrite`, then runs `check`.
- `offline.apply()`: called first in `app.py`; when `SENTINEL_OFFLINE` is on it sets `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` and `HF_DATASETS_OFFLINE` to `1` (never overriding a set value), so a cached embedding model loads without the network.
- `app.py`: a form (optional subject, required body) that calls `run(subject or None, body)` and renders `ticket_summary`: the badge ("Auto-Draft Ready" or "Escalate to On-Call Engineer", FR-C3) with GR-coded reasons, confidence (FR-C2), total latency plus a timing expander (G6), the precedents table (FR-C4) and the draft with clickable citations linking to each cited `kb_train` answer, or its withheld note (FR-C5).
- Sidebar confidence and similarity sliders recompute a demo-only badge/reason preview for the latest ticket. They do not rerun inference or change stored session results; evaluation continues to use the fixed defaults.
- A potential major-incident banner appears when at least three session tickets are classified as Incidents and share the same top precedent. This is only a same-session correlation: the dataset has no timestamps, so it is not a time-window outage detector.

## Connects to

- Uses: pipeline (`run`), interfaces (`PipelineResult`, `NO_SUBJECT`).
- Used by: judges and operators (the demo, NFR-12 and NFR-13). The eval must measure the same `run` path (NFR-14, #36).

## Gotchas

- `cited_draft_markdown` turns cited IDs into same-page links. The view model exposes the full answer from each cited retrieved precedent after `data.clean`; the production retriever must remain constrained to `kb_train` (FR-R2).
- Draft Markdown escapes HTML; the only `unsafe_allow_html` use is a same-page anchor built from a regex-validated ticket ID. Keep untrusted draft and answer text out of raw HTML.
- Reason text goes through `st.write`; Streamlit renders Markdown but not raw HTML by default.
- Q19 is decided: sliders are a demo-only view; evaluation metrics keep fixed thresholds (`docs/decisions.md`).
- **Worst case before the model-down screen:** the draft call has an 8 s timeout (`generator.TIMEOUT_S`) and one retry, so a hung model costs about 16 s; an unplugged network (connection refused, DNS failure) fails in well under a second. google-genai 3.6.1 does not retry on its own when `retry_options` is unset; `tests/test_model_down.py` pins that, so an SDK upgrade that adds hidden retries fails the test.
- A missing `GEMINI_API_KEY` or `google-genai` is not retried (one attempt).
- The bundle contains the CC-BY-NC-4.0 dataset. Never commit it; share it as a release asset or a file only if the team agrees.
- Streamlit is pinned in both `requirements.txt` and the `console` extra. Install the requirements and run `SENTINEL_OFFLINE=1 streamlit run app.py` to cold-start without network access; triage has a development fallback if its model is absent. Retrieval fails closed through GR7 when its index or cached encoder is unavailable. The warning uses `retriever.index_path()` so `SENTINEL_RAG_INDEX` is respected. Install `requirements-rag.txt` and run `python -m src.retriever build` while online before the offline demo; see README. Use `python scripts/train.py` to prepare both the classifier and retrieval artifacts (#35).
- The console must call the same `run` the evaluation uses. Never add a second code path here (NFR-14).
- An empty body is stopped in the form with a warning, so the pipeline's GR6 path is not reachable from the UI. That's fine for operators; test GR6 through `run` directly.

## Review flags

- FR-C6 is implemented: language, session escalation share and the fixed caveat are visible.
- [REVIEW NEEDED] `demo_bundle check` checks the real retrieval index, encoder dependency and
  embedding cache, then exercises retrieval with an offline smoke ticket. Full preparation
  uses `python scripts/train.py`; a full rehearsal needs its classifier and retrieval artifacts.
  See `integration.md` for the preparation command.
