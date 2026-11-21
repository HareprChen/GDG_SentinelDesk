# console

- **Last reviewed:** 2026-11-21
- **Owner:** S5 (Console, Integration & Demo)
- **Keywords:** console, Streamlit, app, UI, operator, display, ticket_summary, display_subject, demo

> **Skeleton (issue #23, PR #53).** Renders a pasted ticket through the one pipeline. Several FR-C fields are not shown yet (see Gotchas).

## Purpose

The operator console judges use in the live demo. `app.py` is the Streamlit page; `src/console.py` holds pure helpers so the view logic is testable without Streamlit. Not for any triage, gate or draft logic: it only calls `src.pipeline.run` and displays the result. Tests: `tests/test_console.py`.

## Interfaces

- `display_subject(subject) -> str`: the subject label; None, "" or whitespace shows `NO_SUBJECT` ("(no subject)", NFR-5).
- `ticket_summary(result: PipelineResult) -> dict`: a small view model with subject, status, reason messages, draft text, draft_note, type, queue, priority, language and caveat.
- `app.py`: a form (optional subject, required body) that calls `run(subject or None, body)` and renders `ticket_summary`.

## Connects to

- Uses: pipeline (`run`), interfaces (`PipelineResult`, `NO_SUBJECT`).
- Used by: judges and operators (the demo, NFR-12 and NFR-13). The eval must measure the same `run` path (NFR-14, #36).

## Gotchas

- **Not shown yet** (PRD 7.5): confidence per head and overall, end-to-end and per-step latency (FR-C2, G6), the badge wording "Escalate to On-Call Engineer" with reason (FR-C3; the status is shown as a heading), retrieved precedents with ticket_id, similarity and snippet (FR-C4), cited ids beside the draft (FR-C5), escalation share (FR-C6, FR-E2), clickable citations (FR-C8). Tracked in #24, #26 and #33.
- Draft and reason text go through `st.write`. Streamlit renders Markdown but not raw HTML by default; keep `unsafe_allow_html` off, because judges may paste HTML.
- `streamlit` is declared only as the `console` extra in `pyproject.toml`, not in `requirements.txt`. Add it pinned there (NFR-11) so `pip install -r requirements.txt` can run the demo.
- The console must call the same `run` the evaluation uses. Never add a second code path here (NFR-14).
- An empty body is stopped in the form with a warning, so the pipeline's GR6 path is not reachable from the UI. That's fine for operators; test GR6 through `run` directly.

## Review flags

- [REVIEW NEEDED] Skeleton only: the FR-C fields above are still to come (#24, #26, #33).
