# Cross-stream integration

- **Last reviewed:** 2026-11-21
- **Owner:** S5 (integration)
- **Keywords:** setup, training, artifacts, readiness, stream handoff, train.py

## Purpose and scope

`scripts/train.py` connects S1's validated split to S2's calibrated classifier and
S3's `build()` function. It does not implement retrieval, change its branch, select
thresholds, score holdout labels, or call an external LLM. PRD: DP1/DP2, NFR-8/NFR-11, G8; #35.
PR #69 supplies the real retrieval builder; its dependencies and artifacts are required for
full preparation. Contract tests remain independent of those runtime artifacts.

## Interfaces and dependencies

- `prepare(triage_only=False)` requires a callable `retriever.build` before full preparation.
  S1 `data.load_split` returns training rows and label-free holdout inputs; only training rows
  reach S2 `classifier.train(rows, split_hash=...)`, followed by `classifier.save`.
- `--triage-only` prepares only S1/S2, and explicitly reports partial
  completion. Full preparation calls the stream-owned retrieval builder after training.
- No thresholds are fitted here. Existing GR1/GR2 decisions and S3's saved floor are preserved.
- The console and evaluation still consume the same `TriagePipeline`; there is no new
  inference implementation. The form passes the existing `language_override` parameter.
- `demo_bundle check` treats a stub retriever as a required failure, catches invalid split
  manifest JSON, and checks the encoder package when real retrieval advertises `MODEL_NAME`.
- Console holdout summaries reject reports marked as stub runs and tolerate absent, malformed
  or incomplete report files. An unavailable report never breaks ticket submission.

## Verification and remaining work

`tests/test_integration_setup.py` checks the training-only boundary, partial preparation,
missing builder, stale split, preflight failures, invalid/stub reports and the UI language
handoff without datasets, weights or paid calls. Existing model-down and bundle tests cover
their connected paths.

Install `requirements-rag.txt` using Python 3.12+, run `python scripts/train.py`, run
`python -m src.demo_bundle check`, and run S6's two-phase evaluation and demo rehearsal. Live
LLM quality/latency evaluation still needs the configured key and the PRD's per-run cost
approval. The 40-ticket retrieval usefulness review remains a human task. These are pending,
not passed checks.
