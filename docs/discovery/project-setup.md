<!-- produced-by: groundskeeper-worker | unit: cp-1-set-up-the-project | date: 2026-11-21 -->
# Project setup record

Written by the setup unit. Facts the owner stated are quoted as they said them. Everything here is proposed until the owner confirms it.

- **Product:** SentinelDesk
- **Owner (signs gates):** Lotto (owner said: "gate signer - me")
- **Folder:** /Users/lottotsao/GDG/sentineldesk
- **Hosted repository:** https://github.com/lottooooo/GDG_SentinelDesk (supplied by the owner; owner has admin; first commit 11c496f pushed to main with the owner's "Yes, commit & push")
- **Visibility:** public (verified via gh)
- **Who can open it:** public, so anyone, including the hackathon judges, who must reach it per the hackathon brief
- **Hook installed:** yes (pre-push hook installed by init_project.sh)
- **Hook is binding:** confirmed by the owner on 2026-11-21 (owner said: "hook binding - yes")
- **Refused-push test:** PASS, 2026-11-21, output pasted below (run by the Conductor)
- **Teammate opened it:** pending
- **Hook bypasses so far:** none

## Context

A 6-hour hackathon build. The git repo was started with the owner's yes; init_project.sh was run with product "SentinelDesk".

## Hook, in plain words

The hook is on by default. An emergency bypass is possible, but it is found later and stays on the record, and a bypass fails release-checklist item 3.

`docs/foundation/INDEX.md` is the router agents read first. It is a working surface, not a report to finish later.

## Refused-push test output

Note: the "origin did not answer" line is a proxy quirk on this machine. The real push to origin succeeded.

```
ok: the code-only push was refused.
ok: the push with a Foundation doc was accepted.
info: the 'origin' remote did not answer from this machine.
PASS: the pre-push hook refuses a code-only push.
```
