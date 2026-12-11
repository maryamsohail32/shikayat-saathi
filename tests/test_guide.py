import unittest

from core.guide import QUICK_REPLIES, WELCOME, answer_guide


class GuideTests(unittest.TestCase):
    def test_welcome_and_quick_replies(self):
        self.assertIn("Saathi Guide", WELCOME)
        self.assertGreaterEqual(len(QUICK_REPLIES), 6)
        for question in QUICK_REPLIES:
            self.assertTrue(answer_guide(question).strip())

    def test_start_and_category(self):
        self.assertIn("Shikayat tayyar karo", answer_guide("Start kaise karun?"))
        answer = answer_guide("Meri category konsi hai?")
        for label in ["Bijli", "Gas", "Telecom", "Banking", "Online Shopping"]:
            self.assertIn(label, answer)

    def test_levels_privacy_and_llm(self):
        levels = answer_guide("3 escalation levels kya hain?")
        self.assertIn("Level 1", levels)
        self.assertIn("Level 3", levels)
        self.assertIn("OTP", answer_guide("Privacy safe hai?"))
        self.assertIn("Fallback template mode", answer_guide("LLM mode kya hai?"))

    def test_download_no_reply_demo(self):
        self.assertIn("WhatsApp", answer_guide("Letter download/share kaise karun?"))
        self.assertIn("escalate", answer_guide("Reply na aye to kya karun?").lower())
        self.assertIn("Live Agent Pipeline", answer_guide("Demo tips do"))

    def test_fallback_and_empty(self):
        self.assertIn("madad", answer_guide("quantum physics samjhao"))
        self.assertIn("Sawal likhein", answer_guide(""))

    def test_no_invented_authority_contacts(self):
        combined = " ".join(answer_guide(q) for q in QUICK_REPLIES)
        self.assertNotIn("1199", combined)
        self.assertNotIn("@", combined)


if __name__ == "__main__":
    unittest.main()


class LocalizedGuideTests(unittest.TestCase):
    def test_english_guide(self):
        from core.guide import answer_guide_localized, quick_replies_for, welcome_for
        self.assertIn("Saathi Guide", welcome_for("en"))
        self.assertIn("Prepare my complaint", answer_guide_localized("How do I start?", "en"))
        self.assertEqual(len(quick_replies_for("en")), 6)

    def test_urdu_guide(self):
        from core.guide import answer_guide_localized, quick_replies_for, welcome_for
        self.assertIn("ساتھی گائیڈ", welcome_for("ur"))
        self.assertIn("لیول 1", answer_guide_localized("تین اسکیلیشن لیول کیا ہیں؟", "ur"))
        self.assertEqual(len(quick_replies_for("ur")), 6)


class NaturalGuideTests(unittest.TestCase):
    def test_how_to_run_app(self):
        from core.guide import answer_guide_smart
        for q in ["how to run this app", "How do I run this app?",
                  "app kaise run karun", "streamlit run kaise karun"]:
            answer = answer_guide_smart(q, "en")
            self.assertIn("streamlit run app.py", answer)
            self.assertNotIn("not in list", answer.lower())
            self.assertNotIn("guide list", answer.lower())

    def test_operational_questions(self):
        from core.guide import answer_guide_smart
        self.assertIn("GROQ_API_KEY", answer_guide_smart("api key kahan lagau", "roman"))
        self.assertIn("8502", answer_guide_smart("port 8501 par purani app khul rahi hai", "roman"))
        self.assertIn("Pull origin", answer_guide_smart("github se latest version kaise lun", "roman"))
        self.assertIn("pip install", answer_guide_smart("requirements install kaise karun", "roman"))
        self.assertIn("module", answer_guide_smart("no module named langgraph error aa raha hai", "roman").lower())

    def test_fallback_never_says_not_in_list(self):
        from core.guide import answer_guide_smart
        answer = answer_guide_smart("quantum physics samjhao", "roman")
        self.assertNotIn("list mein exact nahi", answer)
        self.assertIn("madad", answer)

    def test_llm_guide_masked_and_constrained(self):
        import os
        from unittest.mock import MagicMock, patch
        os.environ["GROQ_API_KEY"] = "test-key-not-real"
        try:
            fake = MagicMock()
            fake.chat.completions.create.return_value.choices[0].message.content = (
                "Bilkul, pehle category choose karein phir Shikayat tayyar karo dabayein.")
            with patch("groq.Groq", return_value=fake):
                from core.guide import answer_guide_smart
                answer = answer_guide_smart(
                    "mera phone 03001234567 hai, pehla qadam kya ho sakta hai zara tafseel se", "roman")
            self.assertIn("category", answer)
            sent = fake.chat.completions.create.call_args.kwargs["messages"]
            self.assertNotIn("03001234567", sent[1]["content"])
            self.assertIn("Never invent", sent[0]["content"])
        finally:
            os.environ.pop("GROQ_API_KEY", None)
