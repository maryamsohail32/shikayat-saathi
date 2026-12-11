"""LLM polish must mask PII before the API call and never store mapping."""
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.llm import polish_letter_detailed  # noqa: E402


class _FakeMessage:
    content = ("Subject: Formal complaint regarding electricity service issue\n\n"
               "Respected Sir/Madam, my CNIC is [[CNIC_1]] and phone "
               "[[PHONE_1]]. Please correct the bill and reply in writing. "
               "Thank you for your time and attention to this matter.")


class _FakeChoice:
    message = _FakeMessage()


class _FakeCompletions:
    captured = {}

    def create(self, **kwargs):
        _FakeCompletions.captured = kwargs
        return types.SimpleNamespace(choices=[_FakeChoice()])


class _FakeGroq:
    def __init__(self, **kwargs):
        self.chat = types.SimpleNamespace(completions=_FakeCompletions())


class TestLlmPrivacy(unittest.TestCase):
    def test_llm_polish_masks_pii_before_api(self):
        fake = types.ModuleType("groq")
        fake.Groq = _FakeGroq
        letter = ("Subject: complaint. Mera CNIC 42101-1234567-1 hai, phone "
                  "0300-1234567, OTP 123456. Bill ghalat hai, please theek "
                  "karein. Thank you for your time and attention please.")
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key-not-real"}), \
                mock.patch.dict(sys.modules, {"groq": fake}):
            result = polish_letter_detailed(letter, {"company": "K-Electric"})
        sent = _FakeCompletions.captured["messages"][0]["content"]
        self.assertNotIn("42101-1234567-1", sent)
        self.assertNotIn("0300-1234567", sent)
        self.assertNotIn("123456", sent)  # OTP removed permanently
        self.assertIn("[[CNIC_1]]", sent)
        self.assertIn("[[PHONE_1]]", sent)
        self.assertGreaterEqual(result["masked_count"], 3)
        self.assertIn("42101-1234567-1", result["text"])  # unmasked locally
        self.assertEqual(result["missing_tokens"], [])

    def test_no_key_falls_back_honestly(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = polish_letter_detailed("letter " * 30, {})
        self.assertIsNone(result["text"])
        self.assertEqual(result["error"], "no_key")


if __name__ == "__main__":
    unittest.main()
