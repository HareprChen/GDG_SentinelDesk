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
