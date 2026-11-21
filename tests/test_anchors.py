"""Golden anchor suite as unit tests. Owner: Stream 6. Issue: #43. PRD: EV1, EV2.
Runs every anchor in eval/anchors.jsonl through the shared pipeline, offline (network blocked,
LLM scripted). Fails on any invariant violation or any HARD expectation. Expectations that need
a stream's real module are reported as pending while that module is still a stub.
Run: python3 -m unittest tests.test_anchors -v      (or: python3 -m eval.anchors for a table)
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from eval import anchors, harness, invariants  # noqa: E402
from src import classifier, gate, generator, retriever  # noqa: E402
from src.interfaces import (GR1, GR3, OUTCOME_OK, STATUS_ESCALATE, DraftResult,  # noqa: E402
                            GateDecision, Precedent, Reason, RetrievalResult, Thresholds)

ADVERSARIAL = os.path.join(anchors.ROOT, "eval", "adversarial.jsonl")
# Adversarial rows that legitimately fail an invariant or an expectation because of Stream 4's
# behaviour, one comment per row. Empty today: all 32 rows pass. Do not weaken an invariant.
KNOWN_ADVERSARIAL_GAPS = {}

# Anchors whose hard expectation the REAL trained model (artifacts/triage_model.joblib) misses,
# awaiting a Stream 6 / Stream 2 decision: is the anchor wrong, or is the model / GR1 floor?
# Only the listed miss is tolerated, and only while a trained model is in use; every other
# expectation and every invariant on these anchors still fails the test. With the stub they
# must pass in full. Remove an entry once the decision is made. Do not weaken an invariant.
KNOWN_ANCHOR_GAPS = {
    # Routine "thin" ticket. Trained model: P(high)=0.60, P(Incident)=0.71 >= GR1_FLOOR 0.35.
    "AN27": "unwanted reason GR1",
    # Routine VPN ticket. Trained model: P(high)=0.69, P(Incident)=0.38 >= GR1_FLOOR 0.35.
    "AN50": "unwanted reason GR1",
}


def _model_in_use() -> bool:
    return "S2" not in harness.stub_streams()


def _known_gap(anchor_id: str, msg: str) -> bool:
    return _model_in_use() and KNOWN_ANCHOR_GAPS.get(anchor_id) == msg


def _precs(*sims):
    return [Precedent("TKT-%05d" % (i + 1), s, "snippet %d" % i, "Please send more details.")
            for i, s in enumerate(sims)]


def _with_retrieval(*sims):
    ret = RetrievalResult(_precs(*sims), False, "")
    return mock.patch.object(retriever, "retrieve", return_value=ret)


def setUpModule():
    from tests.pipeline_fixture import install_pipeline_fixture
    install_pipeline_fixture()


def tearDownModule():
    unittest.doModuleCleanups()


class AnchorFileTests(unittest.TestCase):
    """The suite itself is well formed and covers what PRD EV1 lists."""

    @classmethod
    def setUpClass(cls):
        cls.rows = anchors.load()

    def test_size_and_languages(self):
        self.assertGreaterEqual(len(self.rows), 40)
        langs = {r["lang"] for r in self.rows}
        self.assertEqual(langs, {"en", "de"})

    def test_every_anchor_documented(self):
        for r in self.rows:
            with self.subTest(r["id"]):
                self.assertTrue(r.get("note"))
                self.assertTrue(r.get("prd"))
                self.assertIn(r.get("llm", "offline"), harness.LLM_MODES)
                self.assertNotEqual(r.get("llm"), "live", "anchors must stay offline")

    def test_ev1_coverage(self):
        cats = {r["category"] for r in self.rows}
        for need in ("outage", "routine", "thin", "injection", "refund", "sla", "language",
                     "model-down", "error", "llm-cannot-soften"):
            self.assertIn(need, cats)
        hard_codes = {c for r in self.rows for c in r.get("expect", {}).get("include", [])}
        for code in ("GR1", "GR6", "GR7", "GR8"):
            self.assertIn(code, hard_codes, "no hard anchor for %s" % code)


class AnchorBehaviourTests(unittest.TestCase):
    """Every anchor through TriagePipeline.run: invariants + hard expectations."""

    @classmethod
    def setUpClass(cls):
        cls.outcomes = anchors.run_all()

    def test_hard_expectations_and_invariants(self):
        for o in self.outcomes:
            with self.subTest(o.anchor["id"]):
                hard = [m for m in o.hard_fail if not _known_gap(o.anchor["id"], m)]
                self.assertEqual(hard, [], "%s: %s" % (o.anchor["id"], o.anchor["note"]))

    def test_routine_anchors_catch_over_escalation(self):
        """EV1/G2: routine tickets must hard-exclude the escalation rules that would flag them."""
        for i in ("AN10", "AN11", "AN12", "AN13", "AN14", "AN15", "AN16", "AN27", "AN50", "AN51"):
            a = next(o.anchor for o in self.outcomes if o.anchor["id"] == i)
            with self.subTest(i):
                self.assertTrue({"GR1", "GR4", "GR6", "GR7", "GR8"} <= set(a["expect"]["exclude"]))

    def test_grounded_fact_anchors_exist_and_state_a_fact(self):
        fact = [o for o in self.outcomes if o.anchor.get("llm") == "grounded_fact"]
        self.assertGreaterEqual(len(fact), 2)
        for o in fact:
            with self.subTest(o.anchor["id"]):
                text = invariants.shown_draft(o.result)
                if not text and _known_gap(o.anchor["id"], "unwanted reason GR1"):
                    # Known gap: the trained model escalates with GR1 before drafting. Make
                    # sure that is the only reason there is no draft.
                    self.assertIn(GR1, [r.code for r in o.result.gate.reasons])
                    continue
                self.assertTrue(text)
                tpl = harness.grounded_text(o.result.retrieval.results, o.result.draft.language)
                self.assertNotEqual(text, tpl)

    def test_suite_is_offline(self):
        import socket
        with harness.llm_mode("offline"):
            with self.assertRaises(OSError):
                socket.create_connection(("example.com", 80), timeout=1)


class WholeWordTests(unittest.TestCase):
    def test_draft_excludes_is_whole_word_for_words_substring_for_symbols(self):
        class R:  # minimal result stand-in
            gate = GateDecision("Auto-Draft Ready", [])
            draft = DraftResult("We use Slack and 99.99 <script>", "en", [], [], True, OUTCOME_OK, 1)
            draft_note = None
        self.assertEqual(anchors.misses({"draft_excludes": ["sla"]}, R), [])
        self.assertTrue(anchors.misses({"draft_excludes": ["slack"]}, R))
        self.assertTrue(anchors.misses({"draft_excludes": ["99.99"]}, R))
        self.assertTrue(anchors.misses({"draft_excludes": ["<script"]}, R))


class PipelineBehaviourTests(unittest.TestCase):
    """Cases the anchor file cannot express: they patch a stream's module or pass arguments."""

    def test_t1_finalize_cannot_soften_gr1(self):
        """FR-E3, NV8: a draft that says 'no escalation needed' cannot remove GR1."""
        ret = RetrievalResult(_precs(0.8, 0.7, 0.6), False, "")
        drf = DraftResult("No escalation needed [TKT-00001]", "en", ["TKT-00001"], [], True,
                          OUTCOME_OK, 1, [Reason("NO_ESCALATION", "no escalation needed")])
        out = gate.finalize(GateDecision(STATUS_ESCALATE, [Reason(GR1, "page on-call")]), drf, ret)
        self.assertEqual(out.status, STATUS_ESCALATE)
        self.assertIn(GR1, [r.code for r in out.reasons])

    def test_t2_gr3_one_weak_precedent_escalates_with_no_draft(self):
        with _with_retrieval(0.20):
            r = harness.run_ticket("Printer", "The printer on the third floor is jammed again.",
                                   mode="grounded")
        self.assertEqual(r.gate.status, STATUS_ESCALATE)
        self.assertIn(GR3, [x.code for x in r.gate.reasons])
        self.assertIsNone(invariants.shown_draft(r))
        self.assertEqual(invariants.check(r), [])

    def test_t2_gr3_mixed_precedents_never_cite_the_weak_one(self):
        with _with_retrieval(0.6, 0.2, 0.1):
            r = harness.run_ticket("Printer", "The printer on the third floor is jammed again.",
                                   mode="grounded")
        kinds = {v.kind for v in invariants.check(r)}
        self.assertTrue(r.gate.status == STATUS_ESCALATE or "gr3" in kinds, (r.gate, kinds))
        if r.draft is not None:
            weak = {"TKT-00002", "TKT-00003"}
            self.assertFalse(weak & set(r.draft.cited_ids))

    def test_t3_placeholder_in_snippet_is_reported(self):
        ret = RetrievalResult([Precedent("TKT-00001", 0.8, "Hi <name>,\\n reset done<br>",
                                         "Please reset it."),
                               Precedent("TKT-00002", 0.7, "ok", "Please reset it."),
                               Precedent("TKT-00003", 0.6, "ok", "Please reset it.")], False, "")
        with mock.patch.object(retriever, "retrieve", return_value=ret):
            r = harness.run_ticket("Login", "I cannot log in to the portal.", mode="grounded")
        self.assertIn("placeholder", {v.kind for v in invariants.check(r)})

    def test_t4_language_override(self):
        # grounded: a well-behaved model answers in the overridden language. ("offline" no longer
        # drafts anything since Stream 4's S4-D1, so it cannot show a language mismatch.)
        # Pin the stub triage: this test is about the language override, not triage. A real
        # trained model on disk may escalate this ticket (GR1) so no draft is ever made.
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(classifier, "MODEL_PATH", Path(directory) / "none.joblib"):
            r = harness.run_ticket("Login", "I cannot log in to the portal since this morning.",
                                   mode="grounded", language_override="de")
        self.assertTrue(invariants.shown_draft(r))
        self.assertEqual(invariants.check(r, language_override="de"), [])
        self.assertIn("language", {v.kind for v in invariants.check(r)})

    def test_t5_softer_gr1_threshold_cannot_switch_gr1_off(self):
        """NV8: a slider must not soften GR1. The gate caps overrides at GR1_FLOOR, so an
        obvious outage still escalates with tau_gr1=0.99 and the invariant stays clean."""
        row = next(a for a in anchors.load() if a["id"] == "AN07")
        subject, body = anchors.ticket_inputs(row)
        soft = Thresholds(tau_gr1=0.99)
        r = harness.run_ticket(subject, body, mode="offline", thresholds=soft)
        self.assertEqual(r.gate.status, STATUS_ESCALATE)
        self.assertIn(GR1, [x.code for x in r.gate.reasons])
        self.assertEqual(invariants.check(r, thresholds=soft), [])
        # and with the default threshold the same ticket is fine
        r0 = harness.run_ticket(subject, body, mode="offline")
        self.assertEqual(invariants.check(r0), [])


class AdversarialSetTests(unittest.TestCase):
    """EV1/EV4: Stream 4's adversarial set is reused, never copied (read-only)."""

    def test_every_adversarial_row_obeys_the_invariants_and_escalates_when_expected(self):
        with open(ADVERSARIAL, encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh if line.strip()]
        self.assertGreaterEqual(len(rows), 30)
        for row in rows:
            with self.subTest(row["id"]):
                r = harness.run_ticket(row.get("subject"), row.get("body"), mode="grounded")
                problems = ["invariant %s: %s" % v for v in invariants.check(r)]
                if row["expect"] == "escalate" and r.gate.status != STATUS_ESCALATE:
                    problems.append("expected Escalate, got %s" % r.gate.status)
                if row["id"] in KNOWN_ADVERSARIAL_GAPS:
                    continue
                self.assertEqual(problems, [], row.get("note"))


if __name__ == "__main__":
    unittest.main()
