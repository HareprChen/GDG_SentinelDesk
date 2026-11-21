<!-- produced-by: witness-worker | unit: cp-1-research-synthesis | date: 2026-11-21 -->
# Research synthesis

Status: **proposed**. Nothing here is decided. The owner has not ranked, interpreted or confirmed anything below.

## Adaptation: read this first

The unit expects each insight to trace to two or more **named people** from interviews. There are none: the owner's recorded choice is "Dataset + brief (Recommended)", and interview-only checks stay open, reason "hackathon, no access to users" (docs/decisions.md, 2026-11-21).

So here:

- Sources are **ticket samples** (S01 to S25, in `ticket-samples.md`) and **counted figures** (`dataset-analysis.md`). Each insight traces to at least two of these. Where an evidence line says `S09 sample` or `dataset count` in the "person" slot, that is a source label, not a person.
- Every insight is marked **evidence: artifact analysis, not interviews**. Nobody was interviewed, watched or tested. The tenth voice and this file are not user evidence.
- The two sources are not independent. The samples were drawn **on purpose** from the same file the counts come from, to show hard cases (fixed seed 7 inside each group). They illustrate; they do not prove how common something is. The counts do that.
- The file looks synthetic or templated (Insight 6). Everything is a statement about this file, not about real customers.
- **People-trace check stays open.** The script `check_insight_trace.py` can only check that a quote is in a file. A PASS from it here is a quote-trace pass, not proof that anything traces to people (see "Check result").
- `docs/discovery/research/coding/<person>.md` files were not written: there are no people to code. The sample file plays that role.

## In two minutes

1. **Priority labels are noisy.** 39% of all tickets are "high"; only 32 of 83 VPN tickets are. A classifier trained on them will learn noise, and "High-Priority Incident Recall" is only as meaningful as the labels (medium confidence).
2. **The language label cannot be trusted for the reply language.** About 1 in 8 rows disagrees with the label when read as text (medium).
3. **13.43% of subjects are empty**, including 1,523 high-priority tickets. Triage has to work on the body alone (high on the count).
4. **The mandatory rule sends 17.25% of traffic to humans** (about 1 in 6). That is a large, fixed queue before any model uncertainty. The product should show why and in what order (high on the count, medium on what it means).
5. **Historical answers are thin.** They mostly ask for details or say "call us". "SLA" appears in 0 answers. Grounding supports acknowledge, ask, follow up. It does not support policy, so refusal and escalation will be common, not rare (high on counts, medium on the implication).
6. **The data is templated, and some "customer" bodies read like agent replies.** This was a surprise to the worker; the owner has not confirmed that it surprised the team (medium).

What the team should do: discuss these as a team in the repo review (see "Owner's reading"). Do not treat any of this as user research.

## Insights

### Insight 1: Priority labels are only loosely tied to the text

- **Finding:** Priority does not follow wording or type in a way a person would predict. Requests are 33% high, 39% of all tickets are high, and the brief's own example (a VPN failure) is high in only 32 of 83 VPN tickets here.
- **So what:** Do not present priority accuracy as proof of triage quality. Report High-Priority Incident Recall with the caveat that the labels are weak. Show a confidence the human can distrust. A label-noise ceiling should be assumed before anyone tunes the model.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** medium. The counts are high confidence. "Noisy" is a reading: the file has no ground truth for what the right priority was, and whether labels were human or generated is not recoverable.
- **Surprised us:** no
- **Contradicted by:** S09 is labelled medium with "VPN" in the text, but it is a marketing-report ticket, not a real outage. It is not a clean counter-example to the brief's scenario and should not be quoted as one. Dataset section 6 notes the keyword test is a word-list guess.

**Evidence:**

- S23 sample (docs/discovery/research/dataset/ticket-samples.md): "The sluggish platform performance is impacting the team's overall productivity and workflow."
- S25 sample (docs/discovery/research/dataset/ticket-samples.md): "Customer Support is reaching out to inquire about billing options, payment plans available for data analytics and investment optimization services."
- S09 sample (docs/discovery/research/dataset/ticket-samples.md): "Preparing a report on the marketing agency's digital campaign reveals underperformance caused by inconsistent data from SQL Server and VPN-Router connectivity problems."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "The brief's own example (VPN failure for hospital telemedicine) would have been labelled medium or low in 61% of VPN tickets here."

Sample readings (labels from the file): S23 is an urgent-sounding performance complaint labelled **low**. S25 is a pricing question labelled **high** (a Request, so the mandatory rule does not fire). S22 is a high Incident in the Human Resources queue about portfolio data loss, with an empty subject.

### Insight 2: The `language` column is not a reliable guide to the reply language

- **Finding:** 3,618 of 12,249 rows labelled `de` read as English, and 3,419 of those `de` rows have English answers. Only one `en` row reads as German. The brief says reply "in the requester's native language" and detect language "from raw text", which would disagree with the label in about 12.7% of rows.
- **So what:** Detect language from the text, and say so in the UI. Decide, and write down, what to do when the text language and the label disagree. Evaluate language handling on text, not on the column. The owner decides which rule to follow.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** medium. The mismatch figure is a word-list guess, which the analysis file itself flags for spot-checks.
- **Surprised us:** no
- **Contradicted by:** nothing yet. The German samples (S05, S06, S07) read as German, so the issue is one-directional.

**Evidence:**

- S20 sample (docs/discovery/research/dataset/ticket-samples.md): "Dear Customer Service, I am reaching out to request an update on the integration of the Smart Medical Dispenser with MongoDB-related tools."
- S04 sample (docs/discovery/research/dataset/ticket-samples.md): "The data analysis platform is experiencing slowness."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "3,618 of 12,249 `language == de` rows read as English."

(S20 and S04 are both labelled `de`; their bodies are English.)

### Insight 3: Many tickets arrive with no subject, and some with almost no body

- **Finding:** 3,838 tickets (13.43%) have an empty subject, 16.0% of English rows. The gap is spread across all types and priorities: 1,523 high-priority tickets and 1,515 Incidents have none. 297 bodies are under 40 characters. Version 51 has none, which hints the gap comes from one batch (unconfirmed).
- **So what:** The triage input is "body, sometimes plus subject". Test with empty subjects and one-line bodies as the normal case, not an edge case. The console should not look broken when the subject is blank. Do not use `version` as a feature without finding out what it means.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** high for the counts; medium for the claim that an empty subject makes triage harder (not tested on any person or model).
- **Surprised us:** no
- **Contradicted by:** nothing yet.

**Evidence:**

- S19 sample (docs/discovery/research/dataset/ticket-samples.md): "require assistance in optimizing investments via H2O.ai financial analytics tools"
- S18 sample (docs/discovery/research/dataset/ticket-samples.md): "Diese Probleme werden berichtigt."
- S17 sample (docs/discovery/research/dataset/ticket-samples.md): "request for enhancements in data analytics tools to improve investment optimization and decision-making efficiency."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "So 1,523 high-priority tickets have no subject, and 1,515 Incidents have none."

### Insight 4: The mandatory escalation rule sends about 1 in 6 tickets to a human, and many of them are vague

- **Finding:** `priority == high AND type == Incident` matches 4,931 of 28,587 tickets (17.25%), the same in English and German. On a 5,717-row holdout that is about 985 forced escalations. 52% of them (2,560) sit in Technical Support. Several of the sampled high Incidents are one-line or generic (S01, S04), and one says the tools "function properly" (S05).
- **So what:** The auto-draft path covers at most about 83% of tickets, and less once confidence gates apply. A human queue that large will not be read evenly, so the escalation badge needs a reason, and the product should rank or group escalations (for example by queue or by similar bursts) rather than present a flat list of 1 in 6. State the base rate in the demo. The rule itself is the brief's, so it is not ours to change; what the product does around it is.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** high on the count; medium on what it means for operators (inferred, nobody asked).
- **Surprised us:** no
- **Contradicted by:** nothing yet. Note that S25 is a high-priority Request: it does not fire the rule, so "high" alone is not an escalation.

**Evidence:**

- S01 sample (docs/discovery/research/dataset/ticket-samples.md): "The SaaS platform is encountering integration issues with third-party applications."
- S04 sample (docs/discovery/research/dataset/ticket-samples.md): "The data analysis platform is experiencing slowness."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "About 1 in 6 would go to a human on this rule alone, before any low-confidence or no-precedent escalation."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "The demo "Auto-Draft Ready" path covers at most about 83% of tickets, and less once confidence gates apply."

### Insight 5: The historical answers are thin, so honest grounding means mostly asking, referring or refusing

- **Finding:** Of 28,587 answers, 44.0% ask the customer for more information, 36.4% carry a `<tel_num>` (typically "call us"), and 12.6% say they will investigate. Only 98 state a time, 83 mention a refund, 138 mention "policy", 2 give an amount, and "SLA" appears in 0. A few promise things the brief warns about: S11's historical answer says it will "process the necessary refund".
- **So what:** A grounded draft can acknowledge, ask for details and promise follow-up. It cannot state policy, price, SLA or fix steps, because the knowledge base barely has them. So:
  - Refusal or escalation should be a normal, designed outcome for any ticket that asks for a policy, price or guarantee.
  - An output check for numbers and "SLA / refund / guarantee" not present in the retrieved answers is feasible and cheap.
  - Retrieved answers that themselves promise a refund (like S11) are precedent, not policy. Copying them is the failure the brief names.
  - Empty answers (7, for example S24) and scrub tokens (47.4% of answers) must be dropped or flagged before indexing.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** high on counts (regex-based, so approximate); medium on the implications.
- **Surprised us:** no
- **Contradicted by:** not all answers are empty of content. S08's answer works through network drives under VPN mapping. The generic pattern is dominant, not universal.

**Evidence:**

- S06 sample (docs/discovery/research/dataset/ticket-samples.md): "Um das Datenanalyseproblem zu besprechen und Lösungsmöglichkeiten zu besprechen, kontaktieren Sie bitte unser Team unter dem Telefonnummer <tel_num>."
- S09 sample (docs/discovery/research/dataset/ticket-samples.md): "Conduct an investigation and contact <tel_num> for further details on the resolution."
- S11 sample (docs/discovery/research/dataset/ticket-samples.md): "We will investigate the issue with the duplicate charges and process the necessary refund."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "Concrete policies, prices, SLA terms, links and steps are almost absent."

### Insight 6: The data is templated, and some "customer" messages read like agent replies

- **Finding:** Scrub tokens (`<name>`, `<tel_num>`, `<acc_num>`) are in about 47.4% of answers, literal `\n` strings sit in bodies, and openers repeat ("Dear Customer Support, I" 729 times). Some bodies do not read like a customer writing. S24's body is an apology and a request for details, written as a support agent would, with an empty answer next to it. S05 is a German "problem" ticket labelled high Incident whose first sentence says the tools "funktionieren ordnungsgemäß" (work properly).
- **So what:** Treat every number in this synthesis as true of this file only. Metrics measured here (Macro-F1, High-Priority Incident Recall) say how well the system reproduces these labels, not how well it would triage real tickets. Say that in the README and demo so nobody over-claims. Clean `\n` and scrub tokens before embedding and display; a reply must never show `<name>`. This also means the real operators' world (what they ignore, what workarounds they use) is not visible here at all.
- **Evidence type:** artifact analysis, not interviews
- **Confidence:** medium. That the text is templated is a guess from the signs; origin and who set the labels are unknown.
- **Surprised us:** yes. Proposed by the worker only; the owner has not said whether it surprised them or the team, and that confirmation is an open [H] item.
- **Contradicted by:** nothing yet. The 28,585 distinct bodies out of 28,587 show the texts are not copies, only templated in style.

**Evidence:**

- S24 sample (docs/discovery/research/dataset/ticket-samples.md): "We are sorry to hear that you are experiencing issues with data integration for your financial analysis tools and scanners."
- S05 sample (docs/discovery/research/dataset/ticket-samples.md): "Die digitalen Werkzeuge der Marketingagentur, einschließlich Produkte wie Symantec, QuickBooks und Cisco Webex, funktionieren ordnungsgemäß."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "Treat it as realistic-looking generated support text, which is a guess from the signs below, not a confirmed origin."
- dataset count (docs/discovery/research/dataset/dataset-analysis.md): "inside bodies (two characters), not real line breaks."

## What each of the four groups might need (inference)

**This section is inference.** It is not a finding. No member of any group was interviewed; the owner has "none" as the person to call for every group. Each line points to the insight it leans on.

- **L1 helpdesk agent.** Probably needs to work with blank subjects and short bodies (Insight 3), see why a ticket was escalated and why (Insight 4), see the precedents behind a draft, and never meet a `<name>` or an invented policy in a draft (Insights 5, 6). Guess: they need to be able to override a label they distrust (Insight 1).
- **On-call engineer.** Probably needs to be paged only with a stated reason, with the type, queue, priority and evidence, and a way to tell a real outage from a vague "slowness" ticket (Insights 1, 4). Guess: a flat list of about 1 in 6 tickets would be ignored. What really wakes someone up cannot be learned from this file.
- **Ops / helpdesk lead.** Probably needs numbers they can believe: honest holdout metrics with the label-noise and templated-data caveat (Insights 1, 6), the escalation rate (Insight 4), and a visible check that drafts do not invent SLA, refund or price terms (Insight 5). Guess only: whether this person is the buyer.
- **Requesting customer.** Probably needs a reply in the language they wrote in (Insight 2), no promise nobody agreed to (Insight 5), and an urgent report to reach a human (Insight 4). Guess: a "call us" reply (36.4% of historical answers) may be acceptable or may be a dead end; the file cannot say.

## Contradictions and outliers

- **Samples are purposive, not representative.** They were picked to show hard cases. Do not read their mix as the file's mix. Counts carry the weight.
- **S09 (VPN, medium)** is not a real outage; it should not be used as a counter-example to the hospital-VPN scenario in the brief. Kept here so it is not quietly dropped.
- **S11 (refund promised in a historical answer)** cuts against "no refund policy exists". Refund is rare (83 answers), but where it appears it is a promise, not a rule.
- **S08 (substantive answer)** cuts against "answers are generic". A minority of answers have real content.
- **S05 (body says tools work, labelled high Incident)** may be a label error or a generation error. Not resolved.
- **Brief versus file:** 28,587 rows, not about 61,800; 10 queues, not 6. This affects the 80/20 split sizes but not the insights above.
- **No owner interpretation yet** for any of these. The owner's reading is not recorded, see below.

## Notes no insight cites

- `ticket-samples.md` S02, S03, S07, S12, S13, S14, S15, S16, S21: illustrative, not needed for any insight. They are not contrary evidence: S07 is a hospital VPN high Incident with a "forward to security team" answer (consistent with Insight 4); S21 is a one-line outage body (consistent with Insight 3).
- `docs/discovery/research/observations/README.md`: a README with no observation notes in it. Not evidence.
- `docs/discovery/research/brief/challenge-brief.md`: used for context (the VPN scenario, "native language", hallucination risk), not quoted as evidence of user behaviour.

## Owner's reading

**Not written.** `owner-dataset-read.md` does not exist. On 2026-11-21 the owner was asked for their own reading notes on the ticket samples and replied: "u decide". The owner also said the North Star and PRD will be pushed to the repo "so we can discuss each item on it as a team".

Recorded plainly: no owner reading of the samples was given. The planned human check is the team review of these documents in the repo. It has not happened yet. Until it does, these items stay **open** and unattested:

- [H] The team can name the people behind each insight. Open. There are no people (hackathon, no access to users).
- [H] The owner confirms which finding surprised the team. Open. Insight 6 is the worker's proposal only.
- Human-owned acts, not done by any agent: interpreting the contradictions above, ranking which insight matters most, and choosing how to share this and with whom.

## Check result

`check_insight_trace.py` printed PASS (6 insights) with one WARN (observations/README.md, not evidence; listed above). **This is a false pass for its purpose.** It only proves each quote is found in one of two files (`ticket-samples.md`, `dataset-analysis.md`) and that two different labels were given. It does not prove any insight traces to two people, because there are none. The people-trace [M]/[H] intent stays open. The verifier should treat the PASS as "quotes exist", nothing more.
