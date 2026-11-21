<!-- produced-by: challenger (recorded by scribe) | stage: 1 | date: 2026-11-21 -->
# Challenger review: Stage 1 drafts

Status: offers only. Nothing in this review is decided. Each item is for the team to accept or reject.

## Problem definition

Other framings to consider:
- **Judge-visible trustworthiness.** Judges type unseen and adversarial tickets. No candidate problem names them.
- **Asymmetric cost of being wrong.** A missed outage and an invented promise are both costs. Treat them as one safety-gate problem.
- **Label noise.** The dataset shows 39% high. Label noise may be the problem itself.

Candidate A is mostly "absence of our solution". Its cost ("on-call not told for hours") is the brief's claim, not something observed. A's customer-cost evidence line is really C's.

A spans four groups plus classify, escalate and draft. B is the one the 6-hour build can actually serve.

## North Star

- The thesis reads as a real-product bet. In a judged hackathon, "refuses honestly, shows doubt" may lose to a fluent, accurate demo.
- The "who" tension is framed fairly. "Serve three through her" is asserted, not shown. Judges are missing as a "who".
- Recall ≥ 0.95 on loose labels likely needs flagging far above 17%. That undercuts auto-draft. Say whether recall is measured against the predicted-label gate or against the brief's metric.
- Missing from the North Star:
  - latency ceiling
  - demo robustness (offline fallback, pre-warmed index, LLM outage)
  - prompt-injection and adversarial principle
  - tie to scoring (no Macro-F1 target)

## Assumptions

- A1 is cheap to test, so it may not be the riskiest assumption.
- Cases to test:
  - A5: build all four groups in 6 hours.
  - A2: adversarial live tickets, and untested German.
  - A13: API latency and availability during a live demo.

## Jobs

- J7 and J6 read as component names, not jobs.
- J5: the ops lead is not in the demo.
- J8 is unserved. Intelligence-map step 19 says "not here".
- J3 is served only by a badge string.
- PII mask, latency panel and R3/R6 gate rules have no job.

## AI architecture

- Strongest 6-hour alternative: R1, plus a calibrated TF-IDF linear classifier, BM25, and a template or constrained LLM draft. Spend the saved hours on the adversarial set and demo hardening.
- Over-engineered: 8 components with separate evals, FAISS plus PII mask, and a 130-call eval.
- Under-protected:
  - Near-duplicate templated rows across the train/test split. This leakage may inflate recall and precedent-found.
  - A real id attached to an unrelated precedent passes. Add a similarity floor.
  - Prompt injection: the ticket body goes straight into the prompt, and the validator is regex-only. Paraphrased promises slip through.
  - PII is a bonus only, though every ticket goes to a hosted LLM.

## Three questions for the team

1. Optimise for the judges' scores, for a real product, or for both? What is cut when they conflict?
2. Which single who and problem (A, B or C) does the 6-hour MVP serve? What is the cut order if hour 4 slips?
3. What recall-versus-escalation-share trade-off is accepted? This must be written before the spike. Is escalation share shown to judges?
