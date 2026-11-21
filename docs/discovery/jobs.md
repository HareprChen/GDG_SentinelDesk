<!-- [REVIEW NEEDED]: J8 is in scope but intelligence-map step 19 marks its only action "not here", so no MVP component serves it — raised by verifier during PRD prep, 2026-11-21 -->
<!-- produced-by: questioner-worker | unit: cp-1-jobs-to-be-done | date: 2026-11-21 | edited-by: questioner-worker -->
# Jobs to be done

Status: proposed — for team review. No job is confirmed by the owner. Nothing here is decided.

## Adaptation (read first)

- `docs/discovery/personas.md` and `docs/discovery/context.md` do not exist. The owner chose a PRD-focused subset of Stage 1 (decisions.md, 2026-11-21: "PRD-focused subset (Recommended)"), which skips both.
- So "Who has it" names a segment from `docs/discovery/target-users.md`, and "Source" points to evidence: ticket samples (S-ids in `docs/discovery/research/dataset/ticket-samples.md`), synthesis insights (`docs/discovery/research/synthesis.md`), and the brief (`docs/discovery/research/brief/challenge-brief.md`).
- Nobody was interviewed (decisions.md: "hackathon, no access to users"; owner's person to call: "none"). All four segments are "unvalidated". No quote below is a real person's words. The "I want to" lines are the worker's wording of what the evidence implies. The [H] check "is this a job a real person has, and who said it?" cannot be met by anyone yet and stays open.
- The NORTH_STAR.md was not read for this unit (it is being drafted in parallel). Re-check the jobs against it once the team agrees it.
- Jobs marked `implied` are not in the brief or data as a stated need; they are inferred from it.

## J1: Work out a thin ticket

- **When:** A ticket arrives with no subject and one or two lines of body, such as "The platform remains non-operational.", and has to be given a type, a department and an urgency before anyone can act on it.
- **I want to:** know what kind of ticket this is, where it belongs and how urgent it looks, even when the text is thin, and how sure that judgement is.
- **So I can:** send it on without guessing or going back to the customer for basics.
- **Who has it:** L1 helpdesk / support agent (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/dataset/ticket-samples.md; Insight 3; samples S17, S19, S21
- **Work area:** Know what it is and how urgent
- **Scope:** in
- **Status:** proposed — for team review (evidence: file counts, 13.43% empty subjects; no person)

## J2: Start a reply from what we said before

- **When:** An agent has a triaged ticket in front of them that is safe to answer, and must write something to the customer that agrees with how the company has answered similar tickets before.
- **I want to:** begin from a draft built on earlier resolved tickets, and see which ones, so I can check it against them.
- **So I can:** send a reply I can stand behind without writing it from nothing.
- **Who has it:** L1 helpdesk / support agent (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/brief/challenge-brief.md; Insight 5; brief line "explicitly referencing which past ticket IDs informed the draft"
- **Work area:** Reply from what we said before
- **Scope:** in
- **Status:** proposed — for team review (evidence: brief and counts; no operator observed; `implied` that agents want to check the sources, which comes from the brief's wording only)

## J3: Act on a ticket handed to me

- **When:** An on-call engineer is pulled in on a ticket the system would not answer by itself, for example a high-priority Incident with a one-line body.
- **I want to:** know at once why it reached me, what it was judged to be, and what that judgement was based on.
- **So I can:** decide whether it is a real outage and start work without re-reading the inbox.
- **Who has it:** On-call engineer (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/dataset/ticket-samples.md; Insights 1 and 4; samples S01, S04, S05
- **Work area:** Know when to trust it
- **Scope:** in
- **Status:** proposed — for team review (`implied`: the brief asks for an escalation reason; whether on-call people want this is a guess)

## J4: Get a real outage seen early

- **When:** A customer reports an outage that is serious, such as a VPN failure at a hospital, and the message lands in the same inbox as routine questions.
- **I want to:** have it reach a person who can act, early, ahead of the routine tickets.
- **So I can:** start fixing it hours sooner instead of waiting in the queue.
- **Who has it:** On-call engineer (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/problem-definition.md; docs/discovery/research/brief/challenge-brief.md; docs/discovery/research/dataset/ticket-samples.md; brief line "delaying escalation by hours"; sample S07
- **Work area:** Know what it is and how urgent
- **Scope:** in
- **Status:** proposed — for team review (evidence: brief claim only; the delay has not been measured by anyone)

## J5: Decide whether the system can be trusted with live tickets

- **When:** An ops lead has to decide, before relying on an automated triage and reply system, whether it is good enough on the tickets that matter and safe enough to run.
- **I want to:** see how often it catches the serious tickets and how often it is wrong, measured on tickets it has not seen, with the weak points stated.
- **So I can:** decide how much to rely on it, and answer for that decision.
- **Who has it:** Ops / helpdesk lead (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/brief/challenge-brief.md; Insights 1 and 6; brief line "Report quantitative holdout metrics"
- **Work area:** Know when to trust it
- **Scope:** in
- **Status:** proposed — for team review (`implied`: the brief asks for the numbers; that a lead decides on them is a guess; buyer role unconfirmed)

## J6: Keep false promises out of our replies

- **When:** A reply to a customer is about to go out that mentions a refund, an integration, a time or a callback, and the company has not agreed to that.
- **I want to:** be sure nothing is promised that earlier resolutions do not support.
- **So I can:** stand behind every reply sent in the company's name.
- **Who has it:** Ops / helpdesk lead (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/brief/challenge-brief.md; docs/discovery/research/dataset/ticket-samples.md; Insight 5; samples S11, S12, S16
- **Work area:** Reply from what we said before
- **Scope:** in
- **Status:** proposed — for team review (evidence: brief fear and three historical answers that promise things; whether this happens often is unknown, "SLA" appears in 0 answers)

## J7: Be answered in the language I wrote in

- **When:** A customer writes to support in English or in German, sometimes with the language setting on the ticket saying otherwise, and waits for an answer.
- **I want to:** get a reply in the language I actually wrote in.
- **So I can:** understand the answer and act on it without translating.
- **Who has it:** Requesting customer (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/research/synthesis.md; docs/discovery/research/brief/challenge-brief.md; docs/discovery/research/dataset/ticket-samples.md; Insight 2; samples S20, S04; brief line "in the requester's native language"
- **Work area:** Reply from what we said before
- **Scope:** in
- **Status:** proposed — for team review (open question: whether "native language" means the text or the label is the owner's call; about 1 in 8 rows disagree)

## J8: Know a person has taken my outage report seriously

- **When:** A customer reports that something is down or that they are being attacked, such as unauthorised access to a VPN router, and the reply could be either a generic request for details or a sign someone is acting.
- **I want to:** be told that a person is dealing with it, not just asked to send more detail or call.
- **So I can:** stop wondering whether anyone is acting and plan around the outage.
- **Who has it:** Requesting customer (target-users.md; unvalidated)
- **Source:** docs/discovery/target-users.md; docs/discovery/problem-definition.md; docs/discovery/research/dataset/ticket-samples.md; samples S01, S06, S07
- **Work area:** Know what it is and how urgent
- **Scope:** in
- **Status:** proposed — for team review (`implied`: nobody wrote this down; inferred from the historical answers, which were generic in S01 and S06; the customer's side is not visible in any evidence)

## Work areas

Proposed groups, for the team to rename or merge:

- Know what it is and how urgent: J1, J4, J8
- Reply from what we said before: J2, J6, J7
- Know when to trust it: J3, J5

## Out of scope

Reasons below are the worker's proposals. The team states its own.

- Spotting that several tickets describe one shared outage (brief bonus, "burst detection"): not an MVP part, and the file cannot show real bursts.
- Hiding personal details before text goes to an outside model (brief bonus, PII guardrail): optional; the data holds few such details.
- Using English precedents to answer a German ticket, or the reverse (brief bonus): optional; J7 only needs the reply in the right language.
- Sending replies without a person looking: the brief asks for a draft and an escalation decision, not autonomous sending.
- Fixing the customer's problem or giving troubleshooting steps: the past answers hold almost none, so there is nothing to ground them in.
- Deciding refunds, prices, SLAs or legal terms: the product should decline these; no policy exists in the data.
- Learning from operators' corrections over time: needs real operators and live use, which a six-hour build has neither of.
- Connecting to a real ticketing system or inbox: the demo takes pasted tickets.
- Reporting across weeks (trends, staffing): no time or volume figures exist, and no one has asked for it.

## Flags for the owner

- Eight jobs in scope, three areas: near the upper end of what is easy to hold in mind. The team may merge J3 and J4 (both on-call) or J1 and J2 (both operator).
- Every job rests on a file and a brief, not a person. Treat the list as hypotheses.
- J3, J5 and J8 are marked implied; they are the weakest.
- The judges and demo audience are in none of the segments (target-users.md flag 2). No job is written for them.
