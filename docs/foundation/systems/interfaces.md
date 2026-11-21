# interfaces

- **Last reviewed:** 2026-11-21
- **Owner:** All streams (change only together) (person not yet named; stream owner per interfaces.md)
- **Keywords:** interfaces, contract, handoff, types, dataclass, Ticket, Reason, GateDecision, thresholds, status, GR codes, interfaces.md

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

The shared contract: frozen dataclasses, constants and GR codes in `src/interfaces.py`, mirrored in `interfaces.md` (repo root). Guarded by `tests/test_interfaces.py`. Not logic.

## Interfaces

- Types: Ticket, Reason, TriageResult, Precedent, RetrievalResult, Thresholds, GateDecision, DraftResult, PipelineResult.
- Constants: STATUS_AUTO, STATUS_ESCALATE, LANG_*, NO_SUBJECT, CAVEAT, GR1..GR8, OUTCOME_*. Types include EscalationShare; Thresholds has tau_gr1; TriageResult p_high/p_incident are required.

## Connects to

- Uses: stdlib only
- Used by: every module in src/

## Gotchas

- If `interfaces.md` and `src/interfaces.py` disagree, fix both in the same commit.
- Change a type only with every stream owner's agreement; keep signatures and field names when replacing a stub.
- Status: proposed under issue #2; team agreement is not recorded.
- Run `python3 -m unittest discover -s tests -v` before pushing.

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
