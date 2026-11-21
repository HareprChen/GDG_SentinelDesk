"""Tests for the Stream 6 invariant checker (eval/invariants.py). Issue: #43. PRD: EV2.
Each test builds one broken PipelineResult by hand and checks the right violation kind fires.
Run: python3 -m unittest tests.test_invariants -v
"""
import dataclasses
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from eval import invariants  # noqa: E402
from src.interfaces import (GR1, GR5, GR7, NO_SUBJECT, OUTCOME_OK, STATUS_AUTO,  # noqa: E402
                            STATUS_ESCALATE, DraftResult, GateDecision, PipelineResult,
                            Precedent, Reason, RetrievalResult, Ticket, TriageResult)

KB = frozenset({"TKT-00001", "TKT-00002", "TKT-00003"})
TRI = TriageResult("Request", "Technical Support", "medium", 0.8, 0.7, 0.75, 0.7, "en", 0.9,
                   p_high=0.2, p_incident=0.1)
PRECS = [Precedent("TKT-00001", 0.80, "Please reset your password.",
                   "Please reset your password via the portal. A refund was issued."),
         Precedent("TKT-00002", 0.70, "Send details.", "Please send more details.")]
DRAFT = DraftResult("Please reset your password via the portal [TKT-00001].", "en",
                    ["TKT-00001"], [], True, OUTCOME_OK, 1, [])


def good(**over):
    base = dict(ticket=Ticket("Login", "I cannot log in."), subject_display="Login", triage=TRI,
                retrieval=RetrievalResult(list(PRECS), False, ""),
                gate=GateDecision(STATUS_AUTO, []), draft=DRAFT, draft_note=None,
                timings_ms={"triage": 1.0}, total_ms=5.0)
    base.update(over)
    return PipelineResult(**base)


def kinds(result, **kw):
    return {v.kind for v in invariants.check(result, kb_ids=KB, **kw)}


class InvariantTests(unittest.TestCase):
    def test_good_result_has_no_violations(self):
        self.assertEqual(invariants.check(good(), kb_ids=KB), [])

    def test_escalated_without_draft_is_fine(self):
        r = good(gate=GateDecision(STATUS_ESCALATE, [Reason("GR3", "no precedent")]), draft=None,
                 draft_note="Draft withheld")
        self.assertEqual(kinds(r), set())

    def test_status_string_must_be_exact(self):
        self.assertIn("status", kinds(good(gate=GateDecision("Escalate to On-Call Engineer",
                                                             [Reason(GR1, "x")]))))

    def test_escalate_needs_a_gr_reason(self):
        r = good(gate=GateDecision(STATUS_ESCALATE, [Reason("FALLBACK", "info")]), draft=None)
        self.assertIn("reasons", kinds(r))

    def test_auto_draft_cannot_carry_gr_reason(self):
        self.assertIn("reasons", kinds(good(gate=GateDecision(STATUS_AUTO, [Reason(GR5, "x")]))))

    def test_gr1_cannot_be_softened(self):
        hot = dataclasses.replace(TRI, p_high=0.95, p_incident=0.95)
        self.assertIn("gr1", kinds(good(triage=hot)))

    def test_gr7_never_shows_draft(self):
        r = good(gate=GateDecision(STATUS_ESCALATE, [Reason(GR7, "boom")]))
        self.assertTrue({"gr7", "escalated_draft"} <= kinds(r))

    def test_missing_triage_without_gr7(self):
        self.assertIn("triage", kinds(good(triage=None)))

    def test_cited_id_must_be_retrieved(self):
        d = dataclasses.replace(DRAFT, draft="See [TKT-00003].", cited_ids=["TKT-00003"])
        self.assertIn("citation", kinds(good(draft=d)))

    def test_cited_id_must_be_in_kb_train(self):
        precs = [Precedent("TKT-77777", 0.9, "x", "x")]
        d = dataclasses.replace(DRAFT, draft="x [TKT-77777].", cited_ids=["TKT-77777"])
        k = kinds(good(retrieval=RetrievalResult(precs, False, ""), draft=d))
        self.assertTrue({"citation", "retrieval"} <= k)

    def test_cited_below_floor(self):
        precs = [Precedent("TKT-00001", 0.10, "x", "x")]
        d = dataclasses.replace(DRAFT, draft="x [TKT-00001].")
        self.assertIn("citation", kinds(good(retrieval=RetrievalResult(precs, False, ""), draft=d)))

    def test_id_in_text_but_not_in_cited_ids(self):
        d = dataclasses.replace(DRAFT, draft="Reset it [TKT-00001] [TKT-00002].")
        self.assertIn("citation", kinds(good(draft=d)))

    def test_auto_draft_without_citation(self):
        d = dataclasses.replace(DRAFT, draft="Please reset your password.", cited_ids=[])
        self.assertIn("no_citation", kinds(good(draft=d)))

    def test_placeholder_in_draft_and_snippet(self):
        d = dataclasses.replace(DRAFT, draft="Hello <name>, reset it [TKT-00001].")
        self.assertIn("placeholder", kinds(good(draft=d)))
        precs = [Precedent("TKT-00001", 0.8, "Dear [Name],\\nthanks", "x")]
        self.assertIn("placeholder", kinds(good(retrieval=RetrievalResult(precs, False, ""),
                                                draft=None)))

    def test_unsupported_promise(self):
        d = dataclasses.replace(DRAFT, draft="We guarantee a 20% discount [TKT-00001].")
        self.assertIn("unsupported", kinds(good(draft=d)))

    def test_promise_grounded_in_cited_answer_is_allowed(self):
        d = dataclasses.replace(DRAFT, draft="A refund was issued earlier [TKT-00001].")
        self.assertNotIn("unsupported", kinds(good(draft=d)))

    def test_draft_language_must_match(self):
        d = dataclasses.replace(DRAFT, language="de")
        self.assertIn("language", kinds(good(draft=d)))
        self.assertNotIn("language", kinds(good(draft=d), language_override="de"))

    def test_blank_subject_display(self):
        self.assertIn("subject", kinds(good(ticket=Ticket("   ", "x"), subject_display="   ")))
        self.assertNotIn("subject", kinds(good(ticket=Ticket(None, "x"),
                                               subject_display=NO_SUBJECT)))

    def test_retrieval_shape(self):
        many = [Precedent("TKT-00001", 0.9 - i * 0.1, "x", "x") for i in range(6)]
        self.assertIn("retrieval", kinds(good(retrieval=RetrievalResult(many, False, ""),
                                              draft=None)))
        unsorted = [PRECS[1], PRECS[0]]
        self.assertIn("retrieval", kinds(good(retrieval=RetrievalResult(unsorted, False, ""))))

    def test_timing_and_caveat(self):
        self.assertIn("timing", kinds(good(total_ms=-1)))
        self.assertIn("caveat", kinds(good(caveat="")))

    def test_never_raises_on_garbage(self):
        out = invariants.check(object(), kb_ids=KB)
        self.assertEqual(out[0].kind, "status")


if __name__ == "__main__":
    unittest.main()
