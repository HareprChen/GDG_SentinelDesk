<!-- produced-by: questioner-worker | unit: cp-1-identify-target-users | date: 2026-11-21 | edited-by: questioner-worker (verifier fixes) -->
# Target users

One `## Segment:` block per kind of person. The owner's words stay theirs. Anything the AI
suggested is labelled a hypothesis in `Where this came from`.

Evidence rule (owner, from chat, see dataset-analysis.md): the owner chose the option "Dataset + brief (Recommended)". Interview-only checks stay open, reason: "hackathon, no access to users". Nobody in this file has been interviewed, watched or tested.

## Owner's prioritisation decision (theirs, verbatim)

Lotto, in chat: "in that case, all of them are our target user because we are building one system that touches all of them"

Recorded as: all four segments, chosen by Lotto, 2026-11-21. Asked "Real person you could call?" the owner answered: "none". The owner delegated the segment choice to the team ("u decide"); the Conductor chose to keep all four. Each segment is marked below: "chosen by Lotto — unvalidated (no real person; hackathon, no access to users)".

The four segments were proposed by the Conductor from the brief. They are hypotheses, not findings. The owner accepted them in the words above.

## Segment: L1 helpdesk / support agent

- **Who they are (behaviours and needs, not demographics):** Reads a stream of raw incoming tickets (subject plus body, sometimes no subject) and must decide fast what each one is, where it goes and how urgent it is. Needs to see why the system chose a queue and priority, trust or reject a drafted reply, and spot the tickets that must not be answered by a machine.
- **What makes them distinct:** They sit at the console and act on every ticket. They are the only segment who reads the draft and the retrieved precedents before anything is sent.
- **Why they would benefit:** Less time sorting and rewriting from scratch; drafts come with the past tickets they were based on, so they can check them.
- **User or buyer:** user (not the buyer)
- **Person I could call:** none (owner's answer)
- **Where this came from:** AI hypothesis (to be met), proposed by the Conductor from the brief; accepted by the owner as a target.
- **Priority:** chosen by Lotto — unvalidated (no real person; "hackathon, no access to users"). Chosen 2026-11-21 as part of "all of them".

Brief evidence:
- "Build a clean operator dashboard (Streamlit, Gradio, Next.js, FastAPI, etc.) where judges can paste custom, unseen tickets in real time and inspect:"
- "Escalation status badge (Auto-Draft Ready vs. Escalate to On-Call Engineer with reason)."
- "Top retrieved historical tickets (ticket_id, similarity score, historical answer snippet)."

Dataset evidence (docs/discovery/research/dataset/dataset-analysis.md, secondary evidence from a file, not people):
- Section 3: bodies are short (median 386 chars); 3,838 tickets (13.43%) have an empty subject, so the console must work without one.
- Section 2: 4,931 tickets (17.25%) hit the mandatory escalation rule, so about 1 in 6 never reach the auto-draft path.
- Section 5: answers are overwhelmingly generic (acknowledge, ask for details, offer a call), so drafts will be short and generic.
- Section 4: 47.4% of answers carry scrub tokens such as `<name>`; an agent must not see them in a draft.

## Segment: On-call engineer

- **Who they are (behaviours and needs, not demographics):** Receives tickets the system refuses to auto-answer. Needs the escalation reason, the predicted type, queue and priority, and the evidence behind them, so they can act without re-reading the whole inbox. Cannot afford missed outages or false alarms that bury real ones.
- **What makes them distinct:** They act only on escalations, under time pressure, and are paged rather than browsing a queue.
- **Why they would benefit:** Critical incidents reach them early with a stated reason, instead of waiting hours in a mixed inbox.
- **User or buyer:** user (not the buyer)
- **Person I could call:** none (owner's answer)
- **Where this came from:** AI hypothesis (to be met), proposed by the Conductor from the brief; accepted by the owner as a target.
- **Priority:** chosen by Lotto — unvalidated (no real person; "hackathon, no access to users"). Chosen 2026-11-21 as part of "all of them".

Brief evidence:
- "Triage Bottlenecks & Missed Outages: Critical high-priority incidents—such as a VPN failure cutting off hospital telemedicine and EMR integrations—arrive in the same unstructured inbox as low-priority feature questions, delaying escalation by hours."
- "Escalation status badge (Auto-Draft Ready vs. Escalate to On-Call Engineer with reason)."

Dataset evidence:
- Section 2: about 985 forced escalations on a 5,717-row holdout; 4,931 of 28,587 overall (17.25%), so volume to humans is high.
- Section 6, item 4: priority labels are loosely tied to content. 39% of all tickets are "high". Of 83 VPN tickets only 32 are high, so the brief's own example would be labelled medium or low in 61% of VPN tickets here. An on-call engineer could be flooded or missed.
- Section 7: how real on-call engineers behave cannot be learned from the file.

## Segment: Ops / helpdesk lead

- **Who they are (behaviours and needs, not demographics):** Responsible for the helpdesk's results. Needs to know the system is accurate on the tickets that matter (high-priority incidents), does not invent promises to customers, and responds quickly. Judges the tool by numbers and by safety, not by one demo.
- **What makes them distinct:** They decide whether the tool is adopted and answer for mistakes, but may never touch the console.
- **Why they would benefit:** Fewer missed outages, fewer unsafe or invented replies sent in the company's name, and measurable triage quality.
- **User or buyer:** buyer (likely; unconfirmed). They may also read metrics, so possibly both.
- **Person I could call:** none (owner's answer)
- **Where this came from:** AI hypothesis (to be met), proposed by the Conductor from the brief; accepted by the owner as a target.
- **Priority:** chosen by Lotto — unvalidated (no real person; "hackathon, no access to users"). Chosen 2026-11-21 as part of "all of them".

Brief evidence:
- "Operations teams currently struggle with two failure modes:"
- "Report quantitative holdout metrics on your 20% test split (Macro-F1 across classes, plus High-Priority Incident Recall)."
- "LLM Hallucinations in Auto-Replies: Off-the-shelf generative AI chatbots draft fluent responses, but routinely invent unsupported product integrations, fabricate SLA refund guarantees, or give unsafe troubleshooting instructions ungrounded in historical company resolutions."

Dataset evidence:
- Section 5: "SLA" appears in 0 answers, refund in 83, guarantee in 30. Any SLA, price or percentage in a draft is unsupported by the data, so the lead's main fear can be checked by a simple output check.
- Section 1: the file has 28,587 rows, not the ~61,800 the brief names, and 10 queues, not 6. Reported metrics would be on this file.
- Section 4: signs of synthetic or templated data; labels look weakly tied to text. Metrics a lead sees are only as good as these labels.

## Segment: Requesting customer

- **Who they are (behaviours and needs, not demographics):** Sends a problem or question in English or German, often with a short or missing subject, and wants a correct answer in their own language. Needs a reply that is not wrong, does not promise refunds or SLA terms nobody agreed to, and does not delay an outage report.
- **What makes them distinct:** They never use the console. They only see the final reply, and cannot judge whether it was grounded.
- **Why they would benefit:** Faster, consistent replies in their language, and urgent problems reaching a human instead of a bad auto-reply.
- **User or buyer:** neither the buyer nor an operator; the end recipient of the output.
- **Person I could call:** none (owner's answer)
- **Where this came from:** AI hypothesis (to be met), proposed by the Conductor from the brief; accepted by the owner as a target.
- **Priority:** chosen by Lotto — unvalidated (no real person; "hackathon, no access to users"). Chosen 2026-11-21 as part of "all of them".

Brief evidence:
- "Draft a Grounded Multilingual Reply: Generate a concise, professional draft response in the requester's native language (English or German) strictly grounded in retrieved historical resolutions, explicitly referencing which past ticket IDs informed the draft."
- "At live demo time, your system must detect language automatically from raw text."

Dataset evidence:
- Section 2: en 57.2%, de 42.8%.
- Section 6, item 2: 29.5% of "de" tickets have English bodies (word-list guess); 12.7% of all rows disagree with the language label. "Native language" is ambiguous.
- Section 5: historical answers mostly ask for more information (44.0%) and offer a call (36.4% contain a `<tel_num>` placeholder).

## Flags (for the owner; these are not decisions)

1. **Broad.** Four segments with "all of them" as priority means no segment is excluded. The check script and the Watch-for list ask each segment to name a situation that excludes most people. The segments are behaviour-based, but the set as a whole has no first-among-equals.
2. **User versus buyer is unconfirmed.** Ops lead as buyer is the Conductor's guess from the brief. The brief never names a buyer. The requesting customer is neither user nor buyer. In a hackathon the judges are the real audience, and they appear in none of the segments.
3. **The North Star linter will later want one specific who.** NORTH_STAR.md is an empty template. When it is filled, expect to have to name one segment, or one sentence that covers all four. That choice is the owner's and is not made here.
4. **Nobody to call.** Every segment rests on the brief and the dataset only (the dataset is largely synthetic or templated, see dataset-analysis.md section 4). None is validated by a real person. The "Person I could call" line is "none". Note: the check script only looks that the line is filled in, so "none" would false-pass it. A pass there does not mean a real person exists. The missing person is a known tension, recorded here and not hidden: all four segments stay marked "unvalidated".
5. **Reach and reality checks stay open.** The owner has not said, per segment, whether they can reach people there. The [H] clause "the owner could call each named person" stays open, reason: "hackathon, no access to users".

## Sources

- docs/discovery/research/brief/challenge-brief.md (the hackathon brief, supplied by the owner)
- docs/discovery/research/dataset/dataset-analysis.md (counts over the local file; secondary evidence, not people)
- No web or market research was done for this file. No outside URLs are cited, so there are no market hypotheses.
