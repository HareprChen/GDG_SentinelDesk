# SentinelDesk

SentinelDesk is a support-ticket triage, retrieval, and grounded-reply pipeline.

## Honest-metrics caveat

Labels are loose (39% are 'high') and the data looks templated. Scores describe agreement with this file, not real-world triage.

## Evaluation

Run the offline adversarial evaluation:

```bash
python3 eval/eval_generator.py
```

## Console

Install the console dependencies and start the Streamlit demo:

```bash
pip install -e ".[console]"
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
