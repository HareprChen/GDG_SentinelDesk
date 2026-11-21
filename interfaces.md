<!-- produced-by: architect-worker | issue: #2 handoff interfaces | date: 2026-11-21 -->
# SentinelDesk handoff interfaces

**Status: proposed — for team review (issue #2).** Nothing here is decided until every stream owner has agreed (issue #2, box 2: that agreement is the team's, not recorded here).

## Purpose
Five streams code in parallel. This file fixes the function shapes between them so each owner can build against a stub today and swap in the real module later. The code twin is `src/interfaces.py` (types) plus one stub module per stream. If this file and the code disagree, fix both in the same commit. Stack choices (Streamlit, MiniLM, LinearSVC, FAISS, Gemini, e5, logistic regression, lingua) are **proposals** in PLAN.md and PRD section 10. No signature below depends on any of them.

## Call order
```
raw (subject?, body)
  |  data.ticket_text -> clean            [S1]  strips <name> <tel_num> <email> [Name] <br> \n
  v
triage.triage (language detected inside)  [S2]  -> TriageResult
  v
retriever.retrieve(text, k=5)             [S3]  -> RetrievalResult
  v
generator.gr4_unsupported_ask / gr8_injection [S4] -> Optional[Reason] each   (pre-draft detectors)
  v
gate.gate(...)                            [S2]  -> GateDecision  (GR1 GR2 GR3 GR6 + detector reasons)
  |-- Escalate: skip drafting, show reasons
  |-- Auto-Draft Ready:
  v
generator.draft(ticket, precedents, lang) [S4]  -> DraftResult (validates, retries once)
  v
gate.finalize(decision, draft, retrieval)  [S2]  -> GateDecision  (can only ADD reasons: GR5 ...)
  v
console renders PipelineResult            [S5]  pipeline.TriagePipeline.run wires all of it, times each step
```
Any exception in the pipeline becomes `Escalate` with GR7. It never becomes an auto-draft.

## Functions

| Function | Owner / module | Consumed by | PRD IDs |
|---|---|---|---|
| `clean(text: Optional[str]) -> str` | S1 `src/data.py` | all | FR-R3, NV7, G7 |
| `ticket_text(subject: Optional[str], body: Optional[str]) -> str` | S1 `src/data.py` | S2, S3, S4, S5 | NFR-5 |
| `kb_train_ids() -> FrozenSet[str]`, `assert_index_ids_subset(ids) -> None` | S1 `src/data.py` | S3 | FR-R2, NV1, G8 |
| `load_split() -> Tuple[List[dict], List[dict]]` = (kb_train, holdout), `split_hash() -> str`, `load_holdout_labels() -> List[dict]` | S1 `src/data.py` | S2, S3, S5; labels used by evaluation scoring only | NFR-1, NV1, FR-R2 |
| `escalation_share(results, scope="session", label_basis="predicted") -> EscalationShare` | S1 `src/data.py` | S5 (display) | FR-C6, FR-E2, RC8 |
| `triage(subject, body) -> TriageResult` | S2 `src/triage.py` | S4, S5 | FR-T1, FR-T2, FR-G4, NFR-4, NFR-5 |
| `detect_language(text) -> Tuple[str, float]` | S2 `src/triage.py` | triage (internal), S4 | FR-G4, NFR-4 |
| `retrieve(text: str, k: int = 5) -> RetrievalResult` | S3 `src/retriever.py` | S2, S4, S5 | FR-R1..R4, GR3 |
| `gr4_unsupported_ask(text, precedents) -> Optional[Reason]` | S4 `src/generator.py` | pipeline -> gate | GR4, FR-G3 |
| `gr8_injection(text) -> Optional[Reason]` | S4 `src/generator.py` | pipeline -> gate | GR8, NFR-7 |
| `draft(ticket: Ticket, precedents: List[Precedent], language: str) -> DraftResult` | S4 `src/generator.py` | S5, finalize | FR-G1..G3, FR-V1, FR-V2, NV2, NV6 |
| `gate(ticket, triage, retrieval, extra_reasons=(), thresholds=None) -> GateDecision` | S2 `src/gate.py` | S5 | FR-E1, FR-E5, GR1, GR2, GR3, GR6 |
| `finalize(decision, draft: Optional[DraftResult], retrieval: Optional[RetrievalResult] = None, thresholds: Optional[Thresholds] = None) -> GateDecision` | S2 `src/gate.py` | S5 | FR-E3, NV8, NV6, GR5 |
| `TriagePipeline().run(subject, body, thresholds=None, language_override=None) -> PipelineResult` (+ module `run`) | S5 `src/pipeline.py` | console, eval script | FR-C1..C7, NFR-3, NFR-8, GR7 |

### Types (all in `src/interfaces.py`, frozen dataclasses)
- **Ticket** `subject: Optional[str]`, `body: str`.
- **Reason** `code: str` (`"GR1"`..`"GR8"` escalate; any other code is informational), `message: str` (plain words an on-call engineer can act on).
- **TriageResult** `type` (Incident/Request/Problem/Change), `queue`, `priority` (high/medium/low), `conf_type`, `conf_queue`, `conf_priority`, `conf_overall` (all 0..1; proposed: overall = min of the three, FR-T1 says write the rule down), `language` ("en"/"de"/"unknown"), `language_conf`, required `p_high`, `p_incident` (calibrated probabilities; GR1 runs on them).
- **Precedent** `ticket_id` (always a kb_train id), `similarity` (cosine 0..1), `snippet` (short, cleaned, for display), `answer` (full cleaned answer, for generator and validator).
- **RetrievalResult** `results: List[Precedent]` (0..5, best first), `gr3: bool` ("no close precedent", Stream 3's own floor), `gr3_reason: str`.
- **Thresholds** `tau_confidence`, `tau_retrieval`, `tau_gr1` (None = module default; for console sliders).
- **EscalationShare** `scope` ("holdout"|"session"), `label_basis` ("predicted"|"true"), `n_tickets`, `n_escalated`, `share` (0..1), `share_by_reason` (GR code -> share; reasons can overlap). Owner S1 computes via `data.escalation_share`; S5 displays (FR-C6, FR-E2). It is a separate accessor, not a `PipelineResult` field, because `PipelineResult` is one ticket. The "true" basis (GR1 re-run on true labels, holdout only) is S1's to implement (RC8).
- **GateDecision** `status` ("Auto-Draft Ready" | "Escalate"), `reasons: List[Reason]` (empty iff Auto-Draft Ready).
- **DraftResult** `draft: Optional[str]`, `language`, `cited_ids`, `claims`, `valid`, `outcome` ("ok" | "needs_details" | "not_covered" | "model_unavailable" | "validation_failed"), `attempts`, `reasons`. `needs_details` = vague ticket, the draft asks for specific details, console label "Needs more info" (may cite no ticket). `not_covered` = clear ticket that past answers don't cover: no draft, reason GR4, escalates (Stream 4 decision S4-D3). On `validation_failed` (GR5) only, `rejected_draft` holds the last rejected draft and `rejected_errors` its validator errors, for the console to show under the Escalate badge with a "Needs review" tag (issue #2). `draft` stays None, so the ticket still counts as "no draft shown". `rejected_draft` is None when the rejected draft failed V12 (echoed injection) or V13 (personal data).
- **PipelineResult** `ticket`, `subject_display` ("(no subject)" when blank), `triage`, `retrieval`, `gate` (final), `draft`, `draft_note` (why no draft), `timings_ms` per step, `total_ms`, `caveat`, `to_dict()`. Covers every console field in the brief.

### Split (Stream 1)
- `load_split()` returns `(kb_train, holdout)`: lists of dicts built from `data/processed/kb_train.csv` and an inference-only read of `data/processed/test.csv`. If the processed files are missing, the split is generated from the local raw CSV, or Hugging Face when allowed. Shuffle: `df.sample(frac=1.0, random_state=42).reset_index(drop=True)`; split `iloc[:int(n*0.8)]` = kb_train, the rest = holdout. Ids `f"TKT-{i:05d}"`, `i` from 0 (first id `TKT-00000`) over the shuffled frame. The source order must match before ids can be compared with the brief.
- kb_train rows: `ticket_id, subject, body, answer, type, queue, priority`. Holdout rows handed to inference: `ticket_id, subject, body` ONLY. No answer, type, queue or priority column (NV1). Labels for scoring come from an S1-only function, never from `load_split`.
- `load_holdout_labels()` is only for the evaluation score phase and reads `ticket_id, type, queue, priority`; it does not read holdout answers.
- `split_hash()` returns the manifest-verified SHA-256 digest of ordered train and holdout ids; artifacts (index, model) record it. File counts, unique ids, train/holdout disjointness and manifest hash are checked when the split is loaded.
- **Source (settled, item 13):** `data/raw/tickets.csv` is `aa_dataset-tickets-multi-lang-5-2-50-version.csv` from the HF repo, 28,587 rows. `split.load_raw()` downloads only that file. Ticket ids therefore differ from a team that ran the brief's `load_dataset()` snippet unchanged (61,765 rows across three CSVs); say so in the README.
- Split loading uses pandas and the repository's existing split/manifest helpers.

### Error behaviour
- Non-str subject or body (None, or float NaN as pandas gives for empty cells) counts as empty: `clean` returns `""`, `pipeline.run` never raises. On GR7 the reasons already collected are kept and GR7 is appended (FR-E1).
- Subject `None`/`""`/whitespace and body `None`/`""` never crash any function. Empty body leads to GR6 (and usually GR3).
- Stream functions (`triage`, `retrieve`, `draft`) may raise on a real internal error. Only `pipeline.run` catches (GR7). `pipeline.run` never raises.
- `draft` never raises for an LLM outage. It returns `outcome="model_unavailable"`, `draft=None` and informational reason `MODEL_DOWN` ("write the reply yourself"). That is NOT an escalation: badge, triage and precedents still show with "No draft available" (FR-C7). The console offers a button "Insert ask-for-details template" that inserts `generator.ask_details_template(language)` (fixed, fact-free, en/de) for the agent to edit (Stream 4 decision S4-D1).
- `draft` retries validation once. If it still fails it returns `outcome="validation_failed"`, `attempts=2`; `finalize` turns that into GR5.
- The validator rejects; it never silently edits (FR-V1).

## Gate rules: who produces each reason

| PRD | PLAN | Rule | Produced by | Runs in |
|---|---|---|---|---|
| GR1 | R1 | `p_high >= tau_gr1` AND `p_incident >= tau_gr1` (brief; mandatory). `GR1_FLOOR` is a PLACEHOLDER; S2 sets it by kb_train CV (FR-E5). AND of two floors vs the product `p_high * p_incident` is an open team choice | S2, in `gate()` | gate |
| GR2 | R2 | `conf_overall` below threshold | S2, in `gate()` | gate |
| GR3 | R3 | no close precedent | S3 sets `retrieval.gr3`; S2 also compares top similarity to `tau_retrieval` | gate |
| GR4 | R4 | unsupported ask (refund, SLA, legal ...) | S4 detector, passed as `extra_reasons` | gate |
| GR5 | (PLAN item 5: zero citations, discard) | validator failed twice, or fail-closed: outcome unknown, outcome ok but `valid` False or `draft` None, or no citation, a cited id not in the retrieved ids, or a cited id with similarity below `tau_retrieval` (G3c); on GR5 the pipeline drops the draft text and sets `draft_note` | S4 sets `outcome`; S2 `finalize()` checks and makes the reason | finalize |
| GR6 | none | body too thin | S2, in `gate()` | gate |
| GR7 | none | unhandled error | S5, in `pipeline.run` | pipeline |
| GR8 | none | prompt-injection pattern | S4 detector, passed as `extra_reasons` | gate |

`finalize` takes `retrieval` so it can check citations itself (NV6); without it any citation fails closed. It returns reasons that are a superset of the input, and a status never softer (NV8, FR-E3). Anything the LLM says cannot change the status. Reasons run in fixed order (FR-E1).

## Shared conventions
- `ticket_id`: `TKT-xxxxx`, five digits, from the brief's snippet (`f"TKT-{i:05d}"`). Citations in drafts are `[TKT-xxxxx]`. Every cited id must have been retrieved for this ticket (NV6).
- Language codes: `"en"`, `"de"`, `"unknown"`. Detected from subject+body only, never the dataset's `language` column (FR-T2). `language_override` lets the operator pick when unclear (FR-G4).
- Subject may be None, `""` or whitespace. Console shows `(no subject)`.
- Status strings, exactly: `"Auto-Draft Ready"`, `"Escalate"`. The console may display "Escalate to On-Call Engineer" but the value stays `"Escalate"`.
- Reasons are `{code, message}`. Probabilities and similarities are floats in 0..1.
- No function takes or returns holdout answers/labels at inference. Stream 6 alone scores the holdout (it reads labels only via Stream 1's `load_holdout_labels()`, after predictions are written).
- Thresholds in `gate.py` are PLACEHOLDERS (0.45, 0.35 from PLAN). Stream 2 sets them on kb_train cross-validation only (FR-E5).

## Differences between PLAN.md, PRD and first_prompt.md — team to settle
1. **Gate timing.** PLAN: one gate before generation (R1-R4). PRD: GR5 and validation happen after the draft. Here: `gate()` before, `finalize()` after, add-only. first_prompt has one `gate(triage, retrieval, draft)` call; this splits it.
2. **GR4 owner.** PLAN puts the regex in `gate.py`; first_prompt makes it a Stream 4 detector. Here: S4 detector, S2 gate consumes it.
3. **GR5 detector.** first_prompt lists `gr5_validator_failed_twice` as a Stream 4 detector. Here it is `DraftResult.outcome` + `attempts`, and `finalize` raises the reason. Dropped a function.
4. **Gate inputs.** first_prompt `gate(triage_result, retrieval_result, draft_result)`. Here `gate(ticket, triage, retrieval, extra_reasons, thresholds)`: adds ticket (GR6), detector reasons (GR4/GR8), sliders.
5. **Retrieval field names.** first_prompt `results[{ticket_id, similarity, snippet, answer}]`; PLAN `resolution`. Here `answer` (and `snippet`).
6. **Return shape.** PLAN/first_prompt return dicts; here frozen dataclasses with `to_dict()`.
7. **Language.** PLAN does it in preprocess; first_prompt puts language fields in `triage()`. Here it is in `triage()` output, plus `"unknown"` and `language_override` (new).
8. **Thresholds.** PLAN hard-codes 0.45 and 0.35; PRD/first_prompt say set by CV on kb_train. Here: constants marked PLACEHOLDER.
9. **GR3 definition.** PLAN: top-1 cosine < 0.35. PRD: below floor or fewer than 3 usable precedents. Retriever owns the PRD form; gate adds the cosine check.
10. **Model-down.** PRD FR-C7: badge and precedents show, no escalation. PLAN: template fallback inside the generator. Here (Stream 4 decision S4-D1): no auto-filled draft; `outcome="model_unavailable"` is not an escalation; the console offers `ask_details_template()` behind a button.
11. **Escalated tickets get no draft** (PLAN flow; PRD FR-C5 only needs the reason shown). Open: should the console offer a draft anyway?
12. **PII mask.** PLAN: in the generator, in MVP. PRD: bonus SC7 / Q10. Not an interface; internal to Stream 4.
13. **Data source.** Settled: the single HF file `aa_dataset-tickets-multi-lang-5-2-50-version.csv` (28,587 rows), not the 61,765-row `load_dataset()` train split. See `split.HF_FILE`.
14. **Module layout.** PLAN fixes six modules; first_prompt does not. Here: PLAN's layout, as stubs.

## Replacing a stub
Keep the signature and the field names. Change types only together, in this file and `src/interfaces.py`. Run `python3 -m unittest discover -s tests -v` before you push. Update `docs/foundation` as the pre-push hook requires.
