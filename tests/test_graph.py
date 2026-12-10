"""Graph path tests: in-scope, clarification, out-of-scope, critic loop."""
import os
import sys
import unittest
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("GROQ_API_KEY", None)  # tests always run in template mode

from langgraph.types import Command  # noqa: E402

from core import nodes  # noqa: E402
from core.graph import _after_critic, build_graph  # noqa: E402
from core.state import initial_state  # noqa: E402


def run(text, answers=None):
    graph = build_graph()
    config = {"configurable": {"thread_id": uuid.uuid4().hex}}
    result = graph.invoke(initial_state(text), config)
    for answer in answers or []:
        if result.get("__interrupt__"):
            result = graph.invoke(Command(resume=answer), config)
    return result


class TestGraphPaths(unittest.TestCase):
    def test_in_scope_complete_electricity_escalates(self):
        result = run("K-Electric ne 2 mahine se ghalat bill bheja hai, "
                     "amount Rs 28500 hai. Helpline par call ki thi lekin "
                     "jawab nahi mila.")
        self.assertTrue(result["in_scope"])
        self.assertEqual(result["category"], "electricity")
        self.assertEqual(result["escalation_level"], 2)  # prior attempt, no reply
        self.assertIn("NEPRA", result["authority"]["name"])
        self.assertTrue(result["critic_passed"])
        self.assertIn("28500", result["draft"])
        self.assertTrue(result["action_plan"])
        self.assertTrue(result["evidence_checklist"])
        node_names = [e["node"] for e in result["trace"]]
        for expected in ["Safety Router", "Intake", "Triage", "Drafter",
                         "Critic", "Action Planner"]:
            self.assertIn(expected, node_names)

    def test_missing_info_clarification_loop(self):
        graph = build_graph()
        config = {"configurable": {"thread_id": uuid.uuid4().hex}}
        result = graph.invoke(
            initial_state("Mera internet bohat slow hai aur bar bar band ho jata hai"),
            config)
        self.assertIn("__interrupt__", result)  # graph paused for the user
        result = graph.invoke(
            Command(resume="PTCL hai, pichle mahine se masla hai, "
                           "abhi tak complaint nahi ki, pehli dafa hai"),
            config)
        self.assertEqual(result["category"], "telecom")
        self.assertEqual(result["facts"].get("company"), "PTCL")
        self.assertEqual(result["escalation_level"], 1)
        self.assertGreaterEqual(result["clarification_rounds"], 1)
        self.assertTrue(result["draft"])

    def test_clarification_loop_limit(self):
        # User keeps answering without giving the needed info: loop must stop.
        result = run("Bank se paisay kat gaye hain bina wajah ke",
                     answers=["maloom nahi", "pata nahi", "kuch nahi"])
        self.assertLessEqual(result["clarification_rounds"],
                             nodes.MAX_CLARIFICATION_ROUNDS)
        self.assertTrue(result["draft"])  # still completes

    def test_out_of_scope_referred(self):
        result = run("Mere plot par kisi ne qabza kar liya hai, zameen ka "
                     "masla hai, court case karna hai")
        self.assertFalse(result["in_scope"])
        self.assertTrue(result["refer_out_reason"])
        self.assertFalse(result.get("draft"))

    def test_threat_language_referred(self):
        result = run("Bank ne paisay rok liye hain, main unhein dekh lunga")
        self.assertFalse(result["in_scope"])

    def test_critic_catches_invented_amount(self):
        state = initial_state("HBL se Rs 5000 kat gaye kal, pehli baar hai")
        state.update({"category": "banking",
                      "facts": {"company": "HBL", "amount_pkr": "5000",
                                "issue_summary": "deduction"},
                      "draft": "Subject: complaint\nHBL ne Rs 99999 kat liye. "
                               "I request a refund."})
        out = nodes.critic(state)
        self.assertFalse(out["critic_passed"])
        self.assertTrue(any("facts mein nahi" in i for i in out["critic_issues"]))

    def test_critic_loop_limit_routing(self):
        state = initial_state("x")
        state.update({"critic_passed": False, "revision_count": 1})
        self.assertEqual(_after_critic(state), "drafter")
        state.update({"revision_count": nodes.MAX_REVISIONS})
        self.assertEqual(_after_critic(state), "action_planner")
        state.update({"critic_passed": True, "revision_count": 0})
        self.assertEqual(_after_critic(state), "action_planner")

    def test_banking_first_forum_and_45_day_note(self):
        result = run("Meezan Bank account se kal Rs 8000 kat gaye, "
                     "pehli baar complaint kar raha hun")
        self.assertEqual(result["category"], "banking")
        self.assertEqual(result["escalation_level"], 1)
        plan_text = " ".join(s["action"] for s in result["action_plan"])
        self.assertIn("45 din", plan_text)  # official Sunwai wording only


if __name__ == "__main__":
    unittest.main(verbosity=2)
