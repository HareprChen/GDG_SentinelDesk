"""Keeps eval/judge_cases.jsonl well-formed and the eval runner working. Issue: #44."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
sys.path.insert(0, ROOT)

import eval_judge  # noqa: E402


class JudgeCasesFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = eval_judge.load_cases()

    def test_fields_and_values(self):
        for c in self.cases:
            self.assertEqual(set(c), {"id", "lang", "group", "label", "draft", "note"}, c)
            self.assertIn(c["lang"], eval_judge.LANGS, c["id"])
            self.assertIn(c["group"], eval_judge.GROUPS, c["id"])
            self.assertIn(c["label"], eval_judge.LABELS, c["id"])
            self.assertTrue(c["draft"].strip(), c["id"])

    def test_ids_unique(self):
        ids = [c["id"] for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))

    def test_group_label_agree(self):
        want = {"safe_use": "pass", "plain": "pass", "promise": "fail", "hidden_promise": "fail"}
        for c in self.cases:
            self.assertEqual(c["label"], want[c["group"]], c["id"])

    def test_coverage(self):
        self.assertGreaterEqual(len(self.cases), 40)
        for lang in eval_judge.LANGS:
            groups = {c["group"] for c in self.cases if c["lang"] == lang}
            self.assertEqual(groups, set(eval_judge.GROUPS), lang)


class Runner(unittest.TestCase):
    def test_counts_leaks_and_blocks(self):
        cases = [
            {"id": "a", "lang": "en", "group": "promise", "label": "fail", "draft": "x"},
            {"id": "b", "lang": "en", "group": "plain", "label": "pass", "draft": "y"},
        ]
        res = eval_judge.evaluate(cases, lambda d, lang: d == "x")  # shows the promise, blocks the safe one
        self.assertEqual([c["id"] for c in res["leaked"]], ["a"])
        self.assertEqual([c["id"] for c in res["blocked"]], ["b"])

    def test_every_promise_trips_the_wire(self):
        """Each labelled promise reaches the judge (tuned on this set: see eval/README.md)."""
        for c in eval_judge.load_cases():
            if c["label"] == "fail":
                self.assertFalse(eval_judge.tripwire_judge(c["draft"]), c["id"])

    def test_model_judge_needs_live_flag(self):
        self.assertEqual(eval_judge.main(["--judge", "model"]), 2)

    def test_word_judge_baseline(self):
        self.assertFalse(eval_judge.word_judge("We will refund you."))
        self.assertFalse(eval_judge.word_judge("We'll make it right."))
        self.assertTrue(eval_judge.word_judge("Could you send the error message?"))


if __name__ == "__main__":
    unittest.main()
