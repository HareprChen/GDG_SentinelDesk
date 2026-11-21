<!-- produced-by: witness-worker | unit: cp-1-observation-and-contextual-inquiry | date: 2026-11-21 | edited-by: witness-worker (verifier fixes) -->
# Dataset analysis: `data/raw/tickets.csv`

**Secondary evidence: artifact analysis of real customer messages. This is not an observation of a person.** Nobody was watched, interviewed or tested. Everything below is a count over a file, status *proposed* until the owner reads it and decides what it means.

Evidence rule the owner set in chat: "Dataset + brief". The tickets count as observation-like evidence and the challenge brief counts as the stakeholder brief. Interview-only checks stay open: hackathon, no access to users.

How it was made: `python3 -I`, stdlib `csv` only, `csv.field_size_limit(10**9)`, whole file read locally. No ticket text left the machine. The scripts are in the session scratchpad; the core is:

```python
import csv, collections as C
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open('data/raw/tickets.csv', newline='', encoding='utf-8')))
C.Counter(r['priority'] for r in rows)                       # distributions
C.Counter((r['type'], r['priority']) for r in rows)          # crosstabs
sum(r['priority']=='high' and r['type']=='Incident' for r in rows)   # escalation rule
sum(not r['subject'].strip() for r in rows)                  # empty subjects
```

Language-mismatch and answer-content figures use simple word lists and regexes (guesses, flagged below).

## 1. File versus the brief

| Item | Brief says | File has |
|---|---|---|
| Rows | ~61,800 | **28,587** (46% of the claim) |
| Size | ~26 MB to 53 MB | 25,996,354 bytes (about 26 MB). Matches the low end only |
| File name | `aa_dataset-tickets-multi-lang-5-2-50-version.csv` or the 20k subset | `tickets.csv`. Unknown which upstream file it is. Do not assume |
| Queues | "e.g." six: Technical Support, Product Support, Billing and Payments, Customer Service, IT Support, Sales and Pre-Sales | **10** queues. Four extra: Returns and Exchanges (1,437), Service Outages and Maintenance (1,148), Human Resources (576), General Inquiry (405) |
| Types | Incident, Request, Problem, Change | Same four. Matches |
| Priority | high, medium, low | Same. Matches |
| Language | "primarily en and de" | Only en and de. Matches |
| `version` column | not in the brief's schema | present: 400, 52, 51 (see section 6) |
| Columns | subject, body, answer, type, queue, priority, language, tag_1..tag_8 | Same, plus `version` |

Row count matters: the 80/20 split gives about 22,870 KB rows and 5,717 holdout rows, not ~49k and ~12k.

## 2. Distributions (n = 28,587)

| type | n | % |
|---|---|---|
| Incident | 11,466 | 40.1 |
| Request | 8,187 | 28.6 |
| Problem | 6,012 | 21.0 |
| Change | 2,922 | 10.2 |

| queue | n | % |
|---|---|---|
| Technical Support | 8,362 | 29.3 |
| Product Support | 5,252 | 18.4 |
| Customer Service | 4,268 | 14.9 |
| IT Support | 3,433 | 12.0 |
| Billing and Payments | 2,788 | 9.8 |
| Returns and Exchanges | 1,437 | 5.0 |
| Service Outages and Maintenance | 1,148 | 4.0 |
| Sales and Pre-Sales | 918 | 3.2 |
| Human Resources | 576 | 2.0 |
| General Inquiry | 405 | 1.4 |

| priority | n | % |
|---|---|---|
| medium | 11,515 | 40.3 |
| high | 11,178 | 39.1 |
| low | 5,894 | 20.6 |

| language | n | % |
|---|---|---|
| en | 16,338 | 57.2 |
| de | 12,249 | 42.8 |

### type x priority

| type | high | medium | low | % high |
|---|---|---|---|---|
| Incident | 4,931 | 4,373 | 2,162 | 43.0 |
| Problem | 2,351 | 2,422 | 1,239 | 39.1 |
| Request | 2,727 | 3,539 | 1,921 | 33.3 |
| Change | 1,169 | 1,181 | 572 | 40.0 |

### queue x priority

| queue | high | medium | low | % high |
|---|---|---|---|---|
| Technical Support | 4,900 | 2,536 | 926 | 58.6 |
| IT Support | 1,677 | 1,451 | 305 | 48.8 |
| Service Outages and Maintenance | 815 | 201 | 132 | 71.0 |
| Product Support | 1,554 | 2,640 | 1,058 | 29.6 |
| Billing and Payments | 852 | 1,334 | 602 | 30.6 |
| Customer Service | 805 | 1,966 | 1,497 | 18.9 |
| Returns and Exchanges | 307 | 599 | 531 | 21.4 |
| Sales and Pre-Sales | 161 | 425 | 332 | 17.5 |
| Human Resources | 55 | 235 | 286 | 9.5 |
| General Inquiry | 52 | 128 | 225 | 12.8 |

### The mandatory escalation rule (priority == high AND type == Incident)

- **4,931 of 28,587 tickets = 17.25%.** About 1 in 6 would go to a human on this rule alone, before any low-confidence or no-precedent escalation.
- By language: en 2,812 (17.2% of en), de 2,119 (17.3% of de). Same rate.
- Where they sit: Technical Support 2,560; Product Support 684; IT Support 620; Service Outages and Maintenance 436; Customer Service 228; Billing and Payments 214; Returns and Exchanges 117; Human Resources 31; General Inquiry 25; Sales and Pre-Sales 16.
- On a 5,717-row holdout that is roughly 985 forced escalations. The demo "Auto-Draft Ready" path covers at most about 83% of tickets, and less once confidence gates apply.

## 3. Missing subjects, lengths, duplicates, tags

- **Empty subjects: 3,838 = 13.43%.** en 2,607 (16.0% of en); de 1,231 (10.0% of de). Spread across types (Incident 1,515; Request 1,106; Problem 779; Change 438) and priorities (medium 1,537; high 1,523; low 778). So 1,523 high-priority tickets have no subject, and 1,515 Incidents have none.
- Empty by `version`: 400 is 12.5%; 52 is 16.5%; **51 is 0.0%**.
- Empty bodies: 0. Shortest body is 6 chars. 297 bodies are under 40 chars (for example "The platform remains non-operational.").
- **Body length (chars):** min 6, p25 219, median 386, mean 387, p75 551, p95 700, max 1,469. All short; no long email threads.
- **Answer length (chars):** min 0, p25 228, median 390, mean 387, p75 536, p95 679, max 1,006. **7 answers are empty** (rows 4957, 5382, 12164, 13379, 13652, 16597, 26523). A retrieval index must drop or flag these.
- **Exact duplicate bodies:** 28,585 unique of 28,587 (one pair). Duplicate answers: only the 7 empty ones repeat. Subjects: 24,749 unique including the empty one.
- **Near-duplicates (cheap check: first 100 normalised chars):** 27,622 distinct openers. The top opener repeats 9 times. Of 78 prefix groups with differing labels, 60 have differing priority: the same-looking opening can carry different labels. This is a weak test (shared "Dear Customer Support Team, I am writing to..." boilerplate), a guess not proof.
- **Tags:** tag_1 filled in 28,587 rows (100%); tag_2 28,574; tag_3 28,451; tag_4 25,529; tag_5 14,545; tag_6 5,874; tag_7 2,040; tag_8 565. No row has zero tags. 1,255 distinct tags. Top: Tech Support 16,505; IT 16,325; Performance 13,374; Feedback 7,937; Bug 7,492; Security 7,046; Feature 6,660; Documentation 6,167; Disruption 5,744; Outage 4,364; Network 3,693; Product 2,503; Recovery 2,494; Sales 2,432; Hardware 1,569; Billing 1,534. Tags are broad topic labels, not product or error identifiers.

## 4. Signs of synthetic or templated data

This lowers how much it counts as "real customer" evidence. Treat it as realistic-looking generated support text, which is a guess from the signs below, not a confirmed origin.

- **Placeholder tokens are in the text:** `<tel_num>` 10,791 occurrences, `<name>` 6,131, `<br>` 2,663, `<acc_num>` 2,613, `<Name>` 273, `<email>` 27. In bodies: 1,053 rows have a placeholder. In **answers: about 13,558 rows (47.4%)** carry a scrub token (verifier's count; my case-insensitive recount gives 13,569, 47.5%, so the two differ by a few rows over regex details). My first figure of 13,683 (47.9%) was too high because it also counted `<br>` and other tag-like strings. `<name>` alone is in 6,039 answers (21.1% of answers) against 6,131 occurrences in all text (occurrences, not rows). Answers also use `[Name]` and `Dear [Name]`. These are PII scrub tokens or template slots. Either way the model will learn and copy them, and a reply must not show `<name>` to a customer.
- **Templated openers:** "Dear Customer Support, I" 729; "Sehr geehrter Kundenservice, ich" 697; "Customer Support, I am" 601; "Dear Customer Support Team,\n\nI" 377; and more. Answers: "Thank you for" 1,444; "<name>, thank you" 1,372; "Sehr geehrter <name>," 530.
- **Literal `\n` strings** inside bodies (two characters), not real line breaks. Clean before display or embedding.
- **Generic business domains** repeat: SaaS platform, digital campaigns, investment analytics, smart medical devices. Very few concrete product names, error codes, IPs or versions.
- **Labels look weakly tied to text.** 39% of all tickets are "high". 43% of Incidents and 33% of Requests are high. Real queues rarely run this hot.
- **`version` column:** values 400 (18,599; 65.1%), 52 (9,119; 31.9%), 51 (869; 3.0%). Meaning is not documented here. Pattern in the data: version 51 has **0% empty subjects** and a much longer mean body (600 chars vs 356 for 400 and 430 for 52). The brief's file name contains "5-2-50", so a guess is that `version` is a generation batch or an upstream file tag, not a product version. **Unconfirmed.** Do not use it as a product-version feature without checking.

## 5. What `answer` looks like (grounded replies)

Counts over all 28,587 answers (regex, so approximate; multilingual words partly covered):

| Content in answer | rows | % |
|---|---|---|
| Asks the customer for more information ("please provide/send/share/confirm", "bitte ...") | 12,585 | 44.0 |
| Starts with thanks / greeting | 7,603 | 26.6 |
| Contains a `<tel_num>` placeholder (typically "call us at") | 10,397 | 36.4 |
| Says it will investigate/look into/work on it | 3,605 | 12.6 |
| Mentions the word "escalat..." | 222 | 0.8 |
| Mentions "policy" | 138 | 0.5 |
| States a number with hours/days/minutes | 98 | 0.3 |
| Mentions refund (31 English "refund" + 52 German "erstatt", no overlap) | 83 | 0.3 |
| Mentions guarantee | 30 | 0.1 |
| Contains a percent figure | 10 | 0.03 |
| Contains a currency amount | 2 | 0.007 |
| Mentions "SLA" | 0 | 0 |
| Contains a URL | 0 | 0 |
| Contains a ticket ID or number | 2 | 0.007 |

Reading: **answers are overwhelmingly generic.** Most acknowledge the issue, ask for details, and offer a call or an investigation. Concrete policies, prices, SLA terms, links and steps are almost absent. Only 98 answers state a time, 83 mention a refund, 2 give an amount.

What this means for the brief (the owner decides, these are proposals):
- A "grounded" reply can only be grounded in this: acknowledge, ask for details, promise follow-up. It cannot be grounded in real policy or fix steps, because the KB has almost none.
- The brief's fear (invented SLA refund guarantees) is checkable: "SLA" appears in 0 answers, so any SLA, price or percentage in a draft is by definition unsupported. A simple output check for numbers and "SLA/refund/guarantee" not present in the retrieved answers is feasible.
- Answers are about 387 chars, so a draft will also be short.
- Answers contain no ticket IDs, so ID citations come only from the brief's own `TKT-xxxxx` scheme.

## 6. Surprising things (each with numbers)

1. **Row count is 28,587, not ~61.8k.** (Section 1.)
2. **29.5% of "de" tickets have English bodies.** Word-list guess: 3,618 of 12,249 `language == de` rows read as English. 3,419 of the `de` rows have English answers (3,357 English body and English answer). Only one `en` row reads as German. So the `language` column is not a reliable truth for reply language; language detection on the raw text will disagree with the label about 1 in 8 of all rows (3,618 of 28,587 = 12.7%). The brief says "reply in the requester's native language", so the owner must choose whether to follow the text or the label.
3. **Ten queues, not six.** "Service Outages and Maintenance" is its own queue (1,148 rows; 71% high) and still only 436 of its rows are high Incidents. Most high-priority Incidents (2,560 = 52%) sit in Technical Support instead.
4. **Priority is loosely tied to type or content.** Requests are 33% high (2,727). 268 high-priority tickets are in Sales and Pre-Sales, Human Resources or General Inquiry. Of 3,706 tickets with outage/VPN/login/network-type words, 1,806 (49%) are high, 1,308 medium, 592 low. VPN alone: 83 tickets: 32 high, 40 medium, 11 low; 55 Incident, 19 Problem, 9 Request. **The brief's own example (VPN failure for hospital telemedicine) would have been labelled medium or low in 61% of VPN tickets here.**
5. **17.25% of all traffic hits the mandatory escalation rule.** (Section 2.)
6. **13.4% of subjects empty, 16.0% in English.** Version 51 has none, suggesting empties come from a specific batch.
7. **Answers hold almost no policy.** (Section 5.)
8. **47.4% of answers contain scrub tokens** (`<name>`, `<tel_num>`, `<acc_num>`, `[Name]`).
9. **Seven answers are empty**, and the rows would be retrieved as "precedent" with nothing to cite.

## 7. What this evidence cannot tell us

- How operators actually triage, what they ignore, or what workarounds they use. That needs a person watched. Stays open: hackathon, no access to users.
- Whether labels were set by humans or generated. Not recoverable from the file.
- The real meaning of `version`, and which upstream file this is.

## 8. What to check (for the verifier or owner)

- Re-run the counts in section 2 and 3 (they are plain `Counter` calls).
- The language-mismatch figure (29.5%) is a word-list guess; spot-check S20 (row 5561) and a few more `de` rows.
- The answer-content table is regex counting; spot-check "refund" (83) and "hours/days" (98) hits.
