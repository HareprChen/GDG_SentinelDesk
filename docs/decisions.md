# Decisions

A decision is recorded here only after the human said yes. Proposals stay out of this file
(or are marked `proposed` and carry no date in `decided-by`). Never edit an old row: add a new
row that supersedes it.

| date | decision | evidence | decided-by | supersedes |
|---|---|---|---|---|
| <YYYY-MM-DD> | <what was decided, in one sentence> | <path or quote that supports it> | <name> | <date or row of the decision this replaces, or -> |
| <YYYY-MM-DD> | Accept hook bypass `<sha or sha..sha>`: reason <why it was pushed with --no-verify>; remediation `<sha of the commit that really updated the docs>`; docs `docs/foundation/systems/<name>.md` (every system doc the remediation fixed) | `PDLC_STATE.md` Hook bypasses row; `check_bypass.py` output | <the owner named in PDLC_STATE.md. Only the owner's own yes; an agent never writes this name> | - |
| 2026-11-21 | Owner and gate signer is Lotto. | Owner's words in chat: "gate signer - me" | Lotto | - |
| 2026-11-21 | Pre-push Foundation hook is binding. | Owner's words in chat: "hook binding - yes" | Lotto | - |
| 2026-11-21 | Discovery evidence is the official dataset (artifact analysis of real tickets) plus the challenge brief, option "Dataset + brief (Recommended)". Interview-only checks stay open, reason: "hackathon, no access to users". | Owner's choice in chat: "Dataset + brief (Recommended)" | Lotto | - |
| 2026-11-21 | Scope is a PRD-focused subset of Stage 1 (setup, target users, dataset observation, synthesis, problem definition, North Star, jobs, assumptions, AI architecture, intelligence map), then a PRD, option "PRD-focused subset (Recommended)". | Owner's choice in chat: "PRD-focused subset (Recommended)" | Lotto | - |
| 2026-11-21 | Target users are all four groups. Tension recorded: the North Star linter expects one specific who; to be decided when the North Star is drafted. | Owner's words in chat: "in that case, all of them are our target user because we are building one system that touches all of them" | Lotto | - |
| 2026-11-21 | Real person to call: none. | Owner's words in chat: "none" | Lotto | - |
| 2026-11-21 | Owner chose option (a) for target users: keep the four groups, each marked "unvalidated" (recommended for a hackathon). The failed missing-real-person check (cp-1-identify-target-users [M]) stays on record as a known tension, reason "no access to users". We carry on; the Stage 1 gate shows it as "Holds, with a tension recorded". | Owner's words in chat: "ye s0 (a) Keep the four groups, marked "unvalidated" (recommended for a hackathon). The failure stays on record as a known tension with the reason "no access to users". We carry on, and the Stage 1 gate later shows it openly as "Holds, with a tension recorded"." | Lotto | - |
| 2026-11-21 | Owner delegated open choices ("u decide") on the ticket samples: owner's reading notes not supplied. Discovery proceeds on the witness-worker artifact analysis; recorded as a tension for the Stage 1 gate. | Owner's words in chat: "u decide" | Lotto | - |
| 2026-11-21 | Team review is the human check. The PRD and North Star are pushed to the repo once completed so the team can discuss each item. All human-only items stay `proposed — for team review` until the team decides in the repo. | Owner's words in chat: "I want to push the PRD and north star once compelted to the repo so we can discuss each item on it as a team" | Lotto | - |
| 2026-11-21 | PRD (docs/draft_PRD.md) assembled by questioner-worker from Stage 1 artifacts; status proposed, for team review. Pushed to the repo at the owner's request. | Owner's words in chat: "I want to push the PRD and north star once compelted to the repo so we can discuss each item on it as a team" | Lotto (push request) | - |

The second row is an example of the bypass-acceptance row that clears a hook bypass for release-checklist item 3 (with the docs brought up to date). `check_bypass.py` reads this file from HEAD, so the row must be committed. It matches the commit or range, the word "bypass", a reason, `remediation <sha>`, the doc path(s) under `docs/foundation/systems/` and the owner in the decided-by cell. The remediation commit must change each named doc with a non-whitespace diff, and each doc's `Last reviewed` date must be on or after the bypass.
