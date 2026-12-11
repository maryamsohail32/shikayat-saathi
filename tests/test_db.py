"""SQLite save/load/escalate tests using a temporary database."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core import db  # noqa: E402


def sample_state():
    return {
        "raw_text": "K-Electric bill ghalat hai 2 mahine se",
        "language": "roman_urdu",
        "category": "electricity",
        "severity": "medium",
        "escalation_level": 1,
        "facts": {"company": "K-Electric"},
        "authority": {"name": "Your electricity distribution company"},
        "summary_roman_urdu": "Bijli ki complaint hai.",
        "draft": "Subject: complaint\n...",
        "draft_method": "template",
        "critic_passed": True,
        "trace": [{"node": "Intake", "decision": "facts nikale", "latency_ms": 1.0}],
    }


class TestDb(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

    def tearDown(self):
        os.unlink(self.path)

    def test_save_list_get_escalate(self):
        case_id = db.save_case(sample_state(), self.path)
        cases = db.list_cases(self.path)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["company"], "K-Electric")

        case = db.get_case(case_id, self.path)
        self.assertEqual(case["draft"]["method"], "template")
        self.assertEqual(len(case["trace"]), 1)

        escalated = db.escalate_case(case_id, db_path=self.path)
        self.assertEqual(escalated["escalation_level"], 2)
        self.assertEqual(escalated["status"], "Escalated")
        self.assertEqual(len(escalated["escalations"]), 1)

        db.update_status(case_id, "Resolved", self.path)
        self.assertEqual(db.get_case(case_id, self.path)["status"], "Resolved")

    def test_raw_text_stored_masked_only(self):
        state = sample_state()
        state["raw_text"] = "Mera CNIC 35202-1234567-1 hai, bill ghalat hai"
        case_id = db.save_case(state, self.path)
        stored = db.get_case(case_id, self.path)["raw_text"]
        self.assertNotIn("35202-1234567-1", stored)
        self.assertIn("[[CNIC_1]]", stored)

    def test_schema_sql_matches_implemented_tables(self):
        import sqlite3
        schema_path = os.path.join(os.path.dirname(__file__), "..",
                                   "db", "schema.sql")
        with open(schema_path, encoding="utf-8") as fh:
            sql = fh.read()
        conn = sqlite3.connect(":memory:")
        conn.executescript(sql)
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"cases", "drafts", "agent_traces",
                         "escalation_events"} <= tables)
        # Draft-pack tables are planned only, not implemented.
        self.assertNotIn("eval_runs", tables)


if __name__ == "__main__":
    unittest.main(verbosity=2)
