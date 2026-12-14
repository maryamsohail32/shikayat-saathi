"""Final Capstone tests: Supervisor routing, FastAPI, checkpointer memory."""
import unittest

from fastapi.testclient import TestClient

from api.main import app
from core.service import run_chat, thread_state
from core.supervisor import (NODE_TO_SUB_AGENT, SUB_AGENTS, annotate_trace,
                             supervisor_plan)

COMPLETE = ("K-Electric ne 2 mahine se ghalat bill bheja hai, 8500 rupay "
            "extra aye hain, pehle helpline par call ki thi lekin masla "
            "hal nahi hua")


class SupervisorRoutingTests(unittest.TestCase):
    def test_at_least_two_specialized_sub_agents_with_tools(self):
        self.assertGreaterEqual(len(SUB_AGENTS), 2)
        for agent in SUB_AGENTS:
            self.assertTrue(agent["role"])
            self.assertTrue(agent["nodes"])
            self.assertTrue(agent["tools"])
        tool_sets = [tuple(a["tools"]) for a in SUB_AGENTS]
        self.assertEqual(len(set(tool_sets)), len(tool_sets))

    def test_every_worker_node_belongs_to_a_sub_agent(self):
        for node in ["safety_router", "intake", "triage", "clarifier",
                     "authority_router", "drafter", "critic",
                     "action_planner"]:
            self.assertIn(node, NODE_TO_SUB_AGENT)

    def test_supervisor_plan_routes_all_sub_agents(self):
        plan = supervisor_plan(COMPLETE)
        self.assertEqual(plan["category_hint"], "electricity")
        self.assertEqual(plan["route"],
                         ["intake_triage", "authority_source",
                          "drafting_critic", "action_planning"])

    def test_full_run_trace_shows_supervisor_and_sub_agents(self):
        result = run_chat(COMPLETE)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["trace"][0]["node"], "Supervisor")
        self.assertEqual(result["sub_agents_visited"],
                         ["intake_triage", "authority_source",
                          "drafting_critic", "action_planning"])
        for entry in result["trace"]:
            self.assertTrue(entry["sub_agent"])
            self.assertTrue(entry["tool"])


class CheckpointerMemoryTests(unittest.TestCase):
    def test_clarification_resumes_same_thread(self):
        first = run_chat("bijli ka bill ghalat aya hai")
        self.assertEqual(first["status"], "needs_clarification")
        self.assertTrue(first["pending_question"])
        second = run_chat(
            "K-Electric hai, pichle mahine se hai, pehle call ki thi "
            "masla hal nahi hua", thread_id=first["thread_id"])
        self.assertEqual(second["status"], "completed")
        self.assertEqual(second["category"], "electricity")
        # Memory: the checkpointed thread kept the original complaint.
        saved = thread_state(first["thread_id"])
        self.assertIsNotNone(saved)
        self.assertEqual(saved["status"], "completed")

    def test_unknown_thread_is_none(self):
        self.assertIsNone(thread_state("no-such-thread"))


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        body = self.client.get("/health").json()
        self.assertEqual(body["status"], "ok")

    def test_agents_lists_supervisor_and_sub_agents(self):
        body = self.client.get("/agents").json()
        self.assertIn("Supervisor", body["supervisor"])
        self.assertGreaterEqual(len(body["sub_agents"]), 2)
        self.assertIn("MemorySaver", body["checkpointer"])

    def test_chat_completed_with_routing(self):
        response = self.client.post("/chat", json={"message": COMPLETE})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertTrue(body["thread_id"])
        self.assertEqual(body["supervisor_route"][0], "intake_triage")
        self.assertTrue(body["draft"])

    def test_validation_rejects_short_message_and_bad_tone(self):
        self.assertEqual(
            self.client.post("/chat", json={"message": "x"}).status_code,
            422)
        self.assertEqual(
            self.client.post("/chat", json={"message": COMPLETE,
                                            "tone": "angry"}).status_code,
            422)

    def test_thread_endpoint_and_404(self):
        body = self.client.post("/chat",
                                json={"message": COMPLETE}).json()
        fetched = self.client.get(f"/threads/{body['thread_id']}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["status"], "completed")
        self.assertEqual(self.client.get("/threads/nope").status_code, 404)

    def test_annotate_trace_adds_sub_agent_and_tool(self):
        annotated = annotate_trace([{"node": "Drafter", "decision": "x"}])
        self.assertEqual(annotated[0]["sub_agent"], "drafting_critic")
        self.assertTrue(annotated[0]["tool"])


if __name__ == "__main__":
    unittest.main()
