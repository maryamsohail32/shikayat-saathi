import os
import unittest
import uuid
from datetime import date

os.environ.pop("GROQ_API_KEY", None)

from core.evaluation import run_evaluation
from core.graph import build_graph
from core.presentation import (
    build_ics,
    build_printable_html,
    completeness_for,
    mermaid_diagram,
    regenerate_case,
    whatsapp_share_url,
)
from core.state import initial_state


class PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        graph = build_graph()
        config = {"configurable": {"thread_id": uuid.uuid4().hex}}
        cls.result = graph.invoke(initial_state(
            "K-Electric ne 2 mahine se ghalat bill bheja hai, amount Rs 28500 hai. "
            "Helpline par call ki thi lekin jawab nahi mila."), config)

    def test_completeness_is_field_count(self):
        meter = completeness_for({"issue_summary": "x", "company": "PTCL",
                                  "prior_attempt_known": True})
        self.assertEqual(meter["present_count"], 3)
        self.assertEqual(meter["total_count"], 6)
        self.assertIn("when_started", meter["missing"])

    def test_result_has_trust_and_urdu_fields(self):
        self.assertIn("formal written", self.result["authority_reason"])
        self.assertIn("موضوع", self.result["draft_urdu"])
        self.assertEqual(len(self.result["followup_dates"]), 2)
        self.assertTrue(self.result["severity_reason"])
        self.assertTrue(all("input_summary" in e and "edge" in e
                            for e in self.result["trace"]))

    def test_exports(self):
        self.assertTrue(whatsapp_share_url("hello world").startswith("https://wa.me/?text=hello%20world"))
        ics = build_ics(self.result, date(2026, 12, 10))
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 2)
        self.assertIn("20261217T100000", ics)
        report = build_printable_html(self.result)
        self.assertIn("Shikayat Saathi Case Report", report)
        self.assertIn("AI confidence nahi", report)

    def test_regenerate_from_edited_facts(self):
        updated = regenerate_case(self.result, {"company": "LESCO",
                                                "amount_pkr": "12000"}, tone="firm")
        self.assertIn("LESCO", updated["draft"])
        self.assertIn("12000", updated["draft"])
        self.assertEqual(updated["fact_sources"]["company"], "User ne edit kiya")
        self.assertEqual(updated["tone"], "firm")
        self.assertEqual(updated["trace"][-1]["node"], "Action Planner")

    def test_mermaid_fallback(self):
        diagram = mermaid_diagram(None)
        self.assertIn("safety_router", diagram)
        self.assertIn("critic", diagram)

    def test_evaluation_summary_shape(self):
        result = run_evaluation()
        self.assertEqual(result["cases"], 30)
        self.assertGreaterEqual(result["category_accuracy"], 0)
        self.assertIn("self-labeled", result["limitation"])


if __name__ == "__main__":
    unittest.main()
