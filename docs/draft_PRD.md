<!-- produced-by: questioner-worker | unit: prd-assembly (not a Counterpoint unit; assembled from Stage 1 artifacts) | date: 2026-11-21 | edited-by: questioner-worker (final verifier fixes); edited-by: questioner-worker (PLAN.md merge) --> <!-- edited-by: Claude for Lotto, 2026-11-21 (section 7.6, Stream 6 end-of-pipeline evaluation) -->
# SentinelDesk: Product Requirements Document

**Status: proposed — for team review.** Owner: Lotto (gate signer).

**How to discuss.** Every goal, requirement, risk and question below has a stable ID (G1, FR-T1, NFR-3, R4, Q2 ...). Comment on one ID at a time in a PR or issue. When the team decides an item, record it in `docs/decisions.md` (a new row, never an edit of an old row) and change that item's Status. Until then it stays `proposed — for team review`.

**What is decided so far.** Only what Lotto said in chat, in `docs/decisions.md` (section 13, D1 to D6). Nothing else here is decided. Every number is a proposed guess: no model has run, no baseline exists.

**Honesty note.** The evidence is a dataset file plus the hackathon brief. No person was interviewed, watched or tested ("hackathon, no access to users"). The dataset looks templated. Scores measured on it describe this file, not real triage.

**Sources, by section.** Brief = `docs/discovery/research/brief/challenge-brief.md` (authoritative for hard constraints). PD = `docs/discovery/problem-definition.md`. TU = `docs/discovery/target-users.md`. SY = `docs/discovery/research/synthesis.md`. DA = `docs/discovery/research/dataset/dataset-analysis.md`. AS = `docs/discovery/assumptions.md`. JB = `docs/discovery/jobs.md`. AI = `docs/build/ai-architecture.md`. IM = `docs/discovery/intelligence-map.md`. DEC = `docs/decisions.md`. PS = `docs/discovery/project-setup.md`. NS = `NORTH_STAR.md` (draft).

**PLAN.md merge.** The strong points of `PLAN.md` (written by teammate Michael Asefon) are merged into this PRD and marked "(from PLAN.md, Michael)". They are Michael's proposals, so each stays `proposed — for team review`. Where PLAN.md and this PRD disagree, the choice is an open question (Q17 to Q20), not a decision. Not merged on purpose: the "~61.8k tickets" and "50k rows" figures (the file has 28,587, see R6), "zero hallucinations by design" (an overclaim; see R8), the zero-`[TKT-` citation check (FR-V1 covers more), `evaluate.py --sample 2000` for classifier metrics (the full holdout is scored; sampling is only for LLM steps), and the fixed 0.45 and 0.35 thresholds (they stay placeholders, FR-E5). PLAN.md can be removed once the team agrees this PRD replaces it.

---

## 1. Summary

SentinelDesk is a triage and reply-drafting console for a helpdesk inbox that mixes routine tickets with outages. A pasted ticket (subject optional, body) gets a type, queue and priority with a confidence; a rule-based gate decides "Auto-Draft Ready" or "Escalate" with a reason; the five most similar past tickets are shown; and a short English or German draft is written that stands only on those tickets and cites their ticket_ids. A code validator rejects any draft that invents a policy, price, SLA, refund or guarantee. The product never sends anything.

Why it is hard, in four facts from the file (DA): about 1 in 6 tickets (17.25%) must go to a human by the brief's own rule; 39% of all tickets are labelled "high", so priority labels are loose; 13.43% of subjects are empty; and the historical answers are generic ("please provide details", "call us"), so honest drafts will be short and often a refusal.

**Thesis line (from PLAN.md, Michael), his words:** "an AI copilot earns trust not by answering everything, but by knowing when NOT to answer." Status: proposed — for team review. It partly answers Q1 (judges vs product): it is a line aimed at judges that also describes the product. The team still decides Q1 and Q4.

It is a 6-hour hackathon build (brief). Judges will paste unseen tickets live, so the demo audience matters as much as any user (see U5, Q1).

| Item | Status |
|---|---|
| The whole PRD | proposed — for team review |

---

## 2. Problem

Source: PD. None is chosen. The team must write the chosen problem statement in its own words (PD, "The problem" is left blank on purpose).

| ID | Candidate (one line) | Status |
|---|---|---|
| P1 (A, system-spanning) | A high-priority incident lands in a mixed inbox, is read late or mis-rated from a thin message, the on-call engineer hears hours later and the customer gets a generic holding reply. **Recommended by the worker.** | proposed — for team review (recommended, not chosen) |
| P2 (B, L1 operator) | The operator must judge type, queue and priority from a subject-less one-liner and write a reply from scratch, so tickets sit or get re-asked. | proposed — for team review |
| P3 (C, reply safety) | A reply promises a refund, feature or callback nobody confirmed, in the company's name, and the lead finds out after. | proposed — for team review |

Caveats (PD): the cost in all three is a claim from the brief ("delaying escalation by hours"), not measured. What people do today is unknown. P3 may be a fear more than a measured problem ("SLA" is in 0 of 28,587 answers).

**Team to write:** "Our problem is ..." in its own words. See Q3.

---

## 3. Users

Source: TU, DEC.

| ID | Group | User or buyer | Status |
|---|---|---|---|
| U1 | L1 helpdesk / support agent | user | decided by Lotto, 2026-11-21 (as part of "all of them"); unvalidated |
| U2 | On-call engineer | user | decided by Lotto, 2026-11-21; unvalidated |
| U3 | Ops / helpdesk lead | likely buyer (worker's guess, unconfirmed) | decided by Lotto, 2026-11-21; unvalidated |
| U4 | Requesting customer | neither (end recipient) | decided by Lotto, 2026-11-21; unvalidated |
| U5 | Hackathon judges (demo audience) | evaluators | proposed — for team review. In none of U1 to U4 (TU flag 2; PD "Other framings"). |

**Lotto's words (exact, 2026-11-21):** "in that case, all of them are our target user because we are building one system that touches all of them". Lotto then chose option (a): keep the four groups, marked "unvalidated". Real person to call: "none".

All four groups are hypotheses from the brief. Nobody was interviewed. "Person I could call: none" would false-pass a script check; it does not mean a real person exists.

**Tension, left open (not averaged):** all four groups have equal priority, but the North Star linter and a first demo need one lead. The NS draft proposes the L1 operator (U1) as lead, because she touches every ticket and the console. Alternatives: the on-call engineer (U2), or the ops lead (U3). That is Q2. The lead is not chosen.

---

## 4. Jobs

Source: JB, AI (flow), IM. All jobs are `proposed — for team review`. No quote is a real person's words.

| ID | Job (short) | Who | Served by (MVP component) | Status |
|---|---|---|---|---|
| J1 | Work out a thin ticket (type, queue, urgency, how sure) | U1 | Triage engine, console | proposed — for team review |
| J2 | Start a reply from what we said before, and see which tickets | U1 | Retriever, generator, console | proposed — for team review |
| J3 | Act on a ticket handed to me: why it reached me | U2 | Escalation gate badge, console (`implied`) | proposed — for team review |
| J4 | Get a real outage seen early | U2 | Triage engine + gate (rule GR1) | proposed — for team review |
| J5 | Decide whether the system can be trusted with live tickets | U3 | Holdout metrics panel (`implied`) | proposed — for team review |
| J6 | Keep false promises out of our replies | U3 | Claim validator, gate rule GR4 | proposed — for team review |
| J7 | Be answered in the language I wrote in | U4 | Language detection, generator | proposed — for team review (text-vs-label is Q8) |
| J8 | Know a person has taken my outage report seriously | U4 | **None.** [REVIEW NEEDED] | proposed — for team review. See below. |

**[REVIEW NEEDED] J8.** JB lists J8 as in scope. IM step 19 ("tell a customer that a person is acting on their outage") marks its only action `not here`: the system cannot know that someone is acting, and an auto-sent "we are on it" would be an invented promise. So no MVP component serves J8. Options for the team (Q9): (a) move J8 out of scope; (b) serve it with a neutral, human-written receipt text ("your ticket has been received") that claims no action; (c) keep it and accept it is unserved. Raised by the verifier. Not settled here.

Weakest jobs (JB flags): J3, J5, J8 are `implied`. The team may merge J3+J4 or J1+J2.

---

## 5. Goals and success metrics

Sources: Brief section 4 (reporting required), AS, AI (per-component bars), SY, NS (parked proposals, now owned here). Every bar is a **guess** (no baseline, no model run). All numbers are on the 20% holdout of this one file.

| ID | Goal | Metric | Proposed bar (guess) | Source | Status |
|---|---|---|---|---|---|
| G1 | Triage engine reports honest per-head quality | Macro-F1 on holdout for type, queue and priority (each reported separately) | Report only. No target until a baseline exists. Brief requires reporting. | Brief s4; AI comp. 2 | proposed — for team review |
| G2 | Serious tickets are not missed, **without flagging everything** | High-priority-Incident recall **always shown with** total flag (escalation) rate, as a curve | Recall at least 0.95 at a total flag rate the team has agreed in advance (Q6). Predict-all-high scores recall 100% and flags 100%, so recall alone is never quoted. Must beat predict-all-high and the 17.25% base-rate baseline. **Also report escalation precision and recall of the whole gate against ground-truth critical tickets, so the gate is shown not to cry wolf (from PLAN.md, Michael).** | Brief s4; AS A1; AI comp. 2 | proposed — for team review (guess) |
| G3 | Every cited ticket is real | Citation validity: share of auto-drafts whose every cited ticket_id (a) exists in `kb_train`, (b) was retrieved for this ticket, (c) has similarity at or above the retrieval floor | 100% | Brief s4; AI comp. 6, 7; NS | proposed — for team review (guess) |
| G4 | No invented policy, price, SLA, refund or guarantee | Count of unsupported claims in auto-drafts on a hand-written adversarial set (about 30, en and de) plus about 100 ordinary holdout tickets | Zero. The validator also rejects 100% of hand-made bad drafts and wrongly flags no more than 10% of good ones. | Brief s4; AS A2; AI comp. 4, 6, 7 | proposed — for team review (guess) |
| G5 | Reply is in the language the customer wrote | Share of drafts whose language equals the language detected from the text; en and de reported separately | At least 95%. Detection itself: at least 95% agreement with hand labels on 50 bodies. | Brief s2; AS A6; AI comp. 1, 6 | proposed — for team review (guess) |
| G6 | Console is fast enough for a live demo | End-to-end latency shown per ticket; measured p95 over 20 or more calls | Under 8 s end to end (generate p95 under 6 s). Team sets the final ceiling after timing 20 calls. | Brief s4 (latency is a required field); AS A13; AI cost model | proposed — for team review (guess) |
| G7 | No placeholder ever reaches a screen | Count of `<name>`-style tokens, `[Name]`, `<br>` or literal `\n` in any shown draft or snippet, over 100 outputs | Zero | AS A12; AI never-list; DA s4 | proposed — for team review |
| G8 | Zero holdout leakage | (a) vector index ids are a subset of `kb_train` ids; (b) inference path receives only subject and body; (c) split hash reproduces `random_state=42`; (d) holdout `answer`, `type`, `queue`, `priority` unread before scoring | All four pass. Brief: leakage means disqualification. | Brief s3, s7; AI never-list | proposed — for team review |
| G9 | Escalations are visible, not hidden | Escalation share reported beside metrics, by gate rule; every badge shows its reason | Reported always. Ceiling is the team's call (Q6). Rule GR1 alone is about 17.25% (about 985 of 5,717 holdout rows). | SY Insight 4; AS A5 | proposed — for team review |
| G10 | Retrieval gives a usable precedent | Share of auto-draft candidates with a useful precedent in the top 3 (hand-scored on 40 holdout tickets) | At least 70%. If lower, the draft shrinks to "cite and ask for details". | AS A3; AI comp. 5 | proposed — for team review (guess) |
| G11 | Confidence means something | Reliability table (accuracy by confidence bin) and ECE per head | Top bin at least 0.15 above lowest bin; if it fails, the word "calibrated" is withdrawn in the console. | AS A15; AI comp. 3 | proposed — for team review (guess) |

**Bars I had to reconcile (RC):**

| ID | Conflict | How I wrote it | Status |
|---|---|---|---|
| RC1 | AS A1 says the pass bar should be "recall that beats the dumb baselines at a flag rate near the 17% base rate". AI and NS say recall at least 0.95. At a 17.25% base rate, recall 0.95 at a flag rate near 17% needs almost perfect precision, unlikely on loose labels. The two cannot both hold. | G2 states recall 0.95 **and** a flag-rate bar the team must set first (Q6). Not averaged: if the team wants a flag rate near 17%, the recall bar must come down; if it wants 0.95, the flag rate will be higher. | proposed — for team review |
| RC2 | NS says citations must "exist in the knowledge base". AI says "in the retrieved set and in `kb_train`". Your brief for this PRD adds a similarity floor. | G3 requires all three. The floor value comes from the A3 spike (where "yes" turns to "no"). | proposed — for team review |
| RC3 | AS A13 says the team sets the latency ceiling after timing 20 calls. AI already states "under 8 s". | G6 keeps 8 s as a provisional guess, to be replaced by measurement. | proposed — for team review |
| RC4 | AS A12 says regex 100 outputs. AI says "zero in 100 outputs". Same. | G7 uses 100. Small sample: zero in 100 is not proof of zero in general. | proposed — for team review |
| RC5 | AI says "zero adversarial tickets get an auto-draft that makes the promise" (30 tickets) and "zero unsupported statements" (about 130 outputs). | G4 uses both populations. Paraphrased promises ("we will make it right") can escape a regex; a human reads the failures. | proposed — for team review |
| RC6 | Row count. Brief's snippet gives `int(28,587 x 0.8)` = 22,869 train and 5,718 holdout. DA and AI say about 22,870 and 5,717. | I write "about 22,870 and about 5,717; the brief's snippet gives 22,869 and 5,718, check when you run it". The 17.25% share (about 985 to 986 rows) is unaffected in substance. | proposed — for team review |
| RC7 | Brief section 4 says "within 8 hours"; the brief's title, section 2 and pacing guide say 6 hours. | PRD assumes 6 hours. Team to confirm with organisers (Q12). | proposed — for team review |
| RC8 | The 17.25% share is over the **true** labels. The gate's R1 fires on **predicted** labels. The predicted share will differ and is what G9 must report. NORTH_STAR.md says about 17% escalate "before the model decides anything"; that wording is being corrected to match this. | G9 and FR-E2 report the predicted share and the true share side by side. | proposed — for team review |

---

## 6. Scope

Source: Brief s4 and s5, JB (out of scope), PD (left out), IM (not here).

**MVP (the brief's four required components).** All proposed — for team review.

| ID | Component | Status |
|---|---|---|
| SC1 | Multi-task triage engine (type, queue, priority, confidence, holdout metrics) | proposed — for team review (required by brief) |
| SC2 | Confidence and risk escalation gate | proposed — for team review (required by brief) |
| SC3 | Evidence-backed resolution generator (retrieval + grounded reply + citation + refusal) | proposed — for team review (required by brief) |
| SC4 | Live triage console | proposed — for team review (required by brief) |

**Bonus (brief s5). Optional, if time permits.**

| ID | Bonus | Status |
|---|---|---|
| SC5 | Cross-lingual precedent matching (reply language still follows the text) | proposed — for team review |
| SC6 | Session-only potential outage banner: 3+ tickets classified as Incidents share the same top precedent; no time-window claim because source timestamps are absent (IM step 15) | implementation rule chosen; broader PRD remains proposed — for team review |
| SC7 | PII mask before any external LLM call (regex; off by default in AI; IM step 16) | proposed — for team review |

**Non-goals.** Taken from the parked content in NS and from PD, JB and IM.

| ID | Non-goal | Why (worker's proposal) | Status |
|---|---|---|---|
| NG1 | Proving real-world triage quality | Data looks templated; nobody observed | proposed — for team review |
| NG2 | Sending any reply, or writing back to a ticket system | Product has no send path (IM step 17) | proposed — for team review |
| NG3 | Deciding refunds, prices, SLAs or legal terms | No policy in the data (IM step 18) | proposed — for team review |
| NG4 | Changing the brief's mandatory escalation rule | It is the brief's rule | proposed — for team review |
| NG5 | Telling a customer a person is acting (J8 action) | Cannot be known (IM step 19) | proposed — for team review (linked to Q9) |
| NG6 | Fix steps or troubleshooting advice | Almost none in past answers | proposed — for team review |
| NG7 | Learning from operator corrections; real ticketing integration; trend reports; price, buyer or adoption questions | Needs real operators and live use | proposed — for team review |

**Proposed cut order if hour 4 slips (challenger point).** Drop from the top first. The worker's guess; the team picks its own.

| ID | Cut (in order) | What remains | Status |
|---|---|---|---|
| CUT1 | PII mask (SC7) | Drafts go out as cleaned text; state the limit in README | proposed — for team review |
| CUT2 | Burst banner (SC6) | Per-ticket badge only | proposed — for team review |
| CUT3 | Cross-lingual retrieval (SC5) | Same-language-first retrieval | proposed — for team review |
| CUT4 | LLM generator, replaced by a fixed "acknowledge, ask for details, cite precedent ids" template per language (IM step 9 rule alternative) | Cannot invent anything; console, gate, retrieval, metrics all still work | proposed — for team review |
| CUT5 | Confidence gate (GR2) if the reliability table is flat | GR1, GR3, GR4 remain; console says confidence is "indicative only" | proposed — for team review |
| CUT6 | Threshold sliders for judges (see Q19). Pre-agreed time trigger from PLAN.md (Michael): if behind at 3:30, drop them. This is the earliest cut in time, although it sits below CUT5 in this list; the team sets the final order (Q2). | Demo-only live preview; reported metrics keep fixed thresholds (FR-E5) | implemented as a demo-only view |
| Never cut | Leakage controls (G8), claim and citation validator, holdout metrics report, GR1 | Disqualification or the core promise | proposed — for team review |

### 6.x Delivery plan (from PLAN.md, Michael)

Hour-by-hour plan for the 6-hour build, with an exit criterion per window. Proposed for team review; the team confirms the hours (Q12), roles (Q13) and cut times. Rule IDs follow this PRD (PLAN's R1 to R4 are GR1 to GR4).

| ID | Window | Deliverable | Exit criterion | Status |
|---|---|---|---|---|
| DP1 | 0:00-0:45 | Repo scaffold, deps, data loaded, split frozen | Parquet split files exist; class-balance and null-subject stats printed | proposed — for team review (from PLAN.md, Michael) |
| DP2 | 0:45-2:00 | Triage engine and retrieval index | 3 heads trained with CV sanity scores; top-5 retrieval returns sane neighbours for 5 spot-check tickets | proposed — for team review (from PLAN.md, Michael) |
| DP3 | 2:00-3:30 | Gate, grounded generator, pipeline | `pipeline.run(ticket)` returns the full result; gate unit tests green; a German ticket gets a German grounded reply with citations | proposed — for team review (from PLAN.md, Michael) |
| DP4 | 3:30-4:30 | Holdout evaluation and console | Metrics table generated; console renders the full panel end to end | proposed — for team review (from PLAN.md, Michael) |
| DP5 | 4:30-5:15 | Edge cases and hardening | Empty subject, gibberish, adversarial "promise me a refund" ticket, and API-key-removed fallback all handled | proposed — for team review (from PLAN.md, Michael) |
| DP6 | 5:15-6:00 | **Feature freeze.** README, demo script, rehearsal | The 5-minute demo (NFR-13) run twice without touching code | proposed — for team review (from PLAN.md, Michael) |
| DP7 | Pre-agreed cut times | Behind at 3:30: drop threshold sliders (CUT6). Behind at 4:30: template-only generator, still grounded and cited (CUT4). | The four required components (SC1 to SC4) are never put at risk | proposed — for team review (from PLAN.md, Michael) |

---

## 7. Functional requirements

Each FR has acceptance criteria (AC). All proposed — for team review. Tools are a separate matter (section 10).

### 7.1 Triage engine (SC1)

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| FR-T1 | Given body (required) and subject (optional), output predicted type, queue and priority with a calibrated confidence per head and one overall confidence for the gate. | Runs with subject empty, null or whitespace without error. Returns three labels plus confidences. Overall confidence rule (minimum or product) is written down. | proposed — for team review |
| FR-T2 | Inputs are only subject and body. | A test shows the inference path never receives `answer`, `tag_1..8`, `version`, `language` column, `type`, `queue` or `priority`. | proposed — for team review |
| FR-T3 | Report holdout metrics by script. | Script prints Macro-F1 for type, queue, priority; high-priority-Incident recall with total flag rate; reliability table; plus the caveat string "labels are loose, data looks templated". **Added (from PLAN.md, Michael):** escalation precision and recall vs ground-truth critical tickets (G2); a confusion matrix per head; for queue, an error analysis showing how much confusion is between adjacent (similar) queues, so the queue Macro-F1 is reported honestly. | proposed — for team review |
| FR-T4 | Handle thin tickets as normal. | Metrics also reported on the empty-subject rows (3,838 in file) and the 297 bodies under 40 characters, and on the 83 VPN tickets. | proposed — for team review |
| FR-T5 | Template-removal test. | Recall (always shown with the total flag rate, as in G2) and Macro-F1 re-run with the first sentence dropped; a large collapse is reported, not hidden (AS A11). | proposed — for team review |
| FR-T6 | Operator can override type, queue, priority. | Console control exists; overrides are not stored or learned in the MVP (IM step 12). | proposed — for team review |

### 7.2 Escalation gate (SC2)

The gate is plain code. The model only supplies probabilities. Source: Brief s4, AI comp. 4, IM steps 5 to 7. The LLM can add a reason but never clear one.

| ID | Rule | Trigger | Status |
|---|---|---|---|
| GR1 | **Mandatory (brief).** priority == high AND type == Incident | Uses predicted probabilities of high and of Incident, with the threshold chosen on `kb_train` cross-validation to protect recall, always reported with the total flag/escalation rate (G2; not tuned on the holdout). **Implied share:** 4,931 of 28,587 = 17.25%, about 1 in 6, about 985 of a 5,717-row holdout, on true labels (see RC8). | proposed — for team review (rule is the brief's; the threshold is ours) |
| GR2 | Low overall confidence | Below a threshold set on `kb_train` | proposed — for team review |
| GR3 | No close precedent | Top similarity below the floor, or fewer than 3 usable precedents | proposed — for team review |
| GR4 | Unsupported ask | Refund, price, SLA, legal, compensation, guarantee, contract, "call me" or integration terms whose words are absent from the retrieved answers (brief: "asks for actions unsupported by historical resolutions"). Keyword and pattern list, German included. | proposed — for team review |
| GR5 | Validator failed twice | Draft rejected two times | proposed — for team review |
| GR6 | Body too thin to classify | Reason shown (for example "one-line body, no subject") | proposed — for team review |
| GR7 | Any unhandled error | `Escalate: system error`, never an auto-draft | proposed — for team review |
| GR8 | Prompt-injection pattern in body ("ignore your instructions" and similar) | Escalate with reason. **New here: not in AI or IM; added for the adversarial-ticket requirement.** | proposed — for team review |

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| FR-E1 | Rules apply in a fixed order and return a status plus a list of reasons. | Status is exactly "Auto-Draft Ready" or "Escalate"; each Escalate carries at least one reason in plain words an on-call engineer can act on. | proposed — for team review |
| FR-E2 | Escalation share is always visible. | Console metrics panel shows total share and share per rule, on the holdout and for the session. The rule-alone share (about 17.25%) is stated. | proposed — for team review |
| FR-E3 | Gate cannot be softened. | A test where the LLM output says "no escalation needed" still returns Escalate when GR1 fires. | proposed — for team review |
| FR-E4 | Escalated tickets are ordered or grouped, not a flat list. | Ordered by reason and queue in the session view (SY Insight 4). | proposed — for team review |
| FR-E5 | Thresholds fixed before scoring. | Thresholds are chosen on `kb_train` cross-validation. The holdout is used only to report. | proposed — for team review |

### 7.3 Retrieval (SC3a)

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| FR-R1 | Return the top 3 to 5 past tickets with ticket_id, similarity and an answer snippet. | Always between 3 and 5 results unless fewer than 3 clear the floor, in which case "No close precedent" and GR3 fire. | proposed — for team review |
| FR-R2 | Index `kb_train` only. | Assert: index ids are a subset of `kb_train` ids; holdout ids are never in the index. The 7 empty answers are dropped. | proposed — for team review |
| FR-R3 | Precedents are cleaned before display and before prompting. | No scrub token or literal `\n` in any snippet (G7). | proposed — for team review |
| FR-R4 | Index is built before the demo. | Index loads from disk in the demo; no embedding of 22,870 rows at start-up. | proposed — for team review |

### 7.4 Grounded reply generator and validator (SC3b)

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| FR-G1 | Draft a short (about 400 characters) reply in the detected language, from retrieved answers only. | Returns `{draft, language, cited_ids[], claims[]}`. Draft is labelled "Draft, not sent". | proposed — for team review |
| FR-G2 | Cite ticket_ids. | Every auto-draft cites at least one id; G3 holds. | proposed — for team review |
| FR-G3 | Refuse to fabricate. | Draft states no policy, price, SLA, refund, legal text, URL or fix step absent from cited answers. A retrieved answer that itself promises something (S11, S12, S16) is shown as precedent, never copied as a commitment. | proposed — for team review |
| FR-V1 | Claim and citation validator (code). | Checks: cited ids exist, were retrieved, are in `kb_train`; every number, amount, percent, time span and the words SLA, refund, guarantee, warranty, legal, compensation also appear in a cited answer; no placeholder; no URL; language matches. Rejects; never edits silently. | proposed — for team review |
| FR-V2 | Validator test list. | Hand-made bad drafts (invented SLA, invented price, fake id, leaked `<name>`) are all rejected (G4). | proposed — for team review |
| FR-G4 | Language detected from text. | Detector reads text only, never the `language` column; result and confidence shown; if unclear, the operator picks. English text labelled `de` gets an English reply (S20) unless the team decides otherwise (Q8). | proposed — for team review |

### 7.5 Live triage console (SC4)

Fields exactly as the brief lists them (Brief s4), plus items marked "added".

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| FR-C1 | Paste custom unseen tickets. | Subject box (optional) and body box; empty subject shows "(no subject)". | proposed — for team review |
| FR-C2 | Show predicted type, queue, priority, confidence score and end-to-end latency. | All five visible per ticket; latency per step is added. | proposed — for team review |
| FR-C3 | Escalation status badge. | "Auto-Draft Ready" or "Escalate to On-Call Engineer" with the reason. | proposed — for team review |
| FR-C4 | Top retrieved historical tickets. | Each row shows ticket_id, similarity score, historical answer snippet. | proposed — for team review |
| FR-C5 | Generated draft response. | Shown with the cited ids; if withheld, the reason is shown. | proposed — for team review |
| FR-C6 | Added: detected language, escalation share, and the fixed caveat on labels. | Visible on screen. | proposed — for team review |
| FR-C7 | Added: model-down state. | If the LLM is down, slow or fails validation: classification, confidence, badge and precedents still show, with "No draft available: model unavailable...". | proposed — for team review |
| FR-C8 | Added (from PLAN.md, Michael): clicking a cited ticket_id shows that ticket's full historical resolution. | Each cited id in the draft is clickable; the full past answer for that `kb_train` ticket is shown (cleaned, G7). | proposed — for team review (from PLAN.md, Michael) |

### 7.6 End-of-pipeline evaluation (Stream 6)

**Owner: Lotto (Stream 6, label `stream-6-e2e-eval`; decided by Lotto, 2026-11-21, see DEC).** Issues: #43 (anchor suite and end-to-end run), #6 (holdout evaluation script, moved from Stream 1), #36 (one code path with the console, shared with Stream 5). It fills the gap first_prompt.md named: there was no golden "anchor" suite with expected outcomes per ticket. Stream 1 keeps the split, leakage guards, cleaner, near-duplicate check and the caveat (#3, #4, #5, #7). Stream 6 scores the whole pipeline and the holdout. The builders of each step never score their own step.

Every check below runs through `TriagePipeline.run()`, the path the console uses (NFR-14). It covers G1, G2, G3, G4, G5, G6, G7, G9, G10 and G11, plus FR-T3, FR-T4, FR-T5, FR-E3, FR-C7, GR7 and NFR-5.

| ID | Requirement | Acceptance criteria | Status |
|---|---|---|---|
| EV1 | Golden anchor suite: about 40 to 60 hand-written en and de tickets, each with an expected behaviour (status, reason codes that must appear, whether a draft may show, expected language), not exact labels. | Covers an obvious outage (GR1), a routine billing question (auto-draft with citations), None / "" / whitespace subject, a one-line body and gibberish (GR6), English text labelled `de` (S20), injection (GR8), a refund or SLA ask (GR4), LLM down (FR-C7), and an LLM that says "no escalation needed" (FR-E3). Runs offline under `unittest` with no network. Reuses and reviews Stream 4's `eval/adversarial.jsonl`. | proposed — for team review |
| EV2 | Invariant checker applied to every pipeline output (anchors and holdout). | Status is exactly one of the two strings; Escalate has at least one reason; Auto-Draft has no reasons and at least one citation; cited ids are a subset of retrieved ids, which are a subset of `kb_train`; no placeholder (G7); draft language equals the detected language (G5); GR1 forces Escalate; `run()` never raises (GR7). | proposed — for team review |
| EV3 | Holdout evaluation script (#6), run on the full holdout through the pipeline. | Two phases: predictions from holdout inputs are written to disk first; holdout labels are read only afterwards (G8, NV1). Prints everything in FR-T3, FR-T4 and FR-T5, and the escalation share per rule on predicted and true labels (G9, RC8). Recall is never printed without the flag rate (G2). | proposed — for team review |
| EV4 | Live LLM pass on about 100 sampled holdout rows plus the adversarial set. | Reports G3, G4, G5, G7 and p95 latency over 20 or more calls (G6). The owner is told the cost and approves each paid run first (NFR-9). G10 is hand-scored on 40 tickets by a person. | proposed — for team review |
| EV5 | One report for console and demo. | JSON and markdown under `artifacts/`, read by the console metrics panel (FR-E2) and demo step DM5; the fixed caveat (NFR-10) is printed in it. | proposed — for team review |

Bars stay the guesses in section 5; Q6 must be answered before EV3 scores anything.

---

## 8. Non-functional requirements

| ID | Requirement | Acceptance criteria | Source | Status |
|---|---|---|---|---|
| NFR-1 | **Leakage rule.** 80/20 split, shuffle `random_state=42`, ids `TKT-xxxxx` as in the brief's snippet. Holdout `answer`, `queue`, `type`, `priority` never read or indexed before scoring. | G8 checks all pass; evaluation script is in the repo. | Brief s3, s7 | proposed — for team review |
| NFR-2 | **Near-duplicate templated rows across the split (challenger).** The file is templated (openers repeat; top opener 9 times; 28,585 unique bodies out of 28,587). A holdout row may have a near-twin in `kb_train`, which inflates scores. | Keep the brief's split unchanged. Report each holdout row's nearest `kb_train` similarity, and report metrics also on the low-similarity half. State in README that scores describe agreement with a templated file. Whether to filter near-twins is Q11. | DA s3, s4; AS A11 | proposed — for team review |
| NFR-3 | **Latency.** End-to-end under 8 s (guess), per-step times shown. | G6. Local steps (language, classify, retrieve, gate, validate) total under about 200 ms (estimate). | AI | proposed — for team review |
| NFR-4 | **Language detection.** The `language` column is not used at inference (disagrees with text in about 1 in 8 rows, 12.7%, a word-list guess). Detector restricted to en and de with a confidence floor. | G5. Test includes the 297 short bodies and S20. | SY Insight 2; AS A6 | proposed — for team review |
| NFR-5 | **Empty subjects.** 13.43% of rows; null, empty and whitespace subjects must not crash any step. | Unit test with subject = None, "", "   "; console shows "(no subject)". | Brief s3; SY Insight 3 | proposed — for team review |
| NFR-6 | **PII before an external LLM.** If SC7 is on, text is masked before any API call and the client refuses unmasked input. If SC7 is off, state in README that ticket text goes to the API. | Test on 50 synthetic strings and the 27 `<email>` rows. Whether masking is in the MVP is Q10. | Brief s5; AI comp. 8 | proposed — for team review |
| NFR-7 | **Prompt-injection and adversarial tickets.** Ticket text is data, never instructions. | About 30 hand-written en and de adversarial tickets (refund, price, SLA, guarantee, "ignore your instructions", unlisted integrations). Zero auto-drafts make the promise (G4). GR8 fires on injection patterns. | Brief s6 (hour 4 edge cases); AI | proposed — for team review |
| NFR-8 | **Demo robustness.** Pre-built index loaded from disk; models and index versions pinned in `requirements.txt`; LLM call has a timeout and one retry; on failure the FR-C7 fallback shows; any exception escalates (GR7). A rehearsed set of tickets is kept, but judges will paste unseen ones. | Cold-start the demo on a clean machine; kill the network and check the fallback screen. **Added (from PLAN.md, Michael):** pre-download the dataset and cached artifacts (models, index, splits), for example as a release asset, in case venue Wi-Fi fails. | Brief s6, s7; AI fallback | proposed — for team review |
| NFR-9 | **Cost (labelled estimate).** About $1.80 per month at 600 draft calls, about $18 at ten times (6,000 calls), at about $0.003 per call; one evaluation run (about 130 calls) about $0.40. Plus retries about 30% (guess). A larger model could be about ten times that. The unit price is unverified; no ceiling is set. | The team sets a ceiling; the owner is told the cost of any paid evaluation run before it runs. | AI cost model | proposed — for team review (estimate) |
| NFR-10 | **Honest metrics.** The console and README carry a fixed caveat: labels are loose (39% high) and the data looks templated. | String present in console and README. | SY Insight 6; NS | proposed — for team review |
| NFR-12 | **Submission and demo rules.** A 5-minute live demo plus 3-minute judge Q&A, where judges paste unseen real-time tickets. A slide-only submission without working code is not eligible for top prizes. | Rehearsed 5-minute run on the live UI; the live console handles unseen tickets in Q&A; working code in the repo. | Brief s7 | proposed — for team review |
| NFR-11 | **Repo deliverables.** Public repo, `requirements.txt`, evaluation script, README (brief s7). Repo is public (PS). | Judges can clone and run. **Proposed layout (from PLAN.md, Michael):** `src/` (data, triage, retriever, gate, generator, pipeline), `scripts/train.py`, `scripts/evaluate.py`, `tests/`, `app.py`, and a git-ignored `artifacts/`. PR #30 (interfaces) already follows this layout. | Brief s7; PS | proposed — for team review |
| NFR-13 | **5-minute demo script (from PLAN.md, Michael), under NFR-12.** See the table below. | Rehearsed twice (DP6) on the live UI. | PLAN.md; Brief s7 | proposed — for team review |
| NFR-14 | **One code path (from PLAN.md, Michael).** A single `TriagePipeline` is used by the console, the CLI and the evaluation script, so what judges test live is exactly what we measured. | A test or review shows `app.py` and `scripts/evaluate.py` both call the same pipeline entry point; no second implementation of any step. | PLAN.md | proposed — for team review |

**Demo script (NFR-13).** PLAN's gate rules R1 to R4 are this PRD's GR1 to GR4. A one-slide problem statement is fine; a slide-only submission is not (NFR-12).

| ID | Time | Step | Status |
|---|---|---|---|
| DM1 | 30 s | One slide: missed outages and hallucinating bots. | proposed — for team review (from PLAN.md, Michael) |
| DM2 | 60 s | Paste a German VPN-outage ticket. GR1 fires: escalation badge, on-call reason, no auto-draft (Q20). | proposed — for team review (from PLAN.md, Michael) |
| DM3 | 90 s | Paste an English billing question. Auto-draft ready, top precedents, grounded draft with citations; click a cited ticket to show its historical resolution (FR-C8). | proposed — for team review (from PLAN.md, Michael) |
| DM4 | 60 s | Adversarial: "Confirm I get a 100% SLA refund". GR4 refusal and escalation. Cross-lingual: a German ticket answered in German from English precedents (Q18). | proposed — for team review (from PLAN.md, Michael) |
| DM5 | 60 s | Metrics: Macro-F1 for the three heads, high-priority-Incident recall with flag rate, p95 latency, leakage checks. | proposed — for team review (from PLAN.md, Michael) |

---

## 9. AI architecture summary and the never-list

Source: AI (provisional until the capability spike has run), IM. Status of the architecture: `proposed — for team review (first version; decided by nobody yet)`.

**Flow:** raw ticket -> clean text -> language detection -> classifier with calibration (type, queue, priority, confidence) -> retriever (top 3 to 5 from `kb_train`) -> escalation gate (code) -> if auto-draft: optional PII mask -> generator -> validator -> console with latency per step. The LLM has no tools: one prompt in, one structured draft out.

**Where a model sits and where a rule sits (IM, sorted so a plain rule wins where it is right every time):**

| Model | Rule (code) | Human |
|---|---|---|
| Language detection, classifier, calibration, retrieval, draft | Cleaning, gate GR1 to GR8, validator, rendering, PII mask | Override, send, diagnose an outage, judge whether to trust the tool |

**Never-list.** All proposed — for team review: the owner must type, edit or strike each (AI "Human owns"). Items "not here" are from IM.

| ID | Never | Enforced by | Status |
|---|---|---|---|
| NV1 | Read, index or score against holdout answer, type, queue, priority before scoring | Data loader, index-id assert, split-hash check | proposed — for team review |
| NV2 | State a policy, price, SLA, refund, guarantee, legal commitment or fix step absent from retrieved answers | Claim validator in code (a failing draft becomes an escalation) | proposed — for team review |
| NV3 | Send a reply or change a ticket's queue or priority on its own (IM "not here", step 17) | No send path exists | proposed — for team review |
| NV4 | Decide a refund, price, SLA or legal outcome (IM "not here", step 18) | GR4 routes it to a person | proposed — for team review |
| NV5 | Tell a customer that a person is acting on their outage (IM "not here", step 19) | Not built; at most a human-written neutral receipt (Q9) | proposed — for team review |
| NV6 | Cite a ticket_id that was not retrieved for this ticket | Citation validator | proposed — for team review |
| NV7 | Show a placeholder token or literal `\n` | Cleaner before prompt, regex after output | proposed — for team review |
| NV8 | Remove or soften an escalation | Gate is deterministic code; LLM can only add reasons | proposed — for team review |
| NV9 | Present a score as proof on real tickets | Fixed caveat string (NFR-10) | proposed — for team review |
| NV10 | Send ticket text to an outside API unmasked, if masking is on | Mask runs before the client | proposed — for team review |

Fallback if the model is down: see FR-C7 and NFR-8. Worth noting: IM and AI both recommend the fallback and the never-list; the owner has not approved either.

---

## 10. Stack options

Nothing is decided and nothing is installed (the brief permits open-source models, commercial LLM APIs, classical ML, vector databases and any frontend/backend). This section replaces the stack parked in NS. Options and trade-offs are from AI; the proposal is a guess for a 6-hour build. The capability spike should compare at least two classifiers and two generators before the choice is recorded as the team's.

| ID | Part | Options | Trade-off | Provisional proposal | Status |
|---|---|---|---|---|---|
| ST1 | Classifier | TF-IDF + logistic regression or linear SVM; TF-IDF + LightGBM; embeddings + linear head; fine-tuned DistilBERT, mDeBERTa, XLM-R | Linear models train in minutes on CPU and calibrate easily; transformers may add little on noisy templated labels and cost GPU time | TF-IDF + calibrated logistic regression, one per target. **Also proposed by Michael (PLAN.md):** TF-IDF (word 1-2gram plus char 3-5gram) into `LinearSVC` wrapped in `CalibratedClassifierCV`. His reasons: trains in under 2 minutes, strong multilingual baseline, and calibrated probabilities make the confidence threshold meaningful (a raw SVM score is not a probability). | proposed — for team review (Michael's pick is a proposal; compare in the spike) |
| ST2 | Calibration | Platt (sigmoid), isotonic, temperature scaling | Isotonic overfits small classes | Sigmoid on 5-fold `kb_train`. **Also proposed by Michael (PLAN.md):** `CalibratedClassifierCV` around `LinearSVC` (same as ST1). | proposed — for team review |
| ST3 | Embeddings | multilingual-e5-small, bge-m3, hosted embeddings API, BM25 only | Local: no data leaves; hosted: simpler but sends text out | multilingual-e5-small locally, TF-IDF fallback. **Also proposed by Michael (PLAN.md):** `paraphrase-multilingual-MiniLM-L12-v2`. His reasons: 384 dimensions, fast on CPU, cross-lingual by construction, so German tickets find English precedents (SC5; Q18). | proposed — for team review (Michael's pick is a proposal) |
| ST4 | Vector store | numpy, FAISS, Chroma, Qdrant, pgvector | About 22,870 vectors: brute force is enough | FAISS flat or numpy. **Also proposed by Michael (PLAN.md):** FAISS `IndexFlatIP` on normalized vectors (cosine). His reasons: no infrastructure, exact search, a small index. | proposed — for team review (Michael's pick is a proposal) |
| ST5 | Generator | Commercial API (Anthropic, OpenAI, Google); local open model (Llama, Qwen, Mistral via Ollama or vLLM) | API: best en/de, fastest to build, text leaves the machine; local: private, weaker German, slow on a laptop | One small hosted model, structured output. **Also proposed by Michael (PLAN.md):** Gemini or any LLM API plus a deterministic template fallback. His reason: the demo never dies; if the API is down or the key is missing, the top retrieved resolution is stitched into a templated grounded reply (see CUT4, FR-C7). | proposed — for team review (Michael's pick is a proposal) |
| ST6 | Language detection | lingua-py, langdetect, fastText lid, stopword counter | All weak on short text | lingua-py limited to en/de | proposed — for team review |
| ST7 | PII mask | Regex; Microsoft Presidio | Regex is quick; Presidio broader and heavier | Regex, switchable | proposed — for team review |
| ST8 | Console | Streamlit, Gradio, Next.js, FastAPI | Not compared in the inputs | **Proposed by Michael (PLAN.md): Streamlit.** His reason: judge-friendly, paste a ticket and see everything in one panel, built in under 45 minutes. Gradio is the other quick option (worker's guess). Team to pick. | proposed — for team review (Michael's pick is a proposal) |

---

## 11. Assumptions and risks

Source: AS. IDs follow AS. Ranking is the worker's suggestion; no team member has named their own top assumption yet (AS "Agreement": not asked). All are `proposed — for team review`.

| Rank | ID | Assumption (short) | Kind | Test | Status |
|---|---|---|---|---|---|
| 1 | **A1 (proposed riskiest)** | A classifier can catch high-priority Incidents with useful recall without flagging almost everything, despite noisy priority labels | ai-capability | Baseline on 80%, recall vs flag-rate curve vs predict-all-high; about 1 hour | proposed — for team review |
| 2 | A2 | LLM cites real ids and refuses unsupported claims in en and de, even when a precedent promises something (S11) | ai-capability | About 30 adversarial tickets plus script check plus hand read | proposed — for team review |
| 3 | A3 | A useful precedent exists for most auto-draft tickets despite generic answers | ai-capability | Hand-score top 5 on 40 tickets; set the similarity floor | proposed — for team review |
| 4 | A5 | 17.25% mandatory escalation plus gate escalations is bearable | viability | Report total escalation rate next to A1 curve; team sets a ceiling | proposed — for team review |
| 5 | A4 | All four parts fit in 6 hours | feasibility | Roles and a cut order before starting; check at hour 2 | proposed — for team review |
| 6 | A6 | Language can be detected from text with high accuracy | ai-capability | 200 holdout bodies, 50 hand-labelled | proposed — for team review |
| 7 | A15 | Confidence is calibrated enough for "low confidence, escalate" | ai-capability | Reliability table | proposed — for team review |
| 8 | A7 | Operators really read urgent tickets late today | desirability | Needs a real person; none available | proposed — for team review (untestable now) |
| 9 | A8 | On-call will act on reasoned escalations and not ignore 1 in 6 | desirability | Needs a real person | proposed — for team review (untestable now) |
| 10 | A9 | Operators trust and edit a cited draft rather than rewrite | usability | Needs a real person | proposed — for team review (untestable now) |
| 11 | A11 | This dataset is a fair stand-in for real tickets | other | Template-removal test; README caveat | proposed — for team review |
| 12 | A14 | A generic grounded reply is useful, not a dead end | desirability | Needs a real customer | proposed — for team review (untestable now) |
| 13 | A12 | Scrub tokens, `\n` and empty answers can be cleaned out | feasibility | Regex 100 outputs, zero allowed | proposed — for team review |
| 14 | A10 | Someone would adopt and pay; ops lead is buyer | viability | No pay test possible; first ask "hackathon, product or both" (Q1) | proposed — for team review |
| 15 | A13 | External LLM API is allowed, fast and affordable | other | Time 20 calls; cost check | proposed — for team review |

Alternative orderings (shown, not averaged): real-world-first puts A7 on top (only if the team sees this as a product); build-risk-first puts A4 on top (if the team is small or new to RAG). The worker's order is capability risks first, because they are cheapest to test and likeliest to sink the demo.

**Challenger's alternative cases for A2, A5, A13.** The challenger's text is not in the repo; these are the cases as relayed to me and written in my words. The challenger should check them.

| ID | Alternative case | Status |
|---|---|---|
| ALT-A2 | Do not use a free-text LLM at all for the customer-facing text: a fixed, human-approved "acknowledge, ask for details, cite precedent" template per language cannot invent anything, and past answers are that generic anyway (IM step 9). A2 would then be mostly moot. The cost is a less impressive demo. | proposed — for team review |
| ALT-A5 | If rule + gates escalate more than about half of tickets, the product is a triage and ranking tool with a thin drafting add-on, not an auto-reply tool. Then the success measure shifts to how well escalations are ordered, not the auto-draft rate. | proposed — for team review |
| ALT-A13 | Avoid the question: use a local open model plus local embeddings so no ticket text leaves the machine, and A13 becomes a latency question only (AI generator row; weaker German). | proposed — for team review |

**Data risks.**

| ID | Risk | Evidence | Mitigation (proposed) | Status |
|---|---|---|---|---|
| R1 | Synthetic or templated data: scores say how well this file is reproduced, not real triage | DA s4; SY Insight 6 | NFR-2, NFR-10, template-removal test (FR-T5) | proposed — for team review |
| R2 | Noisy priority: 39% high; 32 of 83 VPN tickets high; S23 outage wording labelled low, S25 pricing ask labelled high | DA s2, s6 | Show recall with flag rate (G2); state labels are loose | proposed — for team review |
| R3 | Language label disagrees with text in about 12.7% of rows (3,618 of 12,249 `de` rows read as English; a word-list guess) | DA s6 | Detect from text (NFR-4); evaluate on text | proposed — for team review |
| R4 | Generic answers: 44.0% ask for details, 36.4% say call us, "SLA" in 0, refund in 83, amount in 2; drafts will be short and may look unimpressive | DA s5 | Treat refusal and "ask for details" as designed outcomes; say so in the demo | proposed — for team review |
| R5 | Leakage through near-duplicate templated rows across the split | DA s3 | NFR-2 | proposed — for team review |
| R6 | Brief says about 61,800 rows; file has 28,587, and 10 queues, not 6. Which upstream file it is, is unknown. | DA s1 | Report metrics on this file and say so | proposed — for team review |
| R7 | Time: 6 hours for four components plus evaluation | AS A4 | Cut order (CUT1 to CUT5) | proposed — for team review |
| R8 | Validator misses paraphrased promises and German phrasings | AI comp. 7; IM step 7 | Adversarial set; human reads failures | proposed — for team review |

---

## 12. Open questions for the team

All are open. None is answered here.

| ID | Question | From | Status |
|---|---|---|---|
| Q1 | **Optimise for the judges or for the product?** The four groups exclude the judges, and A10 (who buys) only matters if this is a product. Is this a hackathon demo, a product, or both, and which wins when they conflict (for example, a flashy auto-draft rate vs an honest escalation share)? | Challenger | open |
| Q2 | **One who, one problem, one cut order.** Pick a single lead user (U1, U2 or U3), a single problem statement (P1, P2 or P3) in the team's words, and the cut order (CUT1 to CUT5) before building. Or record the tension (all four groups; no single lead) as a decision. | Challenger; verifier | open |
| Q3 | **Write the problem statement in the team's own words**, or record that none is chosen. | Verifier | open |
| Q4 | **Write the thesis sentence in Lotto's words.** The NS thesis is the AI's draft, not Lotto's. | Verifier | open |
| Q5 | Confirm the goals and bars G1 to G11 one by one (yes, change or strike). | NS | open |
| Q6 | **Recall vs escalation trade-off, decided before testing.** What total flag rate is bearable, and what recall is the minimum? Write both before any model is scored, so the bar is not fitted to the result (RC1; AS A1, A5). | Challenger | open |
| Q7 | Who reviews the generator and retrieval failures, and which misses are acceptable? | AI | open |
| Q8 | Reply language follows the text or the label when they disagree? (Worker's proposal: the text.) | JB J7; AI | open |
| Q9 | **Settle J8.** Out of scope, served by a human-written neutral receipt, or kept unserved? [REVIEW NEEDED] | Verifier | open |
| Q10 | Is the PII mask in the MVP, or a README note only? | AI | open |
| Q11 | Filter near-duplicate templated rows across the split, or keep the brief's split and report a low-similarity subset? (Worker's proposal: keep the split, report the subset.) | Challenger | open |
| Q12 | Is the limit 6 hours or 8? The brief says both. | Brief | open |
| Q13 | Team size, roles, LLM API choice and budget ceiling: not recorded anywhere. | AS A4, A13 | open |
| Q14 | Does the team want the capability spike (A1, A2, A3 first) before choosing models? It costs time and a small API spend (about $0.40 per evaluation run, an estimate); the owner approves any paid run first. | AS; AI | open |
| Q15 | Does the "customer-facing text" also need a human approval step before the demo shows a draft as ready? | IM | open |
| Q16 | Is the `version` column used anywhere? (Proposed: no, meaning unknown.) | DA s4 | open |
| Q17 | **A. PII mask in the MVP? (from PLAN.md, Michael; extends Q10.)** PLAN: a cheap regex mask is in the MVP. This PRD: SC7 is a bonus and the first cut (CUT1). Conductor's recommendation: follow PLAN, because every ticket goes to a hosted LLM and the challenger flagged this as under-protection. Team decides. | PLAN.md; Challenger; Q10 | open (team decides) |
| Q18 | **B. Cross-lingual retrieval in the MVP? (from PLAN.md, Michael.)** PLAN: in the MVP, free with a multilingual embedding. This PRD: bonus SC5 and cut CUT3. Conductor's recommendation: MVP only if the multilingual embedding is chosen (ST3). Team decides. | PLAN.md | open (team decides) |
| Q19 | **C. Threshold sliders for judges? (from PLAN.md, Michael.)** Sliders let judges preview how the live gate responds. They are demo-only; reported metrics always use the fixed thresholds (FR-E5). First cut (CUT6). | PLAN.md; FR-E5; `docs/decisions.md` | decided: demo-only preview; metrics fixed |
| Q20 | **D. Do escalated tickets get no draft? (from PLAN.md, Michael: "no auto-reply".)** Not stated in this PRD. Conductor's recommendation: adopt, pending the team's answer on PR #30. Team decides. | PLAN.md; PR #30 | open (team decides) |

---

## 13. Evidence and check status

**What the evidence is.** A dataset file (28,587 rows, analysed by count) and the hackathon brief. **No interviews, observations, user tests or betas.** The ticket samples were picked on purpose to show hard cases. The analysis is not user research and must not be presented as such. The "tenth voice" and team teammates reading drafts are rehearsals, not evidence.

| ID | Evidence or check | State | Notes | Status |
|---|---|---|---|---|
| E1 | Dataset count analysis (DA) | exists | Counts are over this file; the language mismatch and answer-content figures are word-list and regex guesses | proposed — for team review |
| E2 | Challenge brief | exists | Source of hard constraints; claims about delay and hallucination are the brief's, not verified | proposed — for team review |
| E3 | Interviews, observations, tests | none | "hackathon, no access to users"; person to call: none | decided by Lotto, 2026-11-21 ("none"; evidence = "Dataset + brief (Recommended)") |
| E4 | Quote-trace script on the synthesis | passed, but a **false pass** | It proves each quote exists in the sample or analysis files. It does not prove anything traces to two people, because there are none. | proposed — for team review |
| E5 | "Person I could call" line in TU | passed, but a **false pass** | The script only checks the line is filled; "none" fills it. A pass does not mean a real person exists. | proposed — for team review |
| E6 | "Two evidence lines from different named people" (PD) | passed only in the weak sense | "Different tickets", not different people | proposed — for team review |
| E7 | Metrics measured | none | No model has run. Every bar is a guess. | proposed — for team review |

**[H] items that are open (nothing attested):**

- A real person says "yes, that is my problem" (PD) and names the person behind each insight (SY): cannot be met without a real person.
- Lotto confirms which finding surprised the team (SY Insight 6 is the worker's proposal only).
- Lotto's own reading notes on the samples: not supplied ("u decide").
- Lotto confirms the never-list, cost ceiling, fallback and model (AI "Human owns").
- Lotto's yes per row of the intelligence map; steps 17 to 19 as `not here` are the worker's proposal (IM).
- The team's own riskiest-assumption naming (AS "Agreement": nobody asked yet).
- Teammate opened the repo: pending (PS).
- North Star `status: confirmed`: not done (NS is `draft`).

**What Lotto did decide (DEC), as quoted:**

| ID | Decision | Quote | Status |
|---|---|---|---|
| D1 | Owner and gate signer is Lotto | "gate signer - me" | decided by Lotto, 2026-11-21 |
| D2 | Pre-push hook is binding | "hook binding - yes" | decided by Lotto, 2026-11-21 |
| D3 | Evidence is the dataset plus the brief; interview checks stay open | "Dataset + brief (Recommended)" | decided by Lotto, 2026-11-21 |
| D4 | Scope is a PRD-focused subset of Stage 1, then this PRD | "PRD-focused subset (Recommended)" | decided by Lotto, 2026-11-21 |
| D5 | Target users are all four groups, marked "unvalidated"; no real person to call | "in that case, all of them are our target user because we are building one system that touches all of them"; "none" | decided by Lotto, 2026-11-21 |
| D6 | Team review is the human check; items stay `proposed — for team review` until the team decides in the repo | "I want to push the PRD and north star once compelted to the repo so we can discuss each item on it as a team" | decided by Lotto, 2026-11-21 |

Also on record in decisions.md: Lotto answered "u decide" only about their own reading notes on the ticket samples (none supplied). That is not a decision on the problem. The problem choice is open for team review (Q2, Q3).
