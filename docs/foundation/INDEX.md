# Foundation index

The router for this codebase. **Every agent reads this file first, before touching any code.**
Match the task to the keywords below, load the matching system docs in full, and state the
ripple (which other systems this change could reach) before writing anything.

Kept short on purpose: one row per system. Detail lives in `systems/<system>.md`.
Format and rules: the Foundation reference in the Counterpoint plugin (`foundation.md`).

Last reviewed: 2026-11-21 by foundation-keeper (drafted, awaiting human confirmation)

> Data, classifier, language detection, gate, generator, console, evaluation and multilingual
> retrieval are implemented. Integration readiness
> and artifact preparation are documented in `systems/integration.md`; human PRD acceptance
> and the pending retrieval review are not implied by implementation status.

## Systems

| System | Keywords | Doc | Last reviewed | Owner |
|---|---|---|---|---|
| integration | setup, train.py, artifacts, readiness, stream handoff, PR69 | systems/integration.md | 2026-11-21 | S5 |
| data | data, clean, ticket_text, kb_train, holdout, leakage | systems/data.md | 2026-11-21 | S1 |
| triage | triage, classify, type, queue, priority, confidence, language | systems/triage.md | 2026-11-21 | S2 |
| classifier | classifier, train, model, TF-IDF, logistic regression, calibration, p_high, p_incident, artifacts | systems/classifier.md | 2026-11-21 | S2 |
| retriever | retrieve, precedent, similarity, index, embedding, E5, RAG, GR3, test fixtures | systems/retriever.md | 2026-11-21 | S3 |
| gate | gate, finalize, escalate, auto-draft, GR1, GR2, GR5, GR6, threshold, thin, empty subject | systems/gate.md | 2026-11-21 | S2 |
| generator | generator, draft, LLM, citation, validator, GR4, GR8, injection | systems/generator.md | 2026-11-21 | S4 |
| pipeline | pipeline, run, orchestrator, console, timings, GR7 | systems/pipeline.md | 2026-11-21 | S5 |
| console | console, Streamlit, app, UI, operator, display, ticket_summary, demo, model-down, offline setup, demo_bundle | systems/console.md | 2026-11-21 | S5 |
| interfaces | interfaces, contract, handoff, types, Ticket, Reason, GateDecision | systems/interfaces.md | 2026-11-21 | all streams |
| eval | eval, evaluation, anchors, golden, invariants, holdout, metrics, recall, flag rate, report, bars, adversarial, commitment | systems/eval.md | 2026-11-21 | S6 (Lotto) |

## Groups (optional)

| Group | Systems | Why they travel together |
|---|---|---|
| AI layer | triage, retriever, generator, gate | Their outputs feed the escalate decision and the draft; a change in one shifts the others' inputs. |

## Cross-system dependencies

- data -> triage, retriever, gate, pipeline: `clean` and `ticket_text` output; changing cleaning shifts every model input.
- data -> retriever: `assert_index_ids_subset` keeps the index kb_train only; saved split and training-file hashes reject stale artifacts. Build retrieval explicitly before the demo.
- classifier -> triage: saved model file; `triage()` loads it when it exists, a broken file raises (GR7).
- data -> classifier: kb_train rows and split hash; training on anything else leaks the holdout.
- triage -> gate: `TriageResult` (conf_overall, p_high, p_incident); a changed field breaks GR1 and GR2.
- retriever -> gate: `RetrievalResult.gr3` and top similarity; a changed scale breaks GR3.
- retriever -> generator: `Precedent` list; citations must come from it (NV6).
- triage -> generator: language; wrong code gives a draft in the wrong language.
- generator -> gate: detector `Reason`s as `extra_reasons` (GR4, GR8) and `DraftResult` (outcome, valid, cited_ids) with the retrieval for `finalize` (GR5).
- gate -> pipeline: `GateDecision`; status strings must stay exact.
- generator, triage, retriever, gate, data -> pipeline: every signature is called directly; a rename breaks `run` into GR7 escalations.
- interfaces -> all modules: shared types; change only together with `interfaces.md`.
- pipeline -> eval: `TriagePipeline.run` is the only path eval scores (NFR-14); a changed `PipelineResult` field breaks the invariants and the report.
- data -> eval: `load_split` (inputs only) and `load_holdout_labels` (scoring only); a label column in holdout inputs makes `predict` refuse (G8).
- generator -> eval: the harness patches `call_llm` and `draft`; renaming either breaks the offline anchors.
- gate -> eval: `GR1_FLOOR` and `RETRIEVAL_FLOOR` feed the GR1 and citation invariants.

## Open flags

- systems/gate.md: [REVIEW NEEDED] GR1 0.35 / GR2 0.35 decided 2026-11-21; GR1 false alarms (about 55% of flags) are the accepted trade-off.
- systems/classifier.md: [REVIEW NEEDED] the trained model file is local only; the demo machine must train it or receive it (S5 #27).
- systems/retriever.md: [REVIEW NEEDED] PR #69 implements retrieval; full artifact preparation, rehearsal and the human usefulness review remain required.
