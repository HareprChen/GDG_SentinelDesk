# data

- **Last reviewed:** 2026-11-21
- **Owner:** S1 (Data & Evaluation) (person not yet named; stream owner per interfaces.md)
- **Keywords:** data, clean, ticket_text, kb_train, holdout, leakage, placeholder tokens, preprocessing

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Cleans raw ticket text and joins subject and body the one agreed way. Owns the kb_train id set and the holdout. Not for modelling or retrieval. Source: `src/data.py`.

## Interfaces

- `clean(text: Optional[str]) -> str`: strips `<name> <tel_num> <email> [Name] <br>` and literal backslash-n. None gives "". Never raises.
- `ticket_text(subject, body) -> str`: the only way to join subject and body. Safe for None, empty or blank subject.
- `kb_train_ids() -> FrozenSet[str]`: STUB returns fake ids TKT-00001..3.
- `assert_index_ids_subset(ids) -> None`: raises AssertionError on any non-kb_train id.

## Connects to

- Uses: nothing (stdlib `re` only)
- Used by: triage, retriever, gate, pipeline (via `clean`, `ticket_text`); retriever builders (via the id check)

## Gotchas

- Leakage rule: only S1 scores the holdout. No function takes or returns holdout answers or labels at inference (NV1, FR-R2).
- Subject can be None, empty or whitespace; always go through `ticket_text`, never concatenate by hand.
- The dataset `language` column is never used anywhere.
- `kb_train_ids` is a STUB with fake ids; do not trust it as the real split.
- Data source is unsettled (Hugging Face vs `data/raw/tickets.csv`, 28,587 rows); S1 decides (interfaces.md item 13).

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
