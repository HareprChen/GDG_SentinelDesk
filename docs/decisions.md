# Decisions

A decision is recorded here only after the human said yes. Proposals stay out of this file
(or are marked `proposed` and carry no date in `decided-by`). Never edit an old row: add a new
row that supersedes it.

| date | decision | evidence | decided-by | supersedes |
|---|---|---|---|---|
| <YYYY-MM-DD> | <what was decided, in one sentence> | <path or quote that supports it> | <name> | <date or row of the decision this replaces, or -> |
| <YYYY-MM-DD> | Accept hook bypass `<sha or sha..sha>`: reason <why it was pushed with --no-verify>; remediation `<sha of the commit that really updated the docs>`; docs `docs/foundation/systems/<name>.md` (every system doc the remediation fixed) | `PDLC_STATE.md` Hook bypasses row; `check_bypass.py` output | <the owner named in PDLC_STATE.md. Only the owner's own yes; an agent never writes this name> | - |

The second row is an example of the bypass-acceptance row that clears a hook bypass for release-checklist item 3 (with the docs brought up to date). `check_bypass.py` reads this file from HEAD, so the row must be committed. It matches the commit or range, the word "bypass", a reason, `remediation <sha>`, the doc path(s) under `docs/foundation/systems/` and the owner in the decided-by cell. The remediation commit must change each named doc with a non-whitespace diff, and each doc's `Last reviewed` date must be on or after the bypass.
