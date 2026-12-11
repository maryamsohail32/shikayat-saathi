"""Unit tests for core/rules.py, adapted to actual scope: 5 categories,
3 escalation levels, real required/tracked fields."""
import unittest

from core.rules import (
    MAX_CLARIFICATION_ROUNDS, MAX_REVISIONS, completeness_for,
    completeness_score, critic_issues, decide_level, has_threat_language,
    missing_fields, route_after_completeness, route_after_critic,
    route_after_safety, strip_threat_language, ungrounded_numbers,
)

FACTS = {"issue_summary": "K-Electric ne November 2026 mein Rs 900 ka ghalat bill bheja",
         "company": "K-Electric", "when_started": "November 2026",
         "prior_attempt_known": True, "amount_pkr": "900",
         "reference_number": "1234"}


class TestRules(unittest.TestCase):
    def test_missing_fields_actual_scope(self):
        self.assertEqual(missing_fields("electricity", FACTS), [])
        self.assertEqual(missing_fields("banking", {"company": "HBL"}),
                         ["when_started", "prior_attempt_known"])
        # Explicit False is an answered field, not missing.
        facts = {"company": "PTCL", "when_started": "kal",
                 "prior_attempt_known": False}
        self.assertEqual(missing_fields("telecom", facts), [])
        self.assertEqual(missing_fields("gas", {}),
                         ["company", "when_started", "prior_attempt_known"])
        self.assertEqual(missing_fields("ecommerce", FACTS), [])

    def test_completeness_meter_is_field_count(self):
        self.assertEqual(completeness_score(FACTS), (6, 6))
        meter = completeness_for({"issue_summary": "x", "company": "PTCL"})
        self.assertEqual((meter["present_count"], meter["total_count"]), (2, 6))
        self.assertIn("amount_pkr", meter["missing"])

    def test_decide_level_three_levels(self):
        self.assertEqual(decide_level(None, False), 1)
        self.assertEqual(decide_level("informal", False), 1)
        self.assertEqual(decide_level("informal", True), 2)
        self.assertEqual(decide_level("formal", True), 3)
        self.assertEqual(decide_level(None, False, explicit_level=2), 2)
        self.assertEqual(decide_level("formal", True, explicit_level=9), 3)

    def test_routing_helpers_and_loop_limits(self):
        self.assertEqual(route_after_safety({"in_scope": True}), "intake")
        self.assertEqual(route_after_safety({"in_scope": False}), "refer_out")
        self.assertEqual(route_after_completeness({"missing_fields": []}),
                         "authority_router")
        self.assertEqual(route_after_completeness(
            {"missing_fields": ["company"], "clarification_rounds": 0}),
            "clarifier")
        self.assertEqual(route_after_completeness(
            {"missing_fields": ["company"],
             "clarification_rounds": MAX_CLARIFICATION_ROUNDS}),
            "authority_router")
        self.assertEqual(route_after_critic({"critic_passed": True}),
                         "action_planner")
        self.assertEqual(route_after_critic(
            {"critic_passed": False, "revision_count": 0}), "drafter")
        self.assertEqual(route_after_critic(
            {"critic_passed": False, "revision_count": MAX_REVISIONS}),
            "action_planner")

    def test_ungrounded_numbers(self):
        good = ("Subject: complaint. K-Electric bill Rs 900, November 2026, "
                "reference 1234. Kindly correct it.")
        self.assertEqual(ungrounded_numbers(good, FACTS), [])
        bad = good.replace("Rs 900", "Rs 9,500")
        self.assertIn("9500", ungrounded_numbers(bad, FACTS))
        self.assertEqual(
            ungrounded_numbers("CNIC [[CNIC_1]], bill Rs 900", FACTS), [])

    def test_threat_language(self):
        self.assertTrue(has_threat_language("main daftar mein aag laga dungi"))
        self.assertTrue(has_threat_language("unki khair nahi"))
        self.assertFalse(has_threat_language("Kindly resolve my issue."))
        self.assertNotIn("aag laga",
                         strip_threat_language("aag laga dungi, bill theek karo"))

    def test_critic_issues(self):
        ok = ("Subject: Formal complaint\nTo K-Electric: Rs 900 bill, "
              "November 2026, reference 1234. I request correction.")
        self.assertEqual(critic_issues(ok, FACTS), [])
        issues = critic_issues("Hello, bill Rs 9,500. aag laga dungi", FACTS)
        self.assertGreaterEqual(len(issues), 3)
        self.assertTrue(any("facts mein nahi" in i for i in issues))


if __name__ == "__main__":
    unittest.main()
