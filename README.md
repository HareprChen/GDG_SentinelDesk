# SentinelDesk

SentinelDesk is a support-ticket triage, retrieval, and grounded-reply pipeline.

## Quickstart and integration status

Streams 1, 2, 4, 5 and 6 are wired through `src.pipeline.TriagePipeline`. **Stream 3 is
still pending PR #69:** the retriever on this branch returns development fixtures, not real
historical evidence. The complete product is not demo-ready until that PR lands and its index
is built. Do not use the development output as a customer reply or report it as real metrics.

Needs Python 3.11+. Clone the repository, then install the existing pins:

```bash
git clone https://github.com/lottooooo/GDG_SentinelDesk.git
cd GDG_SentinelDesk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[data,console,dev]" -r requirements.txt
python scripts/train.py --triage-only
```

The preparation command downloads the canonical dataset if needed, verifies the frozen split,
and trains all three calibrated classifier heads using only `kb_train`. It does not score the
holdout or call Gemini. Re-running verifies and reuses the same split. `--triage-only` explicitly
leaves retrieval unfinished; the default command refuses to claim success while its builder
is absent.

After the teammate's retrieval PR is merged, install its documented retrieval dependencies and
run the full preparation command (which calls the stream's `build()` API):

```bash
python scripts/train.py
python -m src.demo_bundle check
```

For live drafting, copy `.env.example` to `.env` and set `GEMINI_API_KEY` locally. `.env` is
git-ignored. The model defaults to `gemini-2.5-flash`; override it with `SENTINEL_MODEL` in the
shell before launching. Ticket text and retrieved answers are sent to Gemini when generation
runs; see `src/pii.py` for the optional masking configuration. No reply is sent to a customer.

Launch with `streamlit run app.py`. Select a reply language when detection is uncertain.
Every draft is marked as unsent. Missing/invalid reports and reports produced with stub streams
are not displayed as holdout metrics. The development console can still be opened while
retrieval is pending, but `demo_bundle check` fails until real retrieval is available.

The console, evaluation and demo rehearsal use the same `TriagePipeline`. See
[the demo runbook](docs/launch/demo_runbook.md) for the timed script and rehearsal checklist.

Run `python -m pytest -q` after preparing the split. Some existing contract tests assume the
untrained classifier and fail when its artifact is present; test classifier quality separately
with the trained model and S6 evaluation. Do not change gate thresholds to satisfy stub tests.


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

The report is `artifacts/eval/report.md`; `eval/README.md` explains each section. While retrieval
is stubbed, reports are development diagnostics, not product quality measurements. Other offline checks:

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

Install dependencies and prepare any model/data artifacts before the demo. Then start the app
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
The app warns when the trained triage model or pre-built retrieval index is absent and a
development fallback is in use. The prebuilt model/index bundle depends on #35 and must be
prepared before an offline demo can use real trained artifacts.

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
