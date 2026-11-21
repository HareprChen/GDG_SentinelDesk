---
status: draft            # draft | confirmed. Only the human sets "confirmed".
confirmed-by:            # the human's name; empty until confirmed
date:                    # YYYY-MM-DD of the last confirmation or edit
source: discovery        # discovery | scan
scan-sources: []         # scan only: the files the draft was read from, as [README.md, docs/prd.md] or as "- path" lines
---
<!-- produced-by: architect-worker | edited-by: architect-worker (verifier fixes) | unit: cp-1-draft-the-product-north-star | date: 2026-11-21 -->

# North Star: SentinelDesk

> **DRAFT for team review. Nothing here is confirmed.** Every item is proposed until the team decides in the repo. The PRD is at `docs/draft_PRD.md`.

<!-- Every agent reads this file before substantive work. Everything below was written by the AI
worker and is proposed for team review. The owner has not written a who or thesis sentence of
their own; only the two quotes in "Who it is for" are the owner's words, copied exactly from
docs/decisions.md and docs/discovery/target-users.md. Evidence is a dataset file plus a brief;
no person was interviewed (owner: "hackathon, no access to users"). -->

## Who it is for

<!-- proposed -->

**The tension, shown open (not resolved by the AI). The team decides in the repo.**

1. **The owner's words (exact, Lotto, 2026-11-21):** "in that case, all of them are our target user because we are building one system that touches all of them". Owner's choice (a): "Keep the four groups, marked "unvalidated"...". The four groups are the L1 helpdesk agent, the on-call engineer, the ops/helpdesk lead and the requesting customer (docs/discovery/target-users.md). All four stay unvalidated: no real person to call.

2. **PROPOSED single lead who (AI draft, not the owner's words, status: draft):** the L1 operator at the console, on a shift where the inbox is mixed. She reads a raw ticket, often with no subject (13.43% of tickets) or a one-line body, and must decide type, queue and priority, then decide whether to trust a drafted reply. She is the only one of the four who touches every ticket and reads the draft and its cited precedents before anything is sent (target-users.md; brief: console shows the badge, precedents and draft). The other three are served through her: the on-call engineer receives what she escalates, the lead answers for what she sends, the customer sees only her reply. Her situation is a guess; nobody has watched an operator.

   Why this lead (guesses from the brief and synthesis): the console is the one surface the brief demands; escalation (about 1 in 6 tickets are high-priority Incidents by true label) and refusal (answers hold almost no policy) both land on her screen first.

   Other options for the team: keep the owner's four groups as one sentence (the linter does not catch this, a linter gap: four groups are still a category, not one person, and the team must resolve it by keeping the four groups or picking a lead); or lead with the on-call engineer (acts only on escalations, but is less visible in the brief's console); or the ops lead (likely buyer, unconfirmed, may never touch the console).

## The thesis

<!-- proposed -->

PROPOSED, AI draft, not the owner's words (status: draft). For the first time, an operator can see in one screen what a ticket probably is, whether it must go to a human and why, and which past tickets a drafted reply stands on. When the system cannot back a claim, it says so and sends the ticket to a person instead of inventing a policy, price or guarantee. The worst tickets stop waiting in the same inbox as the easy ones.

<!-- Sources: brief, section 1 ("delaying escalation by hours"; "invent unsupported product integrations, fabricate SLA refund guarantees"); synthesis Insights 4 and 5. -->

## Principles

<!-- All five principles are proposed. Each is stress-tested below against two decisions from the inputs. -->

### Refuse what the history cannot back
<!-- proposed -->

A draft never states a policy, price, SLA term, refund promise, legal guarantee or fix step that is not in the retrieved answers. Retrieved answers that promise something (S11: "process the necessary refund") are precedent, not policy. Basis: "SLA" is in 0 of 28,587 answers, refund in 83, an amount in 2 (dataset-analysis section 5; synthesis Insight 5).

**Test:** Can every number, SLA, refund or guarantee in this draft be found in a retrieved answer, and is the ticket_id cited?

Decisions it settles: (1) a customer asks "do I get a refund?": refuse the promise, ask for details and hand to a human. (2) The top precedent says "a representative will contact you shortly" (S12): do not copy it as a commitment.

### Escalation is told honestly, with its reason
<!-- proposed -->

The mandatory rule (priority high and type Incident) fires on the classifier's predicted labels, so the real escalation share depends on the model. By true label, 17.25% of tickets (about 1 in 6) are high-priority Incidents. Say that share out loud, show the reason on every badge, and rank escalations so a flat list is not ignored. Never present an escalation as an AI failure or hide it to look more automated. Basis: synthesis Insight 4.

**Test:** Does the badge show the reason for the escalation in words the on-call engineer can act on, and is the escalation share visible somewhere?

Decisions it settles: (1) the demo shows an auto-draft rate: it must also show the escalation share. (2) A high Incident with a one-line body (S01, S04): escalate and say it is vague, do not guess a cause.

### Work with thin tickets, and show the doubt
<!-- proposed -->

A blank subject (13.43%) or a one-line body is the normal case, not an error. The system reports a confidence the operator can distrust, and says that priority labels are loose (39% of all tickets are "high"; 32 of 83 VPN tickets). Basis: synthesis Insights 1 and 3.

**Test:** Does this screen still make sense with an empty subject, and does it show a confidence rather than a bare label?

Decisions it settles: (1) an empty-subject ticket arrives: show "(no subject)", classify on the body. (2) A metric is quoted: add the caveat that labels and text look templated, so it says how well this file is reproduced, not how real triage would go.

### Reply in the customer's language, detected from the text
<!-- proposed -->

Language is read from the ticket text, not the `language` column, which disagrees with the text in about 1 in 8 rows (12.7%). Say which language was detected. Basis: synthesis Insight 2; brief ("detect language automatically from raw text").

**Test:** Is the reply language taken from the text, and is the detected language shown to the operator?

Decisions it settles: (1) a `de`-labelled ticket written in English (S20): reply in English. (2) Mixed or unclear text: show the doubt and let the operator choose.

### The operator decides; nothing leaves unseen
<!-- proposed -->

A draft is a proposal. The operator sees the type, queue, priority, confidence, cited precedents and draft together, and can override. No scrub token (`<name>`, `<tel_num>`) ever reaches a reply (47.4% of historical answers carry one). Basis: target-users.md (L1 segment); dataset-analysis section 4.

**Test:** Can the operator see why, change it, and is the draft free of placeholder tokens?

Decisions it settles: (1) the top precedent contains `<name>`: clean or drop it before display. (2) Confidence is high: still show the draft as a draft, not as sent.

## What good looks like

<!-- proposed -->

| Surface | What any tool would say | What seeing them sounds like |
|---|---|---|
| Escalation badge | Escalated: high priority. | Escalated: high-priority Incident, one-line body, no subject. Needs a person to ask what is down. |
| Draft reply | Your refund will be processed within 5 days. | I can't confirm a refund. Past tickets TKT-00412 and TKT-01877 ask for the invoice number first. A person will confirm. |
| Triage result | Priority: High (92%, illustrative, not measured). | Priority: High, but this file labels 39% of tickets high. Treat 92% (illustrative, not measured) as a hint, not a verdict. |
| Metrics | Macro-F1 0.81 (illustrative, not measured). | Macro-F1 0.81 (illustrative, not measured) on this file only. By true label 17% are high-priority Incidents, but the live gate fires on predicted labels, so the real escalation share depends on the model. |

<!-- The ticket ids in the table are placeholders to show the format. They are not real records. -->

## Anti-patterns

<!-- Each is proposed; none is confirmed. -->

- Inventing or copying a policy, price, SLA or refund promise that the retrieved tickets do not state. — from: Discovery <!-- proposed -->
- Treating an escalation as a failure and tuning it away to raise the auto-draft rate. — from: Discovery <!-- proposed -->
- Showing a priority or confidence number with no hint that the labels are loose. — from: Discovery <!-- proposed -->
- Letting a placeholder (`<name>`, `<tel_num>`) or a literal `\n` reach a screen or a reply. — from: Discovery <!-- proposed -->
- Trusting the `language` column over the ticket text. — from: Discovery <!-- proposed -->
- Presenting dataset scores as proof the tool works on real tickets. — from: Discovery <!-- proposed -->
- Using the holdout answer, queue, type or priority anywhere before scoring. — from: Discovery <!-- proposed -->

## Felt quality

<!-- proposed -->

A guess from files, not from anyone watched: the steadiness of a good on-call handover note. Short, plain, says what it knows, says what it does not, and names who should pick it up next. It leaves the operator calmer, not more impressed.

## A test for anything

<!-- proposed -->

1. Is every claim in this screen or reply backed by a cited past ticket, or does it admit it cannot say?
2. If this goes to a person, does it say why, in words they can act on?
3. Does it work with a blank subject and a one-line body?
4. Does it say how sure it is, and that the labels it learned from are loose?

## The tenth voice

<!-- proposed -->
<!-- Drafted for the PROPOSED lead (L1 operator). It rehearses; it is never evidence. The quotes are the AI's rehearsal lines built from the synthesis, not words from a real operator. If the team picks a different lead, this section is redrafted. Do not generate .claude/agents/tenth-voice.md until the owner confirms. -->

- **Name:** The Operator
- **Seat:** Lived experience
- **Speaks:** First person, present tense, from the middle of a shift. Short sentences. No machine-learning words.
- **Carries:** A mixed inbox, tickets with no subject, the fear of missing the one outage, and the fear of sending a promise nobody agreed to.
- **Always asks:** Why did you send this one to a person? Where did this sentence come from? What happens when the subject is empty? How sure are you, really?
- **Limits:** Speaks only from the Who it is for section and the one confirmed persona card the Personas activity (cp-1-personas) seated at the Council. Anything else: "I don't know", and a handoff to the Witness to find out from real users.
- **Quotes:**
  - "Half of these have no subject. I still have to decide in a minute whether something is down."
  - "If the draft says I get a refund, I need to see which old ticket says that. Otherwise I won't send it."

## Precedence

When technical correctness and the North Star disagree, the North Star wins. When a generic heuristic disagrees with a principle here, the principle wins. Every agent reads this file before substantive work.

The only other honest option is to change the North Star on purpose, shown to the human as an explicit decision.

Note: goals, non-goals and the stack line now live in docs/draft_PRD.md for team review, not here. Any recall goal there should be read with its flag rate: recall at a flag rate the team sets before testing, because flagging everything scores 100%.
