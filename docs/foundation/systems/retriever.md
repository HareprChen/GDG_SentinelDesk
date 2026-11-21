# retriever

- **Last reviewed:** 2026-11-21
- **Owner:** S3 (Retrieval) (person not yet named; stream owner per interfaces.md)
- **Keywords:** retrieve, retrieval, precedent, similarity, kb_train, index, embedding, GR3, snippet

> **STUBS (proposed, issue #2).** Describes the stub code and `interfaces.md` as proposed. The team has not yet agreed. Real modules replace the bodies later.

## Purpose

Finds up to 5 similar past tickets from kb_train and flags when none is close. Not for drafting or gating. Source: `src/retriever.py`.

## Interfaces

- `retrieve(text: str, k: int = 5) -> RetrievalResult`: `text` is `ticket_text(...)`. 0 to 5 Precedents, best first, cleaned snippet and answer. `gr3=True` means no close precedent.
- STUB returns 3 fake precedents (TKT-00001..3); empty text gives gr3=True.

## Connects to

- Uses: data (`clean`, and `assert_index_ids_subset` in the real version)
- Used by: pipeline, generator (precedents), gate (reads `gr3` and top similarity)

## Gotchas

- Index kb_train ONLY (leakage rule, NV1). Call `assert_index_ids_subset` when building.
- `ticket_id` is always TKT-xxxxx, five digits; fake stub ids are not real.
- GR3 is defined in two places: retriever sets `gr3`, gate also compares top similarity to `tau_retrieval`. Keep them consistent.
- k is clamped to 0..5.
- May raise on a real index error; only pipeline catches.

## Review flags

- [REVIEW NEEDED] Whole doc reflects STUBS from issue #2; re-check when the real module lands and the team agrees the interface.
