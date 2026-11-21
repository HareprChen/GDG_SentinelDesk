# retriever

- **Last reviewed:** 2026-11-21
- **Owner:** S3 (Retrieval)
- **Keywords:** retrieve, retrieval, precedent, similarity, index, embedding, kb_train, GR3, snippet

## Purpose

`src/retriever.py` replaces the fake precedents with multilingual E5 embeddings and exact
NumPy cosine search. `src/rag_index.py` owns the persisted index and ranking. The existing
pipeline still calls `retrieve(text, k=5)` and receives the same `RetrievalResult` dataclass.
No generator, gate, classifier, console or shared interface change is required.

## Build and run

```bash
python -m pip install -e '.[dev,console,data]'
python -m pip install -r requirements-rag.txt
python -m src.sentineldesk.split
python -m src.retriever build
python -m src.retriever query 'Ich kann mich nicht am VPN anmelden'
streamlit run app.py
```

The explicit build may download the public embedding weights. It reads only `kb_train.csv`
for text/answers; Stream 1 verifies the split using train/holdout **IDs only**. It drops empty
cleaned answers and empty ticket text, asserts all index IDs belong to kb_train, and embeds
cleaned subject + body. Answers are stored as grounding evidence, never as query inputs.
There is no call to `load_holdout_labels()` or holdout answer access.

Model: `intfloat/multilingual-e5-small`, revision
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, pinned in the retriever. Sentence Transformers
6.3.0 and NumPy 2.5.5 are pinned separately in `requirements-rag.txt` with the owner's
approval in this task. The model uses 384-dimensional normalized vectors, `passage: ` for
indexed text and `query: ` for incoming tickets, including German. Inputs truncate at 512
tokens. See the [model card](https://huggingface.co/intfloat/multilingual-e5-small).

## Artifact and serving contract

- Default index: `artifacts/retrieval_index.npz`; override with `SENTINEL_RAG_INDEX`.
- Model cache: `artifacts/models`; override with `SENTINEL_RAG_MODEL_CACHE`.
- A single atomic NPZ replacement stores vectors, cleaned records and JSON metadata. Loading
  disables pickle. Metadata records schema, model/revision, split hash, full training-file
  SHA-256, dimensions, count, input fields and floor.
- Loading rejects stale training contents, wrong splits, non-training IDs, malformed vectors,
  invalid dimensions and unsupported model identity. The full source hash complements S1's
  ID-only hash, which cannot detect changed answers under the same ticket IDs.
- Serving loads existing weights with `local_files_only=True`, embeds **only the query**, and
  caches the model/index. Artifact or split-file stat changes invalidate that cache. No
  dataset download or corpus embedding occurs at application startup or query time.
- Return at most five matches above the artifact's floor, descending by cosine; ties use
  ticket ID. Snippets contain up to 240 characters of the cleaned answer; the full cleaned
  answer is retained for the generator.
- Fewer than three returned usable precedents sets `gr3=True` with an explanatory reason.
  Empty input and `k <= 0` return GR3 without loading anything. `k > 5` is capped at five.
- Missing/corrupt/stale index or unavailable cached weights raises; the existing pipeline
  converts this to GR7. There is deliberately no runtime fake-precedent fallback.

## Threshold and limitations

The default E5 cosine floor is **0.80, provisional and uncalibrated**. It is stored in the
artifact and configurable at build time with `--similarity-floor`. E5 scores cluster high;
0.35 from the original gate is not treated as an E5 quality threshold. Select a final floor
using kb_train-only validation. The gate may still impose a stricter runtime threshold and
cannot remove the retriever's GR3 reason. This PR makes no holdout-quality claim.

The 40-ticket usefulness review in #15 remains a human evaluation task. Cross-language model
support does not prove useful retrieval on the team's corpus. Generic historical answers
remain weak evidence even when their tickets are semantically close. This is retrieval, not
permission to copy past commitments; S4 still owns generation and safety validation.

## Connects to / ripple

- S1: `clean`, `ticket_text`, `kb_train_ids`, `split_hash`, `assert_index_ids_subset`, frozen CSVs.
- S2: consumes GR3 and raw cosine values; existing gate signature stays unchanged.
- S4: receives cleaned answers with real training IDs for citations and validation.
- S5: existing pipeline/console sees real matches; missing artifacts now require a build.
- S6: real retrieval removes S3's stub status; semantic expectations need the built artifact.
  Unit tests opt into `tests/pipeline_fixture.py`: it supplies a tiny in-memory vector index,
  fake encoder, synthetic KB IDs and split identity. It keeps `retrieve()`, the pipeline, gate
  and validator real and patches only external dependencies. Cleanup is explicit for both
  pytest and unittest. It is never used by the console or eval CLI.

## Verification

```bash
python -m pytest tests/test_rag_index.py tests/test_retriever.py -q
```

Tests cover sorted top-k, fewer-than-three GR3, inclusive floor, empty input, cleaning,
train-only IDs, duplicate IDs, empty answers, bad vectors, atomic persistence, source/split
mismatch, cached-query behavior, explicit build requirements, holdout-column exclusion,
query-only serving, CLI output, and pipeline GR3/GR7 integration. The encoder is deterministic
in unit tests, so they require neither model downloads nor a paid LLM call.

Verified locally on 2026-11-21 against the canonical frozen split, after rebasing onto
main including S1 source provenance and S2 threshold updates. Synthetic retrieval tests
provide their own explicit source identity under the same S1 validation contract:

- 22,863 indexed training tickets; six training rows with empty answers excluded.
- Full suite with network connections blocked and the opt-in local E5 smoke enabled:
  **376 passed, 3 skipped, 500 subtests passed**. The skipped tests require the optional
  Lingua backend. The default word-list language fallback was exercised.
- 54 anchors: **0 hard failures, 0 invariant violations**, six pending on the remaining
  triage stub and five soft misses. These are scripted-LLM checks, not live generation scores.
- A handwritten German password query retrieved its English password precedent using the
  actual cached E5 model. Run again after building/downloading the model with
  `HF_HUB_OFFLINE=1 SENTINEL_RAG_SMOKE=1 python -m pytest tests/test_retriever_model.py -q`.
- Full dataset/model/index files remain git-ignored; other checkouts must run the build steps.

## PR review fixes (2026-11-21)

- The earlier full-suite result above depended on a locally built index. Pipeline contract
  tests now explicitly supply test-only retrieval dependencies and block network connections.
  The default suite requires neither real data nor E5 weights nor sentence-transformers.
  S3 persistence/ranking tests keep their own fixture artifacts and fake encoder. The real E5
  smoke remains opt-in; the `eval.anchors` CLI continues to use the real prepared artifacts.
- Production/demo retrieval still fails closed. README now lists dependency installation,
  split preparation and index build before offline serving. The console warning explains
  that missing retrieval artifacts mean escalation, and honors `SENTINEL_RAG_INDEX`. The
  no-artifact console test removes its fixture and checks actual GR7/no-draft behavior.

Review-fix verification: an isolated source snapshot with no `data/` or `artifacts/`,
normal project/requirements dependencies, and neither `sentence_transformers` nor `torch`
installed passed **423 tests, 2 skipped, 516 subtests** with sockets blocked. The snapshot
still had no runtime data/artifacts after the run. This is the fresh-checkout result; it is
separate from the earlier artifact-backed semantic smoke and anchor results above. The
two skips are the opt-in E5 smoke and the canonical raw-file integration check. The same
clean snapshot also passed unittest discovery: 352 tests run, one raw-file check skipped.
The branch includes main through `12076d7`; language-drafting, model-down, rehearsal and new console
tests use the same scoped dependencies. Model-down tests retain the real generator/client
path so their timeout and retry checks remain meaningful.

The merged quickstart and demo runbook include the RAG build step and Python 3.12+ requirement.
Cloud Run docs disclose that its current image still needs RAG dependencies and prepared
artifacts; it cannot supply placeholder retrieval when those are absent.

The `12076d7` integration preserves the full artifact-preparation command, reply-language
handoff and invalid-report safeguards. README and Foundation docs describe the real builder
and its dependencies instead of the former pending-stub setup.
