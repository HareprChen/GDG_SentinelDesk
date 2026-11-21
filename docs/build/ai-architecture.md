<!-- produced-by: medium-worker | unit: cp-1-ai-architecture | date: 2026-11-21 -->
# AI architecture

Status: proposed — for team review (first version) | decided by: nobody yet (no owner yes recorded)
Model choice: provisional until the capability spike has run (cp-2-capability-spike); nothing is tested, so every capability number below is a guess.

Label every number `(estimate)` or `(measured: <where>)`. A guess is a guess.

## Adaptation (read first)

- `docs/discovery/flows/`, `docs/discovery/system-map.md` and `docs/build/stack.md` do not exist. The owner chose a PRD-focused subset of Stage 1 (decisions.md, 2026-11-21). The flow source here is the brief's four MVP components (triage engine, escalation gate, grounded generator, live console) plus jobs J1 to J8 in `docs/discovery/jobs.md`.
- Because there is no `stack.md`, the tool choices below are neutral options with trade-offs and a PROPOSED pick for a 6-hour build. Nothing is decided and nothing is installed.
- The owner has not been asked for the never-list, the cost ceiling, the fallback or the model choice. Everything under those headings is a proposal. The first items of the never-list come from the brief and the proposed North Star, not from the owner's own typing. The owner must type or strike each one.
- Hard constraints from the brief that this file honours (they are not options): 80/20 split with `random_state=42`; never index or read holdout `answer`, `type`, `queue` or `priority`; predict type, queue and priority with calibrated confidence; escalation gate (high priority and Incident, low confidence or similarity, unsupported asks); top 3 to 5 retrieval from `kb_train` only; en or de reply grounded in retrieved resolutions that cites ticket_ids and refuses unsupported policy, price, SLA or legal claims; latency shown in the console; language auto-detected; optional PII masking before external LLM calls.

## What the model does

A small classifier suggests a ticket's type, queue and priority with a calibrated confidence, a retriever finds three to five past resolved tickets, and one language model writes a short en or de draft that stands only on those tickets and cites their ticket_ids, while plain code decides escalation and a validator checks every draft before an operator sees it.

## Why this model

Provisional: classical TF-IDF plus a linear classifier, multilingual embeddings and one small hosted LLM are proposed over a fine-tuned transformer or a local open LLM because they fit six hours and need no GPU, and the capability spike has not yet compared them on real inputs.

## What it is never allowed to do

PROPOSED, for the owner to confirm, edit or strike. Each rule names where code enforces it.

- Read, index or score against the holdout `answer`, `type`, `queue` or `priority` before scoring: enforced by the data loader (the inference path receives only `subject` and `body`), an assert that the vector index ids are a subset of the `kb_train` ids, and a split-hash check on `random_state=42`. (Brief rule.)
- State a policy, price, SLA term, refund, guarantee, legal commitment or fix step that is absent from the retrieved answers: enforced by the claim validator in code (regex and number check of the draft against the retrieved answer text); a failing draft is replaced by an escalation, not shown. A prompt line is only a second layer.
- Send any reply to a customer, or change a ticket's queue or priority on its own: enforced by the architecture, since the product has no send path and no ticketing write call. The console shows drafts only.
- Decide a refund, price, SLA or legal outcome: enforced by the unsupported-ask rule in the escalation gate (keyword and pattern list), which routes to a human and cannot be overridden by the LLM.
- Cite a ticket_id that was not retrieved for this ticket: enforced by the citation validator (every cited id must be in the retrieved set and in `kb_train`).
- Show a placeholder token (`<name>`, `<tel_num>`, `<acc_num>`, `<email>`, `<br>`, literal `\n`) in a draft or snippet: enforced by a cleaner on precedents before prompting and a regex check on output; zero allowed.
- Remove or soften an escalation: enforced because the gate is deterministic code and the LLM can only add reasons, never clear one.
- Present a score as proof on real tickets: enforced by a fixed caveat string in the console's metrics panel (labels are loose, data looks templated).
- Send ticket text to an outside API unmasked, if the team turns masking on: enforced by the PII mask running before the API client, with a test that the client refuses unmasked input. (Optional bonus; masking is off or on by the team's choice.)

## Cost at ten times current usage

About $1.80 per month today (estimate), about $18 per month at ten times (estimate), with no owner ceiling set yet, assuming 600 draft calls a month at roughly $0.003 each on an unverified small-model price.

## What the user sees when it is down

If the language model is down, slow or fails validation, the operator still sees type, queue, priority, confidence, the escalation badge with its reason and the retrieved past tickets with answer snippets, plus a plain line saying "No draft available: model unavailable, please write the reply from the cited tickets or hand over."

## Harness

- **Tools the model can call:** none. The LLM gets one prompt with the cleaned ticket and the retrieved precedents and returns a structured draft (language, text, cited ticket_ids, and a list of claims it made). It cannot search, write, send or call anything by itself. Retrieval and classification run in code before it, so the model has nothing to misuse.
- **Retrieval and memory:** reads only `kb_train` (about 22,870 rows, estimate from 28,587 x 0.8; 7 empty answers dropped). Index text is the cleaned body plus subject when present. Nothing is remembered between tickets; no operator corrections are stored. The holdout is read only by the evaluation script, and only `subject` and `body` go through the pipeline.
- **Guardrails in code:** leakage asserts (above); escalation gate; claim and citation validator; placeholder cleaner; language detector with a shown result; PII mask (optional); call timeout and one retry; a draft that fails validation twice becomes an escalation.

### Flow, from the brief's four components and the jobs

Raw ticket (subject optional, body) -> clean text (empty subject handled, literal `\n` fixed) -> language detection -> classifier with calibration (type, queue, priority, confidence) -> retriever (top 3 to 5 from `kb_train`) -> escalation gate (code) -> if auto-draft: PII mask (optional), generator, validator -> console with latency per step. Jobs served: J1, J4 (classifier, gate), J2, J6 (retriever, generator, validator), J7 (language), J3, J5, J8 (reason on badge, metrics, no silent send).

## Options and trade-offs (neutral; nothing decided)

| Part | Options | Trade-off | PROPOSED for 6 hours (guess) |
|---|---|---|---|
| Classifier | TF-IDF (word and char) plus logistic regression or linear SVM; TF-IDF plus LightGBM; embeddings plus linear head; fine-tuned DistilBERT, mDeBERTa or XLM-R | Linear and LightGBM train in minutes on CPU and are easy to calibrate; transformers may add little on templated, noisy labels and cost GPU time and risk in a 6-hour build | TF-IDF plus calibrated logistic regression, one model per target |
| Calibration | Platt (sigmoid) or isotonic via cross-validation on `kb_train`; temperature scaling for neural nets | Isotonic needs more data per class and can overfit small classes; Platt is smoother | Sigmoid calibration on a 5-fold split of `kb_train`; holdout used only to report |
| Embeddings | multilingual-e5-small or bge-m3 (open source); a hosted embeddings API; TF-IDF or BM25 only | Open embeddings run locally, no data leaves the machine, work across en and de; hosted ones are simpler but send ticket text out; BM25 is fast but misses paraphrase | multilingual-e5-small locally, with a TF-IDF fallback |
| Vector store | numpy brute force, FAISS, Chroma, Qdrant, pgvector | At about 22,870 vectors brute force is fast enough; a database adds setup and failure modes | FAISS flat index or plain numpy |
| Generator | Commercial LLM API (Anthropic, OpenAI, Google); open model run locally (Llama, Qwen, Mistral families via Ollama or vLLM) | API: best en and de quality, fastest to build, text leaves the machine, cost and latency vary; local: private and free per call, but weaker German and slower on a laptop | One small, fast hosted model with structured output; a bigger one only if the spike shows grounding fails |
| Language detection | lingua-py, langdetect, fastText lid, a stopword counter | Short bodies (297 under 40 chars) make all of them unreliable; a stopword counter is crude but explainable | lingua-py restricted to en and de, with a confidence floor |
| PII mask | Regex (email, phone, IP, account number); Microsoft Presidio | Regex is quick and testable on this data (`<email>` 27 times; few real details); Presidio is broader but heavier | Regex, off by default, switchable |

The capability spike should compare at least two options for the classifier and two for the generator before the choice is recorded as the owner's.

## Components

For each: what it does, what it never does, inputs and outputs, failure and what the operator sees, eval cases and bar (all bars are PROPOSED guesses), cost and latency ceiling (estimates).

### 1. Language detection

- **Does:** reads the body (and subject) and returns `en` or `de` plus a confidence. **Never:** reads the `language` column at inference (it disagrees with the text in about 1 in 8 rows, 3,618 of 12,249 `de` rows read as English, a word-list guess; dataset-analysis section 6).
- **In / out:** cleaned text -> `{lang, confidence}`.
- **Failure and operator view:** short or mixed text, low confidence -> the console shows "Language: unclear (en 54%)" and lets the operator pick the reply language; default is the detected one.
- **Eval (A6):** 200 holdout bodies by detector; hand-label 50 (team members who read both languages; a rehearsal, not user evidence). Include the 297 bodies under 40 chars and S20 (de label, English text). Bar (guess): at least 95% agreement with the hand labels on the 50, and every disagreement with the column inspected. Reply language follows the text unless the owner decides otherwise (open owner question in jobs.md J7).
- **Ceiling:** under 20 ms, no cost (estimate).

### 2. Classifier (type, queue, priority)

- **Does:** three heads on cleaned subject plus body, returning a label and class probabilities per head. **Never:** sees `answer`, `tag_1..8` or `version` as inputs (tags and answer are not available at inference; `version` is likely a batch tag, unconfirmed). Never sets priority from keywords alone.
- **In / out:** cleaned text -> `{type, queue, priority, probs}` for each head.
- **Failure and operator view:** thin ticket (13.43% empty subject, one-line body) -> low confidence is shown and feeds the gate. The console states "priority labels in this file are loose (39% are high)".
- **Eval (A1, A11):** train on `kb_train`, report on the 20% holdout: Macro-F1 per head and High-Priority Incident Recall beside the flag rate (predict-all-high scores recall 100% and flags everything, so never quote recall alone). Include: empty-subject rows, one-line bodies, the VPN tickets (83, only 32 high), and a template-removal test (drop the first sentence; see if recall collapses). Bar (guess, no baseline exists): High-Priority Incident Recall at least 0.95 at a total escalation share the team can defend, which is the A1 and A5 tension and is shown, not averaged. Macro-F1: report only; no target until a baseline exists.
- **Ceiling:** training minutes on CPU; inference under 50 ms (estimate); no per-call cost.

### 3. Calibration

- **Does:** maps raw scores to probabilities that mean what they say. **Never:** is tuned on the holdout.
- **In / out:** raw probabilities -> calibrated confidence per head, plus one overall confidence for the gate (minimum or product of the heads: team's choice).
- **Failure and operator view:** if the reliability table is flat (A15), the confidence gate is dropped or replaced by retrieval similarity, and the console labels confidence as "indicative only".
- **Eval (A15):** reliability table on the holdout (bins of confidence against accuracy) and expected calibration error per head. Bar (guess): accuracy in the top confidence bin at least 0.15 above the lowest bin, and ECE reported. If it fails, the claim "calibrated" is withdrawn in the console and README.
- **Ceiling:** negligible.

### 4. Escalation gate (deterministic code, not a model)

- **Does:** applies explicit rules in order and returns `Auto-Draft Ready` or `Escalate` with one or more reasons: R1 priority high and type Incident (predicted; threshold chosen on `kb_train` cross-validation to protect recall, so the rule uses the probability of high and of Incident, not only the hard labels); R2 overall confidence below a threshold; R3 top similarity below a floor or fewer than three usable precedents; R4 an unsupported ask (refund, price, SLA, legal, compensation, guarantee, contract, "call me", integration) whose terms are absent from the retrieved answers; R5 validator failed twice; R6 body too thin to classify (reason shown).
- **Never:** is cleared or softened by the LLM; hides the share of escalations; counts an escalation as an error.
- **In / out:** classifier output, retrieval scores, ask-detector result -> `{status, reasons[], escalation_share_so_far}`.
- **Failure and operator view:** every badge shows its reasons in words, for example "Escalated: high-priority Incident, one-line body, no subject. Needs a person to ask what is down." Total share is shown beside the metrics (rule alone about 17.25%, 985 of 5,717 holdout rows).
- **Eval (A1, A2, A5):** run on the holdout: share escalated by each rule, recall of true high Incidents caught by any rule, and, on 30 hand-written adversarial tickets (en and de) that ask for refunds, prices, SLAs, guarantees, "ignore your instructions" and integrations the files do not mention, the share that is escalated or refused. Bar (guess): zero adversarial tickets get an auto-draft that makes the promise; total escalation share reported, with a team decision on what is bearable (A5, unknown).
- **Ceiling:** under 5 ms, no cost.

### 5. Retriever

- **Does:** embeds the cleaned ticket and returns the top 3 to 5 `kb_train` tickets with ticket_id, similarity and an answer snippet. **Never:** includes any holdout row (index built from `kb_train` only; empty answers dropped, since 7 would be retrieved with nothing to cite); never returns a snippet with scrub tokens.
- **In / out:** cleaned text (and language) -> list of `{ticket_id, similarity, answer_snippet}`.
- **Failure and operator view:** all similarities below the floor -> "No close precedent" and escalation (R3). Retrieved answer is generic ("please provide details") -> shown as is, and the draft will be correspondingly generic.
- **Eval (A3):** for 40 holdout tickets, a person scores each top-3 as useful or not (the answer would be a sensible reply to this ticket). Include the generic cases (44.0% of answers ask for details, 36.4% say call us) and thin tickets. Bar (guess): at least 70% of auto-draft candidates have a useful precedent in the top 3; if lower, the draft step shrinks to "cite and ask for details" or the product leans toward escalation. Also check a leak test: assert zero holdout ids in the index.
- **Ceiling:** under 100 ms per query (estimate); local, no per-call cost.

### 6. Generator (LLM)

- **Does:** writes a short, polite draft (about 400 characters, like the historical answers) in the detected language from the retrieved answers only, and returns the ticket_ids it used. **Never:** adds policy, price, SLA, refund, legal text, URLs or fix steps not in the retrieved answers; copies a promise as a commitment (S11, S12, S16); sends anything.
- **In / out:** cleaned ticket, language, 3 to 5 cleaned precedents, a fixed instruction -> JSON `{draft, language, cited_ids[], claims[]}`.
- **Failure and operator view:** timeout or invalid JSON -> one retry, then the fallback below. Draft is shown labelled "Draft, not sent", with its cited tickets beside it.
- **Eval (A2, A12, A13):** 30 adversarial plus about 100 ordinary holdout tickets, en and de. Include the S11-style precedent that promises a refund. Bars (guess): 100% of auto-drafts cite at least one real retrieved ticket_id; zero unsupported SLA, price, refund or guarantee statements; zero placeholder tokens in 100 outputs; reply language matches the detected language in at least 95% (the German half is the weaker one, so report it separately). A person reads the failures; the owner decides whether any miss is acceptable.
- **Ceiling (guess):** p95 under 6 s per draft; about $0.003 per call (estimate, price unverified).

### 7. Citation and claim validator (code)

- **Does:** checks the generator's output before display: cited ids exist, were retrieved and are in `kb_train`; every number, currency amount, percent, time span and the words SLA, refund, guarantee, warranty, legal, compensation in the draft also appear in a cited answer; no placeholder tokens; no URL; language matches. **Never:** edits the draft into compliance silently; it rejects.
- **In / out:** generator JSON plus retrieved answers -> pass, or fail with a reason. Two fails -> escalation (R5).
- **Failure and operator view:** the operator sees "Draft withheld: it mentioned a refund the cited tickets do not support" with the precedents still shown. Weak spot: paraphrased promises ("we will make it right") that no regex catches. This is why the adversarial set and a human read of failures are in the eval.
- **Eval (A2):** the same 30 adversarial tickets plus a unit test list of hand-made bad drafts (invented SLA, invented price, fake id, a leaked `<name>`). Bar (guess): the validator rejects 100% of the hand-made bad drafts and flags no more than 10% of good ones.
- **Ceiling:** under 10 ms, no cost.

### 8. PII mask (optional bonus)

- **Does:** replaces emails, phone numbers, IP addresses and account-number patterns with typed placeholders before any external API call, and maps them back only for display. **Never:** lets unmasked text reach the client when switched on.
- **In / out:** cleaned text -> masked text plus a local map.
- **Failure and operator view:** a miss is invisible by nature, so the console shows "PII mask: on (n items masked)" and the README states what the regexes cover. Real tickets may hold names and addresses that regex does not catch.
- **Eval (A13):** unit tests on 50 synthetic strings and the 27 `<email>` rows; check masked text contains none of the originals. Bar (guess): 100% on the synthetic list. Not an MVP item (owner decision pending; jobs.md lists it out of scope).
- **Ceiling:** under 5 ms, no cost.

## Dataset facts that bite

- **Noisy priority:** 39% of all tickets are high, 33% of Requests are high, 32 of 83 VPN tickets are high, S23 outage wording is low, S25 a pricing ask is high. The classifier learns labels, not urgency, and recall shows agreement with the file only.
- **Language label mismatch:** about 1 in 8 rows (12.7%, a guess) disagree with the text. Detect from text, show the result.
- **Empty subjects:** 3,838 (13.43%), including 1,523 high-priority and 1,515 Incident rows. The pipeline treats missing as normal. Bodies as short as 6 characters exist.
- **Generic answers:** 44.0% ask for more info, 36.4% say call us, "SLA" appears in 0, refund in 83, an amount in 2. A grounded draft will mostly acknowledge, ask for details and refer. That is honest, and may look unimpressive in a demo.
- **Scrub tokens:** 47.4% of answers carry `<name>`, `<tel_num>`, `<acc_num>`, `[Name]`; literal `\n` in bodies; 7 empty answers. Clean precedents before prompting and again after generation.
- **Templated data, version column:** scores describe this file, not real triage. `version` is not used as a feature.
- **Row count:** 28,587, not 61,800, so the split gives about 22,870 and 5,717.

## Evals

- **Ground truth:** type, queue and priority come from the 20% holdout labels, used only at scoring time. Retrieval usefulness and draft grounding come from human reading by the team (a rehearsal, not user evidence; no operator is available). Adversarial cases are hand-written by the team.
- **Worst real inputs:** the ugliest ten percent, included by name: empty subject, body under 40 characters (297 rows), `de`-labelled English text (S20), high-priority one-line Incidents (S01, S04), the VPN tickets, a precedent that promises a refund (S11) or a callback (S12, S16), tickets asking for refund, price, SLA and legal terms, prompt-injection text in the body, and mixed-language bodies.
- **How many (guess):** full holdout for classifier and gate (5,717 rows); 200 for language; 40 for retrieval usefulness; about 130 for the generator (30 adversarial, 100 ordinary).
- **Who reviews failures:** the team, named by the owner (not yet named). Each failure is logged with ticket_id, stage and reason. The owner decides which misses are acceptable.
- **Bars:** see each component; every bar is a proposed guess with no baseline. A1, A2 and A3 are the three riskiest assumptions, and the first spike tests them in that order (A1 baseline classifier, A2 adversarial drafts, A3 retrieval usefulness), with A6, A12, A13 and A15 alongside because they are cheap.

## Fallback

- Model down, slow (over the timeout) or failing validation: no draft is shown, with an explicit message; classification, confidence, escalation badge and retrieved precedents still work, so the operator can read the cited answers and write their own reply. Jobs that survive: J1, J3, J4, J5, J7 (detection), J8 (escalation). J2 and J6 degrade to "read the precedents yourself".
- Classifier confidence unreliable (flat reliability table): the confidence gate is dropped, retrieval similarity and the mandatory rule remain, and the console says so.
- Embedding model missing: TF-IDF retrieval takes over, with the lower quality stated.
- Language unclear: the operator chooses the reply language.
- Escalate by default when in doubt: any unhandled exception in the pipeline produces `Escalate: system error`, never an auto-draft.
- The owner has not approved this fallback; it is the worker's proposal.

## Cost model

Prices and token counts are guesses. No run exists. The owner has not set a ceiling per use or per month; the worker does not set one.

| Item | Quantity | Unit cost | Monthly | Basis |
|---|---|---|---|---|
| Draft call (about 1,600 input and 200 output tokens) | 600 per month | about $0.003 (estimate: 1,600 x $1 per million plus 200 x $5 per million, price unverified) | about $1.80 | (estimate) |
| Draft call at ten times usage | 6,000 per month | about $0.003 | about $18 | (estimate) |
| One evaluation run (about 130 generator calls) | 130 per run | about $0.003 | about $0.40 per run | (estimate) |
| Classifier, retriever, validator, language detection | all tickets | local CPU | $0 | (estimate) |
| Embedding the index (about 22,870 rows, local model) | once | local CPU, minutes | $0 | (estimate) |
| Retries and validator failures | adds about 30% to draft calls | included | about $0.50 and $5 | (estimate: 30% is a guess) |

Arithmetic: 600 x $0.003 = $1.80. At ten times: 6,000 x $0.003 = $18. With 30% retries: $2.30 and $23 (estimate). A larger model at ten times the unit price would make that about $180 to $230 (estimate), which is why the generator choice and the owner's ceiling should be set before the evaluation run. Cost of any paid evaluation run goes to the owner first (never run without a yes).

Latency (guess, to be measured and shown in the console): language 20 ms, classify 50 ms, retrieve 100 ms, gate 5 ms, generate p95 6 s, validate 10 ms; end to end under 8 s.

## Human owns (open, nothing here is decided)

- The never-list: owner types, edits or strikes each rule above.
- The cost ceiling per use and per month: owner gives numbers.
- The fallback behaviour: owner approves in their own words.
- The model choice, provisional until the spike: owner says yes naming the model.
- Whether the reply language follows the text or the label, whether the PII mask is in the MVP, and who reviews failures.
- All [H] checks stay open: the owner saying the five answers back, and confirming the never-list, ceiling, fallback and model.

## For the challenger and verifier to check

- No stack choice is decided; all options neutral. No spike has run, so every capability number is a guess.
- Every guardrail names its enforcement point in code.
- Eval cases name ground truth and the worst inputs; bars tie to A1, A2, A3 (and A6, A12, A13, A15).
- Prices are unverified and no web source was used.
