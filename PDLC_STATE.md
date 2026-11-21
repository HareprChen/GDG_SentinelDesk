---
product: SentinelDesk
owner: Lotto
current-stage: 1
updated: 2026-11-21
---
# PDLC state

Status values: `todo | in-progress | awaiting-human | verifying | done | skipped`.
Checks: `M:<pass|fail|->  A:<pass|fail|->  H:<attested|pending|->`.
`done` needs every M/A that applies to pass and every H attested with a name in Attested-by.
Only the Scribe writes this file, and only what the Conductor or the human gives it.

## Stage 1 — Discovery
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-1-set-up-the-project | ai-leads | awaiting-human | M:pass A:pass H:pending | groundskeeper-worker | docs/discovery/project-setup.md (verifier re-ran refused-push test: PASS) | Lotto — hook binding ("yes - hook binding", 2026-11-21); teammate-opened-it: pending | 2026-11-21 |
| cp-1-identify-target-users | human-leads | awaiting-human | M:fail A:pass H:pending | questioner-worker | docs/discovery/target-users.md (check script false-passes; no segment names a real person) | | 2026-11-21 |
| cp-1-user-interviews | human-only | skipped | M:- A:- H:- | | reason: "hackathon, no access to users" (owner's evidence decision, see docs/decisions.md) | | 2026-11-21 |
| cp-1-observation-and-contextual-inquiry | human-only | awaiting-human | M:fail A:fail H:pending | witness-worker | docs/discovery/research/dataset/ (verifier: blocked until owner notes and target-users.md exist) | | 2026-11-21 |
| cp-1-problem-definition | human-ai-collaborate | awaiting-human | M:pass A:fail H:pending | questioner-worker | docs/discovery/problem-definition.md (statement not chosen; candidates for team) | | 2026-11-21 |
| cp-1-assumption-mapping | human-ai-collaborate | awaiting-human | M:fail A:pass H:pending | questioner-worker | docs/discovery/assumptions.md (false-pass: no team picks) | | 2026-11-21 |
| cp-1-research-synthesis | human-ai-collaborate | awaiting-human | M:fail A:pass H:pending | witness-worker | docs/discovery/research/synthesis.md (verifier: M false-pass — "people" are files, surprise is worker's pick) | | 2026-11-21 |
| cp-1-draft-the-product-north-star | human-leads | awaiting-human | M:pass A:pass H:pending | architect-worker | NORTH_STAR.md (lint 0/0; status draft; who is four-group category — linter gap; thesis AI-proposed) | | 2026-11-21 |
| cp-1-personas | human-ai-collaborate | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-context | human-leads | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-jobs-to-be-done | human-ai-collaborate | awaiting-human | M:fail A:pass H:pending | questioner-worker | docs/discovery/jobs.md (false-pass: groups not people; [REVIEW NEEDED] on J8) | | 2026-11-21 |
| cp-1-object-mapping | human-ai-collaborate | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-user-flow-design | human-ai-collaborate | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-information-architecture | human-ai-collaborate | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-system-design | human-leads | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-ai-architecture | human-ai-collaborate | awaiting-human | M:pass A:pass H:pending | medium-worker | docs/build/ai-architecture.md | | 2026-11-21 |
| cp-1-technology-selection | human-leads | todo | M:- A:- H:- | | not run — owner chose PRD-focused subset (decisions.md) | | 2026-11-21 |
| cp-1-intelligence-mapping | human-ai-collaborate | awaiting-human | M:pass A:pass H:pending | medium-worker | docs/discovery/intelligence-map.md | | 2026-11-21 |

## Stage 2 — Validation
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-2-competitive-landscape-analysis | ai-leads | todo | M:- A:- H:- | | | | |
| cp-2-would-one-person-pay | human-only | todo | M:- A:- H:- | | | | |
| cp-2-design-validation-experiments | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-2-build-a-landing-page-or-minimal-test | ai-leads | todo | M:- A:- H:- | | | | |
| cp-2-capability-spike | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-2-run-experiments | human-leads | todo | M:- A:- H:- | | | | |
| cp-2-analyze-results | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-2-pivot-or-persevere | human-leads | todo | M:- A:- H:- | | | | |

## Stage 3 — Prototype
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-3-wireframing | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-3-visual-design | human-leads | todo | M:- A:- H:- | | | | |
| cp-3-content-design | human-leads | todo | M:- A:- H:- | | | | |
| cp-3-designing-the-ai-experience | human-leads | todo | M:- A:- H:- | | | | |
| cp-3-prototype-creation | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-3-interaction-design | human-leads | todo | M:- A:- H:- | | | | |
| cp-3-design-system-creation | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-3-accessibility-review | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-3-prototype-testing | human-only | todo | M:- A:- H:- | | | | |

## Stage 4 — Build
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-4-agent-readable-build-spec | human-leads | todo | M:- A:- H:- | | | | |
| cp-4-database-design | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-4-api-design | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-4-security-architecture | human-leads | todo | M:- A:- H:- | | | | |
| cp-4-privacy-and-data-design | human-leads | todo | M:- A:- H:- | | | | |
| cp-4-infrastructure-planning | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-4-ci-cd-setup | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-development-environment-setup | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-implement-against-the-spec | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-prompt-and-harness-development | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-4-writing-tests | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-eval-writing | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-code-review | human-leads | todo | M:- A:- H:- | | | | |
| cp-4-accessibility-implementation | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-analytics-instrumentation | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-technical-documentation | ai-leads | todo | M:- A:- H:- | | | | |
| cp-4-foundation-upkeep | ai-leads | todo | M:- A:- H:- | | | | |

## Stage 5 — Harden
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-5-load-testing | ai-leads | todo | M:- A:- H:- | | | | |
| cp-5-security-testing | human-leads | todo | M:- A:- H:- | | | | |
| cp-5-ai-red-teaming | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-5-penetration-testing | human-only | todo | M:- A:- H:- | | | | |
| cp-5-accessibility-audit | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-5-error-handling-review | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-5-privacy-review | human-leads | todo | M:- A:- H:- | | | | |
| cp-5-monitoring-setup | ai-leads | todo | M:- A:- H:- | | | | |
| cp-5-alerting-configuration | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-5-runbook-creation | ai-leads | todo | M:- A:- H:- | | | | |
| cp-5-disaster-recovery-testing | human-leads | todo | M:- A:- H:- | | | | |
| cp-5-user-beta | human-only | todo | M:- A:- H:- | | | | |

## Stage 6 — Launch
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-6-launch-planning | human-leads | todo | M:- A:- H:- | | | | |
| cp-6-communication | human-leads | todo | M:- A:- H:- | | | | |
| cp-6-staged-rollout | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-6-monitoring-during-launch | human-leads | todo | M:- A:- H:- | | | | |
| cp-6-user-support-triage | human-only | todo | M:- A:- H:- | | | | |
| cp-6-quick-fixes-and-hotfixes | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-6-launch-retrospective | human-only | todo | M:- A:- H:- | | | | |

## Stage 7 — Learn
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-7-analytics-review | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-7-funnel-analysis | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-7-cohort-analysis | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-7-support-ticket-analysis | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-7-user-interview-rounds | human-only | todo | M:- A:- H:- | | | | |
| cp-7-ai-quality-review | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-7-incident-retrospectives | human-only | todo | M:- A:- H:- | | | | |
| cp-7-synthesis-and-prioritization | human-leads | todo | M:- A:- H:- | | | | |

## Stage 8 — Iterate
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-8-prioritization | human-leads | todo | M:- A:- H:- | | | | |
| cp-8-design-iteration | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-8-feature-development | ai-leads | todo | M:- A:- H:- | | | | |
| cp-8-a-b-testing-setup | ai-leads | todo | M:- A:- H:- | | | | |
| cp-8-technical-debt-paydown | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-8-refactoring | ai-leads | todo | M:- A:- H:- | | | | |
| cp-8-documentation-updates | ai-leads | todo | M:- A:- H:- | | | | |

## Stage 9 — Scale
status: open

| Unit | Mode | Status | Checks | Produced-by | Evidence | Attested-by | Date |
|---|---|---|---|---|---|---|---|
| cp-9-performance-optimization-for-scale | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-9-cost-optimization | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-9-organizational-features | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-9-advanced-security-measures | human-leads | todo | M:- A:- H:- | | | | |
| cp-9-compliance | human-leads | todo | M:- A:- H:- | | | | |
| cp-9-internationalization | human-ai-collaborate | todo | M:- A:- H:- | | | | |
| cp-9-localization | human-leads | todo | M:- A:- H:- | | | | |
| cp-9-maintainer-succession | human-only | todo | M:- A:- H:- | | | | |

## Gates
| Stage | Verdict | Signed-by | Date | Report |
|---|---|---|---|---|

## Releases
Written by the Scribe when the owner signs the release checklist: the release commit (or tag).
`check_bypass.py` counts item 3 from the latest row. Never edited down.

| Date | Commit | Signed-by |
|---|---|---|

## Hook bypasses
Every bypass is listed permanently, never removed, even when cleared. **Cleared** stays blank until both hold: the docs are brought up to date, and the owner has signed a row in `docs/decisions.md` naming the range or commit, the reason and the remediation commit. The Scribe fills it only when the owner gives that sign-off, as `remediation <sha>; decisions.md <date> row; owner <name>`. A cleared bypass passes release-checklist item 3 and shows as a tension in the release record; an uncleared one fails item 3.

| Date | Range | Reason | By | Cleared |
|---|---|---|---|---|

## Open review flags
A row stays until the human says the flag is resolved. The Scribe then removes it and notes who resolved it and the decisions.md row.

| File | Flag raised by | Date |
|---|---|---|
| docs/discovery/jobs.md | verifier: J8 in scope but intelligence-map step 19 is "not here" | 2026-11-21 |
