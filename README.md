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
