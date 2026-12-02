"""Synthetic boundary tests; no clinical approval or model-quality claims."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from answer_policy import AssessmentContext, AnswerEntry, select_fixed_answer


class AnswerPolicyTests(unittest.TestCase):
    def setUp(self):
        self.context = AssessmentContext(1, 2, "OS", 1)
        self.entry = AnswerEntry("SYSTEM_SCOPE", "Synthetic reviewed text", "test:scope-v1", True, True)
        self.args = dict(authenticated=True, permitted=True, topic="SYSTEM_SCOPE", entry=self.entry)

    def test_fixed_answer_carries_source(self):
        result = select_fixed_answer(**self.args)
        self.assertEqual((result.action, result.provenance), ("answer", "test:scope-v1"))

    def test_denied_requests_disclose_no_content(self):
        for field in ("authenticated", "permitted"):
            result = select_fixed_answer(**(self.args | {field: False}))
            self.assertEqual((result.action, result.text, result.provenance), ("fallback", "", ""))

    def test_review_and_evidence_boundaries(self):
        for entry in (None, replace(self.entry, approved=False), replace(self.entry, enabled=False),
                      replace(self.entry, source=" "), replace(self.entry, text=""),
                      replace(self.entry, topic="RECORDED_RESULT")):
            self.assertEqual(select_fixed_answer(**(self.args | {"entry": entry})).action, "fallback")

    def test_missing_and_unsupported_topics(self):
        self.assertEqual(select_fixed_answer(**(self.args | {"topic": None})).action, "clarify")
        self.assertEqual(select_fixed_answer(**(self.args | {"topic": "UNSUPPORTED"})).action, "fallback")

    def test_context_is_required_and_unknown_eye_clarifies(self):
        self.assertEqual(select_fixed_answer(**self.args, requires_context=True).action, "clarify")
        self.assertEqual(select_fixed_answer(**self.args, requested=self.context).action, "clarify")
        unknown = replace(self.context, eye="Unknown")
        self.assertEqual(select_fixed_answer(**self.args, requested=unknown, current=unknown).action, "clarify")

    def test_each_context_dimension_is_bound(self):
        for changes in ({"encounter_id": 9}, {"assessment_id": 9}, {"eye": "OD"}, {"revision": 2}):
            result = select_fixed_answer(**self.args, requested=self.context,
                                         current=replace(self.context, **changes))
            self.assertEqual((result.action, result.text), ("fallback", ""))

    def test_matching_context_allows_reviewed_entry(self):
        self.assertEqual(select_fixed_answer(**self.args, requested=self.context,
                                            current=self.context).action, "answer")

    def test_record_and_unknown_categories_cannot_be_fixed_answers(self):
        for topic in ("RECORDED_RESULT", "ASSESSMENT_STATUS", "INVENTED"):
            result = select_fixed_answer(**(self.args | {
                "topic": topic, "entry": replace(self.entry, topic=topic)}))
            self.assertEqual((result.action, result.text), ("fallback", ""))


if __name__ == "__main__":
    unittest.main()
