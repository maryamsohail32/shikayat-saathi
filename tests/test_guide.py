import unittest

from core.guide import QUICK_REPLIES, WELCOME, answer_guide


class GuideTests(unittest.TestCase):
    def test_welcome_and_quick_replies(self):
        self.assertIn("Saathi Guide", WELCOME)
        self.assertGreaterEqual(len(QUICK_REPLIES), 8)
        for question in QUICK_REPLIES:
            self.assertTrue(answer_guide(question).strip())

    def test_start_and_category(self):
        self.assertIn("Agents chalao", answer_guide("Start kaise karun?"))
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
        self.assertIn("quick sawal", answer_guide("quantum physics samjhao"))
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
        self.assertIn("Run agents", answer_guide_localized("How do I start?", "en"))
        self.assertEqual(len(quick_replies_for("en")), 8)

    def test_urdu_guide(self):
        from core.guide import answer_guide_localized, quick_replies_for, welcome_for
        self.assertIn("ساتھی گائیڈ", welcome_for("ur"))
        self.assertIn("لیول 1", answer_guide_localized("تین اسکیلیشن لیول کیا ہیں؟", "ur"))
        self.assertEqual(len(quick_replies_for("ur")), 8)
