# 🛡️ SentinelDesk — Autonomous Incident Triage & Grounded Resolution Copilot

> **Multilingual (EN/DE) ticket triage · Smart escalation · Precedent-grounded RAG replies — zero hallucinations by design.**

**Track:** Applied AI, NLP, RAG & Agentic Workflows · **Time budget:** 6 hours
**Dataset:** [`Tobi-Bueck/customer-support-tickets`](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets) (CC-BY-NC-4.0, ~61.8k tickets)

---

## 1. The Problem We're Solving

Enterprise helpdesks fail in two expensive ways:

| Failure Mode | Real-World Cost | SentinelDesk Answer |
|---|---|---|
| **Triage bottleneck** — a hospital VPN outage sits behind feature questions | Hours of delayed escalation, SLA breaches | Multi-task classifier + rule-based **Escalation Gate** fires in <100 ms |
| **LLM hallucination** — chatbots invent SLAs, integrations, refund policies | Legal/trust damage, unsafe instructions | **Precedent-grounded RAG**: every claim must trace to a cited historical `ticket_id`, else the system *abstains and escalates* |

Our thesis for the judges: **an AI copilot earns trust not by answering everything, but by knowing when NOT to answer.**

---

## 2. System Architecture

```
                         ┌────────────────────────────────────────────────┐
 Raw ticket              │                TriagePipeline                  │
 (subject?, body) ──────▶│                                                │
                         │ 1. Preprocess                                  │
                         │    · null-subject safe handling                │
                         │    · language auto-detect (en/de)              │
                         │    · PII masking (emails, phones, IPs, acct #) │
                         │                                                │
                         │ 2. Triage Engine (3 calibrated heads)          │
                         │    type · queue · priority + confidence        │
                         │                                                │
                         │ 3. Precedent Retriever (RAG)                   │
                         │    multilingual embeddings → FAISS top-5       │
                         │    {ticket_id, similarity, resolution}         │
                         │                                                │
                         │ 4. Escalation & Safety Gate  ◀── rules R1–R4   │
                         │    ┌──────────────┬─────────────────────────┐  │
                         │    │ ESCALATE 🚨  │ AUTO-DRAFT READY ✅     │  │
                         │    └──────────────┴───────────┬─────────────┘  │
                         │                               ▼                │
                         │ 5. Grounded Generator (LLM + fallback)         │
                         │    reply in user's language, cites [TKT-xxxxx] │
                         └────────────────────────────────────────────────┘
                                             │
                                             ▼
                              Streamlit Live Triage Console
```

### Component Design Decisions (and *why* — judges ask)

| Component | Choice | Why under a 6-hour clock |
|---|---|---|
| Triage classifiers | TF-IDF (word 1-2gram + char 3-5gram) → `LinearSVC` wrapped in `CalibratedClassifierCV` | Trains in <2 min on 50k rows, strong multilingual baseline, **calibrated probabilities make the confidence threshold actually meaningful** (an uncalibrated SVM score is not a probability) |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` | 384-dim, fast on CPU, **cross-lingual by construction** → German tickets retrieve English precedents for free (Bonus #1) |
| Vector store | FAISS `IndexFlatIP` (normalized → cosine) | Zero infra, exact search, 50k vectors is trivial |
| Generator | Gemini / any LLM API **+ deterministic template fallback** | Demo never dies: if the API is down or the key is missing, we stitch the top retrieved resolution into a templated grounded reply |
| UI | Streamlit | Judge-friendly: paste a ticket, see everything in one panel, built in <45 min |
| Orchestration | Single `TriagePipeline` class | UI, CLI, and evaluation script share one code path → what judges test live is exactly what we measured |

---

## 3. Escalation & Safety Gate (the differentiator)

Explicit, ordered, unit-tested rules — **not** vibes:

| # | Rule | Trigger | Badge Reason Shown to Operator |
|---|---|---|---|
| R1 | **Critical incident** | `priority == high AND type == Incident` | "🚨 High-priority incident → page on-call engineer" |
| R2 | **Low model confidence** | `min(conf_type, conf_queue, conf_priority) < 0.45` | "Classifier uncertain — human review" |
| R3 | **No historical precedent** | top-1 retrieval cosine `< 0.35` | "No grounded precedent — refusing to auto-draft" |
| R4 | **Unsupported commitments** | regex/keyword hit (refund %, SLA guarantee, legal, contract termination) with no matching precedent | "Request exceeds grounded policy scope" |

Thresholds are constants in `gate.py`, tuned on a KB-internal validation slice (never the holdout). The gate is a **pure function** → trivially unit-testable, and we show the tests to judges.

---

## 4. Grounding Contract (anti-hallucination)

The generator prompt enforces a hard contract:

1. Reply **only** using facts present in the retrieved resolutions.
2. Cite every borrowed fact as `[TKT-xxxxx]`.
3. Reply in the **detected ticket language** (en/de), regardless of precedent language.
4. If evidence is insufficient: output a polite deferral — *never invent pricing, SLAs, or integrations*.
5. Post-generation check: if the draft contains zero `[TKT-` citations → discard and escalate (belt *and* suspenders).

PII (emails, phone numbers, IPs, account numbers) is regex-masked **before** any text leaves the machine to an external API.

---

## 5. Data Discipline — Zero Leakage (fair-play rule #1)

```python
df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
df["ticket_id"] = [f"TKT-{i:05d}" for i in range(len(df))]
split = int(len(df) * 0.8)
kb_train_df = df.iloc[:split]   # classifiers train here; ONLY these answers are FAISS-indexed
test_df     = df.iloc[split:]   # holdout: labels & answers stripped before pipeline sees it
```

- Split is frozen to parquet in `scripts/train.py` — one source of truth.
- `evaluate.py` feeds the pipeline **only** `subject` + `body`; labels are compared after the fact.
- The FAISS index is built exclusively from `kb_train_df` — provable from one function.

---

## 6. Evaluation Protocol (what we report)

On the untouched 20% holdout:

| Metric | Why it matters |
|---|---|
| **Macro-F1** for `type`, `queue`, `priority` | Required; macro punishes ignoring rare classes |
| **High-Priority Incident Recall** | The metric that maps to "did we miss the hospital outage?" — our headline number |
| **Escalation precision/recall** vs. ground truth critical tickets | Shows the gate isn't crying wolf |
| **End-to-end p50/p95 latency** | Shown live in the UI per request |
| Confusion matrices | Honest error analysis — `queue` has many classes; we show where it confuses and why that's acceptable (adjacent queues) |

All reproducible via: `python scripts/evaluate.py --sample 2000`

---

## 7. Live Triage Console (judge demo surface)

Streamlit single-page app:

- **Input:** paste subject (optional) + body — judges type unseen tickets live.
- **Output panel:**
  - Predicted `type` / `queue` / `priority` chips + per-head confidence bars
  - ⏱️ end-to-end latency
  - **Escalation badge**: 🟢 `AUTO-DRAFT READY` or 🔴 `ESCALATE TO ON-CALL` + which rule fired
  - Top-5 precedents table: `ticket_id`, similarity, resolution snippet
  - Grounded draft reply (in the ticket's language) with highlighted `[TKT-xxxxx]` citations
- **Sidebar:** threshold sliders (τ_confidence, τ_retrieval) so judges can *watch the gate react live* — a memorable demo moment.

---

## 8. Repository Layout

```
sentineldesk/
├── README.md                 # this file
├── requirements.txt
├── src/
│   ├── data.py               # HF load, seed-42 split, TKT ids, parquet persistence
│   ├── triage.py             # 3 calibrated TF-IDF heads: fit / predict_proba
│   ├── retriever.py          # embed + FAISS build/query (KB split only)
│   ├── gate.py               # pure-function escalation rules R1–R4
│   ├── generator.py          # grounded LLM prompt + citation check + template fallback + PII mask
│   └── pipeline.py           # TriagePipeline: the one true orchestrator (+ timing)
├── scripts/
│   ├── train.py              # builds split, models, FAISS index → artifacts/
│   └── evaluate.py           # holdout Macro-F1, HP-Incident recall, latency report
├── tests/
│   └── test_gate.py          # unit tests for all 4 escalation rules + edge cases
├── app.py                    # Streamlit Live Triage Console
└── artifacts/                # (gitignored) models, index, parquet splits
```

---

## 9. Execution Timeline (6h, hard feature-freeze)

| Window | Deliverable | Exit Criterion |
|---|---|---|
| 0:00–0:45 | Repo scaffold, deps, data loaded, split frozen | parquet files exist; class-balance + null-subject stats printed |
| 0:45–2:00 | Triage engine + FAISS index | 3 heads trained w/ CV sanity scores; top-5 retrieval returns sane neighbors for 5 spot-check tickets |
| 2:00–3:30 | Gate + grounded generator + pipeline | `pipeline.run(ticket)` returns full result dict; gate unit tests green; DE ticket → DE grounded reply with citations |
| 3:30–4:30 | Holdout evaluation + Streamlit console | metrics table generated; UI renders full panel end-to-end |
| 4:30–5:15 | Edge cases & hardening | empty subject, gibberish input, adversarial "promise me a refund" prompt, API-key-removed fallback all handled |
| 5:15–6:00 | **Feature freeze** · README, demo script, rehearsal | 5-min demo run twice without touching code |

**Cut-line policy (pre-agreed):** if behind at 3:30 → drop threshold sliders; if behind at 4:30 → template-only generator (still grounded, still cited). The MVP contract (4 required deliverables) is never at risk.

---

## 10. Demo Script (5 minutes)

1. **(30s)** One-slide problem: missed outages + hallucinating bots.
2. **(60s)** Paste a German VPN-outage ticket → watch R1 fire: 🔴 escalation badge, on-call reason, no auto-reply. *"The system knows this is not its call."*
3. **(90s)** Paste an English billing question → 🟢 auto-draft, top-5 precedents, grounded reply citing `[TKT-xxxxx]`; click a cited ticket to show the actual historical resolution.
4. **(60s)** Adversarial test: *"Confirm I get a 100% SLA refund"* → R4 refusal + escalation. Cross-lingual: German ticket answered in German from English precedents.
5. **(60s)** Metrics slide: Macro-F1 ×3, **High-Priority Incident Recall**, p95 latency, leakage guarantees.

---

## 11. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| LLM API down/rate-limited during demo | Deterministic template fallback, tested cold |
| `queue` Macro-F1 modest (many classes) | Report honestly; headline HP-Incident Recall; show confusion between *adjacent* queues |
| Judges paste out-of-distribution garbage | R2/R3 abstain → escalation is the *correct* behavior, and we say so |
| Dataset download slow on venue Wi-Fi | Pre-download CSV + cached artifacts committed to a release asset |
| Leakage accusation | Split logic in one 10-line function; walk judges through it |

---

## 12. Bonus Features (only if ahead of schedule)

- ✅ **Cross-lingual precedent matching** — free from the multilingual embedding choice (in MVP).
- ✅ **PII guardrail** — cheap regex layer (in MVP).
- ⏳ **Burst/outage detection** — cosine-cluster the last N incoming demo tickets; banner "⚠️ Major Incident: 4 similar VPN-failure tickets in session" if ≥k near-duplicates. ~30 min; only after freeze criteria met.

---

## Setup & Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/train.py            # split + train + index  (~5 min CPU)
python scripts/evaluate.py         # holdout metrics report
streamlit run app.py               # live triage console
# optional: export GEMINI_API_KEY=...   (falls back to grounded templates if absent)
```

---

*Built in 6 hours. Grounded by design. Escalates when it should.*
