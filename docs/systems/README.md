# System docs

One page per module of the pipeline. Each page covers what the module does, its inputs and
outputs, the rules it enforces and its known limits. The table below shows which page to read
for a given topic, and the dependency list shows how a change in one module reaches the others.

Owners refer to the hackathon work streams: S1 Data, S2 Triage & Gate, S3 Retrieval,
S4 Grounded Reply & Safety, S5 Console & Integration, S6 End-to-end Evaluation.

## Systems

| System | Keywords | Doc | Last reviewed | Owner |
|---|---|---|---|---|
| integration | setup, train.py, artifacts, readiness, stream handoff, PR69 | integration.md | 2026-11-21 | S5 |
| data | data, clean, ticket_text, kb_train, holdout, leakage | data.md | 2026-11-21 | S1 |
| triage | triage, classify, type, queue, priority, confidence, language | triage.md | 2026-11-21 | S2 |
| classifier | classifier, train, model, TF-IDF, logistic regression, calibration, p_high, p_incident, artifacts | classifier.md | 2026-11-21 | S2 |
| retriever | retrieve, precedent, similarity, index, embedding, E5, RAG, GR3, test fixtures | retriever.md | 2026-11-21 | S3 |
| gate | gate, finalize, escalate, auto-draft, GR1, GR2, GR5, GR6, threshold, thin, empty subject | gate.md | 2026-11-21 | S2 |
| generator | generator, draft, LLM, citation, validator, GR4, GR8, injection | generator.md | 2026-11-21 | S4 |
| pipeline | pipeline, run, orchestrator, console, timings, GR7 | pipeline.md | 2026-11-21 | S5 |
| console | console, Streamlit, app, UI, operator, display, ticket_summary, demo, model-down, offline setup, demo_bundle | console.md | 2026-11-21 | S5 |
| interfaces | interfaces, contract, handoff, types, Ticket, Reason, GateDecision | interfaces.md | 2026-11-21 | all streams |
| eval | eval, evaluation, anchors, golden, invariants, holdout, metrics, recall, flag rate, report, bars, adversarial, commitment | eval.md | 2026-11-21 | S6 (Lotto) |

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
