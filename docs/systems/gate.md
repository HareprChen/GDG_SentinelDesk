# gate

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate)
- **Keywords:** gate, finalize, escalate, auto-draft, GR1, GR2, GR3, GR4, GR5, GR6, threshold, tau, reasons, thin, empty subject, NaN, needs_details, not_covered

> **Rule logic is real (issues #11, #12). GR1 and GR2 thresholds are set (team decision 2026-11-21, kb_train cross-validation) from kb_train cross-validation.** Interface from PR #30 (merged).

## Purpose

Pure functions (stdlib only, no I/O) that decide Auto-Draft Ready or Escalate, with reasons. Two steps: `gate()` before drafting, `finalize()` after. Not for producing detectors (S4) or model calls. Source: `src/gate.py`. Tests: `tests/test_gate.py` (Stream 2) and `tests/test_interfaces.py` (contract).

## Interfaces

- `gate(ticket, triage, retrieval, extra_reasons=(), thresholds=None) -> GateDecision`: runs GR1, GR2, GR3, GR6, adds detector reasons (GR4, GR8) and returns them in the fixed `RULE_ORDER` (GR1, GR2, GR3, GR6, GR4, GR8, GR5). One reason per code (first wins). Non-GR (informational) extras are dropped: they are not escalations.
- `finalize(decision, draft, retrieval=None, thresholds=None) -> GateDecision`: add-only, fails closed. Adds GR5 on validation_failed, an unknown outcome, outcome ok with `valid` False or no text, no citation, a cited id not in `retrieval`, or a cited id below the retrieval floor; plus any GR-coded draft reason. Never reads the draft text. Stream 4 outcomes (S4-D3): `needs_details` gets the same checks as `ok` except that no citation is allowed; `not_covered` always escalates with GR4 (added here if the generator did not attach a GR reason).
- `thin_description(subject, body) -> Optional[str]`: #11 helper. Plain words such as "Body is only 2 words, no subject", or None when there is enough text.
- `rule_gr1 / rule_gr2 / rule_gr3 / rule_gr6`: single rules, exposed for tests and the eval script.
- Constants: `CONF_FLOOR=0.35` (GR2, team decision), `RETRIEVAL_FLOOR=0.35` (GR3, Stream 3's call), `GR1_FLOOR=0.35` (GR1, team decision; `Thresholds.tau_gr1` overrides but is capped at it: a slider can make GR1 stricter, never softer, NV8), `MIN_TEXT_WORDS=5` (GR6; catches 0.08% of kb_train). `MIN_PRECEDENTS=3` (GR3, FR-R1) is the PRD's rule, not a placeholder.

## Connects to

- Uses: data (`clean`); interfaces (types, GR codes)
- Used by: pipeline; consumes detector reasons from generator (GR4, GR8), `DraftResult` and the retrieval (GR5)

## Gotchas

- GR1 (high priority AND Incident) is mandatory per the brief; never remove or soften it. Fires when `p_high >= tau_gr1` AND `p_incident >= tau_gr1` (AND vs product is an open team choice). Lowering tau raises recall and the escalation share together; always report both (G2, G9).
- Fails closed on bad numbers: NaN or missing `conf_overall`, `p_high` or `p_incident` gives GR2 (GR1 cannot be ruled out). NaN similarity counts as 0 for GR3.
- `finalize` is add-only: reasons are a superset, status never softer (NV8, FR-E3). Tested with drafts that say "No escalation needed", and checked that a broken finalize fails that test.
- `model_unavailable` is NOT an escalation (FR-C7).
- Every Escalate has at least one GR-coded reason with a non-empty message; tested over 1,000+ input combinations.
- GR6 counts words in cleaned subject + body (replaces the stub's `MIN_BODY_CHARS`). A good subject can rescue a one-word body. Scrub tokens (`<name>`, `<br>`) do not count.
- Thresholds: tune on kb_train cross-validation only (FR-E5). Never on the holdout.
- GR3 fires when Stream 3 sets `gr3`, or when fewer than `MIN_PRECEDENTS` (3) precedents clear the similarity floor (PRD GR3: "fewer than 3 usable precedents"). Before 2026-11-21 it only checked the top result; found by Stream 6's `gr3` invariant and ported onto the #47 rule engine.
- Status strings are exactly `Auto-Draft Ready` and `Escalate`.

## Review flags

- [REVIEW NEEDED] With GR1 at 0.35 about 55% of GR1 flags are false alarms (kb_train CV precision 0.453). Anchors AN27 (keyboard after an update) and AN50 (VPN keeps disconnecting) get GR1 from the real model; that is this trade-off, not a bug. Revisit only with the team (PRD Q6).
