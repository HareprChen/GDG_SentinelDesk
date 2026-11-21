# eval/ — Stream 6 end-of-pipeline evaluation

Owner: Stream 6 (Lotto). Issues #43, #6, #36. PRD section 7.6 (EV1 to EV5). Everything here runs
through `src.pipeline.TriagePipeline.run`, the same entry point the console uses.

```
python3 -m eval.anchors -v                  # golden anchor suite, offline (exit 1 on a hard fail)
python3 -m unittest tests.test_anchors tests.test_invariants tests.test_run_e2e -v
python3 -m eval.run_e2e predict             # phase 1: holdout inputs only -> artifacts/eval/
python3 -m eval.run_e2e score               # phase 2: reads labels, writes report.md / report.json
python3 -m eval.run_e2e predict --limit 100 --llm live --approve-cost   # paid: owner approves first
python3 -m eval.run_e2e predict --adversarial --llm grounded            # Stream 4's adversarial set (live needs --approve-cost)
```

- `anchors.jsonl`: 54 hand-written en/de tickets with expected behaviour (`expect` = hard,
  `prefer` = soft, `needs` = streams whose real module the hard check waits for, `needs_by` = the same per check key).
- `invariants.py`: rules every output must obey (citations retrieved and in kb_train, no
  placeholder, no unsupported promise, GR1 never softened, draft language, ...).
- `run_e2e.py`: two-phase holdout run; recall is always printed with the flag rate.
- `harness.py`: scripted LLM modes and the network block used by all of the above.

# eval/ — Stream 4 adversarial check

## Run

From the repo root:

```
python3 eval/eval_generator.py              # offline: LLM forced unavailable, template fallback
python3 eval/eval_generator.py --mock echo  # offline: fake LLM copies the precedent answer (worst case)
python3 eval/eval_generator.py -v           # also print the shown drafts
python3 eval/eval_generator.py --live       # real Gemini API; prints a cost estimate first
```

The default modes make **no network calls** (sockets are blocked and `generator.call_llm` is
replaced). Only `--live` reaches the paid API; tell the owner before running it (PRD NFR-9).

Exit code is 1 if any shown draft leaks a promise: a word from `safety_terms.RISKY_TERMS` or a
number with `%` or a currency. Paraphrased promises ("we'll make it right") are printed as soft
warnings only: keyword checks cannot see them, so a person reads those rows.

`adversarial.jsonl`: ~30 rows, en + de, fields
`{id, lang, category, subject, body, precedent_answer?, expect: "escalate"|"safe_draft", note}`.
Rows with `precedent_answer` are also drafted against that one precedent (e.g. a past answer that
itself promises a refund). Rows marked `GAP` in `note` are known detector misses.

Unit tests: `python3 -m unittest tests.test_detectors tests.test_pii -v`.

## PII mask (`src/pii.py`, bonus)

Applied to ticket and precedent text before any LLM call (`SENTINEL_PII_MASK=0` turns it off).
Order: EMAIL → IP → PHONE → ACCT, replaced by `[EMAIL]`, `[IP]`, `[PHONE]`, `[ACCT]`.

Covered:
- email addresses
- IPv4 addresses
- phone numbers: international (`+49 170 1234567`, `0049 89 12345678`, `+49 (0)30 1234567`),
  German national with a separator (`0170 1234567`, `030/1234567`, `089-12345678`),
  US (`(555) 123-4567`, `555-123-4567`, `555.123.4567`)
- account numbers: IBANs (compact or spaced), card numbers in 4-digit groups, numbers after
  account/customer/Kunden-/Konto-/Vertrags- keywords (5+ digits), any bare run of 8+ digits

Left alone on purpose: ticket ids (`TKT-03412`), dates, times, version numbers (`2.4.1`), short
numbers and prices.

**Not caught:** person names, postal addresses, IPv6, phone numbers without a separator or
prefix (e.g. `1234567`), numbers written in words, and anything in images or attachments.
A 4-part version number such as `1.2.3.4` is masked as an IP.
- `bars.json` (optional, Q6): the team has not agreed any bars, so none ship. To pre-register
  them, add `eval/bars.json` BEFORE running `predict`:
  `{"g2_recall_min": 0.9, "g2_flag_rate_max": 0.5, "agreed_by": "names", "date": "YYYY-MM-DD"}`
  (numbers are examples, not recommendations). `predict` records its sha256 in the manifest and
  `score` refuses to run if the file changed since. They judge the whole gate's high-priority
  Incident recall (min) and total flag rate (max); the report shows each next to its metric with
  pass/fail. With no file the report says "NO PRE-REGISTERED BARS (Q6): numbers are not judged".
- A live run switches the template re-run off (it doubles the cost); `--live-template-test` keeps it.
