# SentinelDesk

**AI support-ticket triage that knows when to hand off to a person.**

**[Project page and interactive demo →](https://hareprchen.github.io/GDG_SentinelDesk/)** · [Pitch deck](https://hareprchen.github.io/GDG_SentinelDesk/slides/)

SentinelDesk reads an incoming support ticket, predicts its type, queue and priority, finds
similar tickets that were already resolved, and drafts a reply that cites those past answers.
Before any draft is written, an escalation gate checks eight safety rules. If any of them fires,
the ticket goes to an on-call engineer instead. Nothing is ever sent to a customer automatically.

Built by a team of five at a Google Developer Groups (GDG) hackathon, November 2026.

| Triage and escalation decision | Retrieved precedents |
|---|---|
| ![Triage view](docs/images/console-triage.jpg) | ![Evidence view](docs/images/console-evidence.jpg) |

## How it works

```mermaid
flowchart LR
    T[Ticket<br/>subject + body] --> C[Triage<br/>type · queue · priority<br/>+ language]
    T --> R[Retrieval<br/>top-5 similar<br/>resolved tickets]
    C --> G{Escalation gate<br/>GR1–GR8}
    R --> G
    G -- safe --> D[Grounded draft<br/>Gemini, cites ticket IDs]
    D --> V{Validator}
    V -- valid --> A[Auto-Draft Ready<br/>for human review]
    G -- rule fired --> E[Escalate to<br/>on-call engineer]
    V -- invalid twice --> E
```

| Step | What it does | Code |
|---|---|---|
| **Triage** | TF-IDF (word 1–2 grams + char 3–5 grams) into one calibrated `LinearSVC` per label. Language detection with `lingua`, word-list fallback. | [`src/triage.py`](src/triage.py), [`src/classifier.py`](src/classifier.py) |
| **Retrieval** | `multilingual-e5-small` embeddings and exact cosine search over the training split only. | [`src/retriever.py`](src/retriever.py), [`src/rag_index.py`](src/rag_index.py) |
| **Escalation gate** | Rule engine with eight rules, from high-priority incidents to prompt injection. A failure anywhere in the pipeline escalates (fail closed). | [`src/gate.py`](src/gate.py) |
| **Grounded reply** | Gemini drafts an English or German reply from the retrieved answers only. Every claim must cite a ticket ID, and policy, price, SLA or legal promises are refused. | [`src/generator.py`](src/generator.py), [`src/validator.py`](src/validator.py) |
| **Console** | Streamlit operator view: decision, reasons, confidence, evidence, draft, latency and session escalation metrics. | [`app.py`](app.py), [`src/ui.py`](src/ui.py) |

### Escalation rules

| Rule | Fires when |
|---|---|
| GR1 | The ticket is likely a **high-priority incident** (P(high) and P(Incident) both ≥ 0.35) |
| GR2 | The classifier's overall confidence is **below 0.35** |
| GR3 | Fewer than 3 precedents, or the best match is **too weak** (similarity < 0.35) |
| GR4 | The customer asks for something the past answers **don't support** (refund, SLA, legal…) |
| GR5 | The draft **fails validation twice** (uncited or unsupported claims) |
| GR6 | The ticket has **too little text** to act on |
| GR7 | Any **system error** in the pipeline |
| GR8 | The ticket looks like a **prompt-injection** attempt |

## Results

Measured with 3-fold out-of-fold cross-validation on the 22,869-ticket training split. The
holdout split was never used to tune anything.

| Label | Macro-F1 | Accuracy |
|---|---|---|
| Type (4 classes) | 0.854 | 0.850 |
| Queue (10 classes) | 0.544 | 0.555 |
| Priority (3 classes) | 0.563 | 0.592 |

The GR1 and GR2 thresholds were picked from threshold sweeps on the same out-of-fold
predictions. At 0.35 / 0.35, the gate sends 50% of tickets to a person and catches **86% of
true high-priority incidents** (GR1 alone: 81% recall, up from 57% at the 0.5 placeholder).

**Caveat:** Labels are loose (39% are 'high') and the data looks templated. Scores describe agreement with this file, not real-world triage.

## My contribution

I owned **Stream 2: Triage & Escalation Gate**:

- Built and trained the calibrated triage classifier, and compared models in a spike (LinearSVC
  beat logistic regression on every label and trained about 6× faster).
- Added language detection with `lingua` and a word-list fallback, plus a check that the draft
  is in the ticket's language.
- Wrote the gate rule engine (GR1, GR2, GR3, GR6), including the handling of thin tickets and
  empty subjects.
- Ran the out-of-fold threshold analysis the team used to set GR1 and GR2 to 0.35.

## Team

Harper Chen, Lotto Tsao, Michael Asefon, Coco Leung, Prabesh Nepal, with AI pair-programming
(Claude). Full history is in the commit log.

## Run it

Requires Python 3.12+ (the pinned RAG dependencies need it) and a few GB of disk for packages,
data and embedding weights.

```bash
git clone https://github.com/HareprChen/GDG_SentinelDesk.git
cd GDG_SentinelDesk
python -m venv .venv && source .venv/bin/activate
pip install -e ".[data,console,dev]" -r requirements.txt -r requirements-rag.txt

python scripts/train.py          # download data, freeze split, train classifier, build index
python -m src.demo_bundle check  # confirm every artifact the demo needs is present
streamlit run app.py
```

For live drafts, copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Without a key, triage,
the gate and the precedents still work, and the console offers a reply template instead.
Add `SENTINEL_OFFLINE=1` to run the demo with no network access at all.

**Tests** use synthetic fixtures, so they need no dataset, model or API key:

```bash
python -m pytest -q
```

**Evaluation** writes predictions first and scores labels second, so holdout labels never
reach the model:

```bash
python -m eval.run_e2e predict && python -m eval.run_e2e score
python -m eval.anchors -v        # 54 hand-written English/German golden tickets
```

## Dataset

One file from [Tobi-Bueck/customer-support-tickets](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets)
(CC BY-NC 4.0): `aa_dataset-tickets-multi-lang-5-2-50-version.csv`, 28,587 English and German
tickets, shuffled with `random_state=42` and split 80/20 into 22,869 training and 5,718 holdout
tickets. The other files in the dataset repo were left out because they duplicate this one
or use a different label scheme. See [`docs/dataset.md`](docs/dataset.md).

## More docs

- [`docs/systems/`](docs/systems/): one page per module (contracts, rules, limits)
- [`docs/interfaces.md`](docs/interfaces.md): the shared data contract between modules
- [`docs/demo-runbook.md`](docs/demo-runbook.md): timed live-demo script
- [`docs/deploy-cloud-run.md`](docs/deploy-cloud-run.md): deploy to Google Cloud Run
- [`site/`](site/): the project page with a demo of recorded pipeline outputs, live at [hareprchen.github.io/GDG_SentinelDesk](https://hareprchen.github.io/GDG_SentinelDesk/)
- [`slides/`](slides/): the pitch deck, live at [/slides/](https://hareprchen.github.io/GDG_SentinelDesk/slides/)
