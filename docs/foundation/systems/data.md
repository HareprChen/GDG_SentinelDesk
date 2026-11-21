# data

- **Last reviewed:** 2026-11-21
- **Owner:** S1 (Data & Evaluation) (person not yet named; stream owner per interfaces.md)
- **Keywords:** data, clean, ticket_text, kb_train, holdout, leakage, placeholder tokens, preprocessing

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Cleans raw ticket text and joins subject and body the one agreed way. Owns the kb_train id set and the holdout. Not for modelling or retrieval. Source: `src/data.py`.

## Interfaces

- `clean(text) -> str`: strips the dataset scrub tokens (`SCRUB_TOKENS`: name, tel_num, email, acc_num, amount, ..., case-insensitive), `[Name]`, `<br>` variants and literal backslash-n. Unknown tokens like `<config>` stay. Any non-str (None, NaN) gives "". Never raises.
- `ticket_text(subject, body) -> str`: the only way to join subject and body. Safe for None, empty or blank subject.
- `kb_train_ids() -> FrozenSet[str]`: STUB returns fake ids TKT-00001..3.
- `assert_index_ids_subset(ids) -> None`: raises AssertionError on any non-kb_train id.
- `load_split() -> (kb_train, holdout)`, `split_hash() -> str`: STUBS raising NotImplementedError. random_state=42 shuffle, 80/20, ids TKT-{i:05d}; ids start at TKT-00000 over df.sample(frac=1.0, random_state=42), split iloc[:int(n*0.8)]; row key is `ticket_id`; holdout handed to inference has only ticket_id, subject, body.
- `escalation_share(results, scope, label_basis) -> EscalationShare`: S1 computes, S5 displays (FR-C6, FR-E2). "true" basis is a STUB (RC8).

## Connects to

- Uses: interfaces types; stdlib `re` only
- Used by: triage, retriever, gate, pipeline (via `clean`, `ticket_text`); retriever builders (via the id check)

## Gotchas

- Leakage rule: only S1 scores the holdout. No function takes or returns holdout answers or labels at inference (NV1, FR-R2).
- Subject can be None, empty or whitespace; always go through `ticket_text`, never concatenate by hand.
- The dataset `language` column is never used anywhere.
- `kb_train_ids` is a STUB with fake ids; do not trust it as the real split.
- Data source is unsettled (Hugging Face vs `data/raw/tickets.csv`, 28,587 rows); S1 decides (interfaces.md item 13).

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
