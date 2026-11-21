---
status: draft            # draft | confirmed. Only the human sets "confirmed".
confirmed-by:            # the human's name; empty until confirmed
date:                    # YYYY-MM-DD of the last confirmation or edit
source: discovery        # discovery | scan
scan-sources: []         # scan only: the files the draft was read from, as [README.md, docs/prd.md] or as "- path" lines
---

# North Star: <product name>

<!-- Every agent reads this file before substantive work. An agent marks anything it wrote with
a proposed marker: an HTML comment holding only the word proposed. The human's yes removes it,
section by section. Rules for each section: references/north-star.md. -->

## Who it is for

<!-- proposed -->
<!-- Rule: one person, in one season of their life, and what they carry. Write it the way you
would describe her to a friend. No categories, no segments. In the human's own words. -->

<One person, one season, what they carry.>

## The thesis

<!-- proposed -->
<!-- Rule: 2-4 sentences. What this makes possible that was not possible before. In the
human's own words. No slogan, no goal, no stack. -->

<2-4 sentences.>

## Principles

<!-- Rule: 3-5 principles. Each follows from the who and the thesis, has a body of a sentence or
two, and ends with a **Test:** line a reviewer can run in one breath. -->

### <Principle 1 title>
<!-- proposed -->

<Body: what this means in practice.>

**Test:** <A yes/no question that can be answered in one breath.>

### <Principle 2 title>
<!-- proposed -->

<Body.>

**Test:** <Question.>

### <Principle 3 title>
<!-- proposed -->

<Body.>

**Test:** <Question.>

## What good looks like

<!-- proposed -->
<!-- Rule: contrast pairs. Name the surface, say what any tool would say, then what it sounds
like when the product has really seen her. The right-hand cell must be something only this
product could say. -->

| Surface | What any tool would say | What seeing them sounds like |
|---|---|---|
| <e.g. Notifications> | <the generic line> | <the specific line> |

## Anti-patterns

<!-- Rule: what the product refuses, however sound the engineering. Each bullet ends with
" — from: <source>". Source is exactly one of: Discovery | Sitting <n> |
Council run <id>, tension <n> (<A> vs <B>) | Scan: <path>. A line with no source is not an
anti-pattern yet. The Scribe appends new ones when the human settles a tension against a
proposed move. -->

- <What the product will not do, and why.> — from: Discovery <!-- proposed -->

## Felt quality

<!-- proposed -->
<!-- Rule: one short paragraph on what it is like to be inside the product. Sensory, not a
list of adjectives. -->

<One short paragraph.>

## A test for anything

<!-- proposed -->
<!-- Rule: 3-4 questions every voice answers before it speaks. Numbered. Each can be answered
about a screen, a spec, a line of copy or a migration. -->

1. <Question 1>
2. <Question 2>
3. <Question 3>

## The tenth voice

<!-- proposed -->
<!-- Rule: the voice of lived experience, built from the who section. It rehearses; it is never
evidence. It speaks only from this North Star's who section plus the single confirmed persona
card that the Personas activity (cp-1-personas) seated at the Council. Anything else: "I don't
know" and a handoff to the Witness. /pdlc-north-star generates .claude/agents/tenth-voice.md
from these fields and regenerates it after a North Star change or a plugin update. -->

- **Name:** <e.g. The Builder>
- **Seat:** Lived experience
- **Speaks:** <person, tense, register; no product jargon>
- **Carries:** <what they carry into every conversation>
- **Always asks:** <3-4 short questions>
- **Limits:** Speaks only from the Who it is for section and the one confirmed persona card the Personas activity (cp-1-personas) seated at the Council. Anything else: "I don't know", and a handoff to the Witness to find out from real users.
- **Quotes:**
  - "<quote 1>"
  - "<quote 2>"

## Precedence

When technical correctness and the North Star disagree, the North Star wins. When a generic heuristic disagrees with a principle here, the principle wins. Every agent reads this file before substantive work.

The only other honest option is to change the North Star on purpose, shown to the human as an explicit decision.
