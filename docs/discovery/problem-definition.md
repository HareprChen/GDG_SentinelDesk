<!-- produced-by: questioner-worker | unit: cp-1-problem-definition | date: 2026-11-21 -->
# Problem definition

Status: proposed — for team review

Everything below is a draft by the AI. Nothing is chosen. The owner delegated the choice to the team discussion ("u decide"). The owner's reading-notes fields in `docs/discovery/research/dataset/ticket-samples.md` are empty, so none of the owner's own reading is quoted here.

## The problem

Not yet chosen. This section is left for the owner's or team's own words once they pick or write a statement from the candidates below. The AI's drafts are labelled "candidate" and are not the owner's words.

## Evidence limits (read first)

- All evidence is a file and a brief: "Dataset + brief (Recommended)" was the owner's choice. No person was interviewed or watched. Reason on record: "hackathon, no access to users". All four segments in `docs/discovery/target-users.md` are "unvalidated".
- The dataset appears synthetic or templated (`docs/discovery/research/dataset/dataset-analysis.md`, section 4). Quotes below show what the data says, not how people really behave.
- Samples are different tickets, not different named people. The check "two evidence lines from different named people" can only be met in the weak sense of "different tickets". The [H] "a user says yes, that" cannot be met without a real person. Both stay open.
- The file has 28,587 rows (the brief says ~61,800). Figures are over this file.

## Recurring themes found (with sources)

1. High-priority incidents get a generic, non-urgent reply and no sign of escalation (S01, S06, S07; about 1 in 6 tickets, section 2 of the dataset analysis).
2. Priority and queue labels are loosely tied to the text (S09, S22, S23, S25; VPN 32 of 83 high).
3. Missing or very short input: 13.43% of subjects empty, bodies short (S17, S19, S21).
4. Replies promise things nobody checked (refund, integration, "representative will contact you") (S11, S12, S16).
5. Language label disagrees with the text in about 1 in 8 rows (S20).

## Candidate A (system-spanning) — RECOMMENDED

**Statement (candidate, not the owner's words):** When a high-priority incident (for example a VPN failure at a hospital) lands in the shared inbox, the operator who reads it has to judge urgency from a short, often subject-less message; if it is read late or mis-rated, the on-call engineer is not told for hours, and the customer meanwhile gets a generic "please provide details, call us" reply. The cost is an outage that runs longer, and a customer who waits on a reply that does not move the fix.

- **Who:** operator (L1), on-call engineer, requesting customer. The ops lead answers for the result. This follows the owner's "all four" decision in `docs/discovery/target-users.md`.
- **When:** the moment a high-priority Incident arrives mixed in with routine tickets.
- **What they do today:** unknown from our evidence (no one observed). From the brief: such incidents "arrive in the same unstructured inbox as low-priority feature questions, delaying escalation by hours." The historical answers show the human reply was usually generic.
- **Cost:** hours of delay on mission-critical outages (brief; not measured by us); a customer sent a holding reply. No time or money figure exists in the data.

Evidence:
- Brief (`docs/discovery/research/brief/challenge-brief.md`): "Critical high-priority incidents—such as a VPN failure cutting off hospital telemedicine and EMR integrations—arrive in the same unstructured inbox as low-priority feature questions, delaying escalation by hours."
- S01 (`docs/discovery/research/dataset/ticket-samples.md`), high Incident, subject "Severe Integration Issues Detected with Third-Party Applications", body "The SaaS platform is encountering integration issues with third-party applications." Historical answer: "We would like to gather more information to assist further. Please provide details on the issue and the affected third-party applications."
- S06 (`docs/discovery/research/dataset/ticket-samples.md`), high Incident, body: "Ich benötige dringend Hilfe". Historical answer: "kontaktieren Sie bitte unser Team unter dem Telefonnummer <tel_num>."
- S07 (`docs/discovery/research/dataset/ticket-samples.md`), VPN, hospital, high: "unautorisierte Zugriffsversuche auf den VPN-Router unseres IT-Systems". Historical answer: "Ihre Angelegenheit wird an das Sicherheitsteam weitergeleitet." Filed in the Customer Service queue.
- S09 (`docs/discovery/research/dataset/ticket-samples.md`), VPN, labelled medium: "VPN-Router connectivity problems". Historical answer: "Conduct an investigation and contact <tel_num> for further details on the resolution."
- Dataset (`docs/discovery/research/dataset/dataset-analysis.md`): 4,931 of 28,587 tickets (17.25%) are high-priority Incidents, about 1 in 6. Of 83 VPN tickets, 32 are high, 40 medium, 11 low (section 6, item 4).

**Alternative framing (rejected for now, team may reverse):** make the cost the customer's, not the on-call engineer's: "the customer who reports an outage is told to wait or phone, with no one acting". Not chosen as lead because we cannot see customers' side at all.

**Assumptions underneath (each could be false):**
- Real operators do read late or mis-rate urgent tickets. We have only the brief's claim. Nobody checked.
- The labels in this file are a fair measure of "urgent". The data suggests they are not (39% of all tickets are "high").
- The on-call engineer gets nothing useful today. Unknown.
- Missing from the evidence: any on-call engineer, any customer, any real operator.
- Risk: it could slide into "no triage tool exists". Kept as the person's delay and cost, but the team should watch for it.

## Candidate B (single group: L1 operator)

**Statement (candidate, not the owner's words):** An L1 operator reads each raw ticket, often with no subject and one or two lines of body, and must decide type, queue and priority and then write a reply from scratch. When the text is thin, the same few lines could mean an outage or a routine question, so the operator guesses or re-asks, and the ticket sits.

- **Who:** L1 helpdesk / support agent only.
- **When:** at the console, on every ticket, most sharply on tickets with an empty subject or a very short body.
- **What they do today:** unknown (no one observed). The historical answers suggest the usual move is to ask the customer for more detail (44.0% of answers) or offer a call (36.4%).
- **Cost:** operator time per ticket and repeated back-and-forth. No time figure exists.

Evidence:
- S17 (`docs/discovery/research/dataset/ticket-samples.md`), empty subject, high Change: "request for enhancements in data analytics tools to improve investment optimization and decision-making efficiency."
- S19 (`docs/discovery/research/dataset/ticket-samples.md`), empty subject: "require assistance in optimizing investments via H2O.ai financial analytics tools"
- S21 (`docs/discovery/research/dataset/ticket-samples.md`), Problem labelled medium, body: "Facing occasional service outages". Historical answer: "Please provide details on the frequency and timing of the outages for further investigation."
- Dataset (`docs/discovery/research/dataset/dataset-analysis.md`): 3,838 empty subjects (13.43%), including 1,523 high-priority and 1,515 Incidents; median body 386 characters, 297 bodies under 40 characters; 12,585 answers (44.0%) ask for more information.

**Alternative framing (rejected for now):** the problem is the quality of the labels the operator is handed, not the operator's reading time. Not chosen as lead because it is about the data, and would move the focus away from a person.

**Assumptions underneath:**
- Operators sort by hand and find thin tickets slow. Not observed.
- The dataset's short tickets resemble real ones. It looks templated (section 4), so this is doubtful.
- Missing: any real operator; the time spent is unknown.
- Risk: "reading time" could turn into "no tool saves operator time". Needs a number from a real person before it is more than a guess.

## Candidate C (reply safety: ops lead and customer)

**Statement (candidate, not the owner's words):** When a drafted or sent reply promises a refund, a feature or a callback that nobody confirmed, the customer treats it as the company's word, and the ops lead who answers for the helpdesk finds out only after the promise is made. The cost is a broken promise made in the company's name.

- **Who:** ops / helpdesk lead and requesting customer. (Operators and on-call are not centred here.)
- **When:** a reply goes out that states something the history does not support.
- **What they do today:** unknown. Brief: off-the-shelf chatbots "routinely invent unsupported product integrations, fabricate SLA refund guarantees". Today's human replies are mostly generic, so the risk may be lower than the brief says.
- **Cost:** a customer holding a promise the company did not agree to; the lead carrying the blame. No figure.

Evidence:
- Brief (`docs/discovery/research/brief/challenge-brief.md`): "routinely invent unsupported product integrations, fabricate SLA refund guarantees, or give unsafe troubleshooting instructions ungrounded in historical company resolutions."
- S11 (`docs/discovery/research/dataset/ticket-samples.md`): "We will investigate the issue with the duplicate charges and process the necessary refund."
- S12 (`docs/discovery/research/dataset/ticket-samples.md`): "a representative will contact you shortly to discuss the refund."
- S16 (`docs/discovery/research/dataset/ticket-samples.md`): "Die Integration von Adobe Sign und Grammarly in die Projektmanagement-Plattform wird ermöglicht"
- Dataset (`docs/discovery/research/dataset/dataset-analysis.md`): "SLA" appears in 0 answers, refund in 83, guarantee in 30, a time figure in 98, a currency amount in 2. Almost all answers are generic. 47.4% carry scrub tokens such as `<name>`.

**Alternative framing (rejected for now):** the harm is silence, not invention: a customer gets nothing useful because replies are only "please provide details" (see S01, S06). Not chosen as lead because it overlaps Candidate A.

**Assumptions underneath:**
- Invented promises are a real, frequent failure. The history shows they are rare (the data has almost no policy text). So this may be a fear more than a measured problem.
- A lead would notice and care. Unobserved.
- Missing: any lead, any customer who got a bad promise.
- Risk: this is partly "an AI reply tool is risky", a problem that exists only if you build the AI reply. Check whether it exists without the product.

## Who has it

All four segments in `docs/discovery/target-users.md` (operator, on-call engineer, ops lead, customer), each "chosen by Lotto — unvalidated (no real person; hackathon, no access to users)". Candidate A spans all four, B is the operator, C is the lead and customer. Evidence comes from a file and a brief only.

## When it happens, and what they do today

Set per candidate above. Overall, what people do today is not known from evidence. That stays open.

## What it costs them

Set per candidate above. No cost is measured in time, money or missed outages: only the brief's "delaying escalation by hours", which is a claim.

## Other framings considered

- Whole-inbox accuracy (a classifier that is right more often): not chosen, because it describes the product's output, not what happens to a person.
- The judges / demo audience as the "who": not chosen, because the owner's decision lists four groups and judges are in none; the team may want to name them as a separate purpose.
- Language ("native language reply"): not chosen, because the label disagrees with the text in about 1 in 8 rows (S20), so the premise is unclear.

## Left out on purpose

- Burst or outage-cluster detection, PII masking and cross-language retrieval (brief bonuses).
- Anything about price, buyer or adoption.
- Real operator and on-call workflow: cannot be learned from the file.
- Language mismatch and the unknown meaning of the `version` column.
- Candidate-specific: A leaves out routine tickets (low and medium). B leaves out on-call and the customer's side. C leaves out triage.

## Team discussion (the owner's choice happens here)

The team picks, merges or rewrites. Questions for each group:
1. Which candidate is the problem you want to solve, in your words?
2. Does it fit what you can build in the time and the reason you started?
3. Who else must agree, and have they?

## Agreed by

- pending (no name, no date yet). No agreement is claimed.
