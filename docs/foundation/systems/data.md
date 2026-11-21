# data

- **Last reviewed:** 2026-11-21
- **Owner:** S1 (Data & Evaluation) (person not yet named; stream owner per interfaces.md)
- **Keywords:** data, clean, ticket_text, kb_train, holdout, leakage, placeholder tokens, preprocessing

> `clean` and `ticket_text` are shared production interfaces; split/loading code is implemented for issue #3. Other data helpers may still be stubs.

## Purpose

Cleans raw ticket text and joins subject and body the one agreed way. Owns the kb_train id set and the holdout. Not for modelling or retrieval. Source: `src/data.py`.

## Interfaces

- `clean(text) -> str`: strips the dataset scrub tokens (`SCRUB_TOKENS`: name, tel_num, email, acc_num, amount, ..., case-insensitive), `[Name]`, `<br>` variants and literal backslash-n. Unknown tokens like `<config>` stay. Any non-str (None, NaN) gives "". Never raises.
- `ticket_text(subject, body) -> str`: the only way to join subject and body. Safe for None, empty or blank subject.
- `kb_train_ids() -> FrozenSet[str]`: reads ids from the frozen kb_train split.
- `assert_index_ids_subset(ids) -> None`: raises AssertionError on any non-kb_train id.
- `load_split() -> (kb_train, holdout)`, `split_hash() -> str`: random_state=42 shuffle, 80/20, ids TKT-{i:05d}; ids start at TKT-00000 over df.sample(frac=1.0, random_state=42), split iloc[:int(n*0.8)]; holdout handed to inference has only ticket_id, subject, body. Processed files are checked against the manifest and for disjoint ids.
- `load_holdout_labels() -> List[dict]`: separate scoring-only read of ticket_id, type, queue and priority, after predictions.
- `escalation_share(results, scope, label_basis) -> EscalationShare`: S1 computes, S5 displays (FR-C6, FR-E2). "true" basis is a STUB (RC8).

## Connects to

- Uses: interfaces types; stdlib `re` only
- Used by: triage, retriever, gate, pipeline (via `clean`, `ticket_text`); retriever builders (via the id check)

## Gotchas

- Leakage rule: `load_split()` never parses holdout answer/type/queue/priority columns. `load_holdout_labels()` is called only by evaluation scoring, after predictions exist (NV1, FR-R2).
- Subject can be None, empty or whitespace; always go through `ticket_text`, never concatenate by hand.
- The dataset `language` column is never used anywhere.
- Source is one file: `aa_dataset-tickets-multi-lang-5-2-50-version.csv` (28,587 rows, sha256 `f187c090…`, `split.HF_FILE`). `load_raw()` downloads only that file; never `load_dataset(HF_DATASET)`, whose train split joins all three repo CSVs (61,765 rows, incl. a German file with no answer/type, 5 priorities, 42 queues, and a 20k file repeating 8,395 bodies). `validate_raw()` rejects a cached mix; delete `data/raw/tickets.csv` and `data/processed/` and rerun.
- **Only the 28,587-row file is accepted.** `split.load_raw()` refuses any raw CSV whose sha256 is not `CANONICAL_SHA256` (`require_canonical`), so the 61,765-row mix, the 20k file or an edited copy never produce a split. The manifest records `source_sha256`; every reader (`load_split`, `split_hash`, `kb_train_ids`, `load_holdout_labels`) refuses a saved split whose source is not the canonical file. Older manifests without the field pass only if they are the canonical 28,587-row split (`split.CANONICAL_SPLIT_HASH`). `split_hash` covers only the id sequence, which depends on the row count alone, so `source_sha256` is what identifies the file.

## Review flags

- [REVIEW NEEDED] Confirm the authoritative dataset source/order and resolve the documented row-count discrepancy.
