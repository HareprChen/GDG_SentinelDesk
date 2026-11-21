# SentinelDesk

SentinelDesk is a support-ticket triage, retrieval, and grounded-reply pipeline.

## Quickstart and integration status

All streams use `src.pipeline.TriagePipeline`, including Stream 3's persisted multilingual
retrieval. Prepare the real classifier, retrieval index and cached weights before a demo.
Missing or invalid retrieval artifacts cause GR7 escalation with no precedents or draft;
there is no placeholder fallback.

Use Python 3.12+ for the pinned RAG dependencies and allow several GB for packages, data and
embedding weights. Clone the repository and prepare the artifacts while online:

```bash
git clone https://github.com/lottooooo/GDG_SentinelDesk.git
cd GDG_SentinelDesk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[data,console,dev]" -r requirements.txt
python -m pip install -r requirements-rag.txt
python scripts/train.py
python -m src.demo_bundle check
```

The preparation command downloads the canonical dataset if needed, verifies the frozen split,
trains all three calibrated classifier heads using only `kb_train`, and calls the retrieval
`build()` API. The first retrieval build downloads the pinned multilingual E5 weights. It does
not score holdout labels or call Gemini. Re-running verifies and reuses the same split.
`--triage-only` skips retrieval and explicitly reports partial preparation. To rebuild only
retrieval after preparing the split, run `python -m src.retriever build`.

For live drafting, copy `.env.example` to `.env` and set `GEMINI_API_KEY` locally. `.env` is
git-ignored. The model defaults to `gemini-2.5-flash`; override it with `SENTINEL_MODEL` in the
shell before launching. Ticket text and retrieved answers are sent to Gemini when generation
runs; see `src/pii.py` for the optional masking configuration. No reply is sent to a customer.
With retrieval prepared, an absent key withholds the draft while keeping triage and precedents.

Launch with `streamlit run app.py`. Select a reply language when detection is uncertain.
Every draft is marked as unsent. Missing/invalid reports and reports produced with stub streams
are not displayed as holdout metrics. The console can open without artifacts, but tickets
escalate through GR7 when retrieval is unavailable and `demo_bundle check` fails.

The console, evaluation and demo rehearsal use the same `TriagePipeline`. See
[the demo runbook](docs/launch/demo_runbook.md) for the timed script and rehearsal checklist.

Run `python -m pytest -q` after installing the base project/test dependencies. Contract tests
supply scoped fixtures, so no dataset, saved model/index, embedding weights or RAG dependencies
are needed. Real retrieval evaluation and the opt-in embedding smoke require prepared artifacts.
Do not change gate thresholds to satisfy fixture tests.

## Dataset

We use one file from [Tobi-Bueck/customer-support-tickets](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets):
`aa_dataset-tickets-multi-lang-5-2-50-version.csv`, the brief's recommended file. It has
28,587 rows (sha256 `f187c090e59581c2bbf3aa1377c8db4dd647464ecf2ae51bf8966e42e0ed6bc0`). With
the brief's shuffle (`random_state=42`) and 80/20 split, that gives 22,869 `kb_train` and 5,718
holdout tickets.

We do not use `load_dataset("Tobi-Bueck/customer-support-tickets")`, the brief's quick-start
snippet. Its `train` split joins all three CSVs in the repo (61,765 rows, the brief's "~61,800"):

| File | Rows | Why it is left out |
|---|---|---|
| `dataset-tickets-multi-lang-4-20k.csv` | 20,000 | 8,395 bodies are exact copies of bodies in the file we use, so near-twins would sit on both sides of the split |
| `dataset-tickets-german_normalized_50_5_2.csv` | 13,178 | No `answer` or `type` column, priorities include `critical` and `very_low`, and 42 queues instead of 10 |

So our `TKT-xxxxx` ids and metrics are not directly comparable with a team that ran the snippet
unchanged. `python -m src.sentineldesk.split` downloads only our file when `data/raw/tickets.csv` is
missing, and rejects a cached copy of the 61,765-row mix.

## Honest-metrics caveat

Labels are loose (39% are 'high') and the data looks templated. Scores describe agreement with this file, not real-world triage.

## Evaluation

After all real artifacts are available, write predictions first and score labels second:

```bash
python -m eval.run_e2e predict
python -m eval.run_e2e score
```

The report is `artifacts/eval/report.md`; `eval/README.md` explains each section. Reports from
stub classifiers or synthetic test fixtures are development diagnostics, not product quality
measurements. Other offline checks:

```bash
python3 -m eval.anchors -v          # 54 hand-written en/de golden tickets
python3 eval/eval_generator.py      # Stream 4's adversarial set
python3 -m eval.rehearse_demo       # the live-demo tickets, twice (see the demo runbook)
```

## Console

Complete the preparation above, then start the Streamlit demo:

```bash
streamlit run app.py
```

Enter an optional subject and the ticket body, then submit it to run the pipeline.
The result panel shows triage labels and confidence, the escalation badge and reasons,
retrieved precedent IDs/similarities/snippets, any validated draft and citations, detected
language, and per-ticket latency.
The console also keeps an in-memory session escalation share and groups escalated tickets by
reason and queue. Operator type/queue/priority overrides change only the displayed labels; they
are not saved and do not alter the escalation decision. Holdout shares appear after a scored
holdout evaluation report is available.

### Offline demo

Complete the Console setup above while online, including the RAG dependency installation
and index build. Keep `data/processed/`, `artifacts/retrieval_index.npz`, and the downloaded
embedding weights in `artifacts/models/` on the demo machine. Then start the app
with external data and model access disabled:

```bash
SENTINEL_OFFLINE=1 streamlit run app.py
```

To prepare for venue Wi-Fi failing, pack the dataset, split and artifacts on a connected machine
and restore them on the demo machine. `unpack` checks every file's SHA-256 before writing it.
The bundle contains the CC-BY-NC-4.0 dataset: never commit it.

```bash
python -m src.demo_bundle pack sentineldesk-demo-bundle.tar.gz
python -m src.demo_bundle unpack sentineldesk-demo-bundle.tar.gz
python -m src.demo_bundle check
```

`check` lists what the demo will load (and what is missing), then runs one ticket through the
pipeline with the model off.

In this mode, missing local datasets fail explicitly instead of falling back to a remote
download; generation and the promise judge do not contact an external model. If the model is
unavailable during normal operation (no key, network down, or no answer within the 8-second
timeout and one retry), the ticket's triage, escalation decision and retrieved precedents remain
visible with "No draft available: model unavailable", and an "Insert ask-for-details template"
button fills a fixed reply for the operator to edit. A draft that fails validation is withheld
and escalated (GR5).
The app warns when an artifact is missing. Triage still has a development fallback when its
trained classifier is absent. **Retrieval has no development fallback:** a missing, corrupt,
or stale index (or unavailable local embedding weights) causes GR7 escalation with no
precedents or draft. `SENTINEL_OFFLINE=1` does not create an index or replace missing weights.
Build retrieval before the demo; if using a custom `SENTINEL_RAG_INDEX` or
`SENTINEL_RAG_MODEL_CACHE`, use the same settings during preparation and serving.
A fully trained triage demo additionally requires the classifier artifact (#35).

### Google Cloud deployment

For a quick hosted demo, deploy the Streamlit container to Cloud Run. See
[`docs/deploy-cloud-run.md`](docs/deploy-cloud-run.md) for setup, Secret Manager configuration,
and artifact, privacy, and ephemeral-session limitations.

Run the offline pipeline latency benchmark (20 calls by default; a fake model response ensures
the draft validation path is included without external API calls):

```bash
python3 -m eval.benchmark_pipeline
```

It reports end-to-end and per-step p95 timings and exits unsuccessfully if the end-to-end p95
is 8 seconds or more. This measures local pipeline overhead; it does not represent live LLM
latency.

Generate the holdout share panel data only through the two-phase evaluation:

```bash
python3 -m eval.run_e2e predict
python3 -m eval.run_e2e score
```

## Tests without model downloads

The normal suite uses explicit synthetic retrieval fixtures for pipeline contract tests.
No dataset, saved index, embedding weights, or `sentence-transformers` installation is needed:

```bash
pip install -e ".[dev,console]"
pip install -r requirements.txt
python -m pytest -q
```

These fixture tests check pipeline wiring and safety rules, not semantic retrieval quality.
The retrieval persistence/ranking tests use a tiny deterministic encoder, while the
missing-index console test exercises the real fail-closed path. After the Console setup,
run the real-model smoke and artifact-backed anchor evaluation separately:

```bash
HF_HUB_OFFLINE=1 SENTINEL_RAG_SMOKE=1 python -m pytest tests/test_retriever_model.py -q
HF_HUB_OFFLINE=1 python -m eval.anchors
```
