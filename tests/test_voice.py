"""Voice transcription: mocked Groq success/failure/no-key paths."""
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.voice import transcribe_audio  # noqa: E402


class _FakeTranscriptions:
    captured = {}
    should_fail = False
    text = "K-Electric ne ghalat bill bheja hai."

    def create(self, **kwargs):
        _FakeTranscriptions.captured = kwargs
        if _FakeTranscriptions.should_fail:
            raise RuntimeError("network unavailable")
        return types.SimpleNamespace(text=_FakeTranscriptions.text)


class _FakeGroq:
    def __init__(self, **kwargs):
        self.audio = types.SimpleNamespace(
            transcriptions=_FakeTranscriptions())


def _fake_groq_module():
    fake = types.ModuleType("groq")
    fake.Groq = _FakeGroq
    return fake


class TestVoiceTranscription(unittest.TestCase):
    def setUp(self):
        _FakeTranscriptions.captured = {}
        _FakeTranscriptions.should_fail = False
        _FakeTranscriptions.text = "K-Electric ne ghalat bill bheja hai."

    def test_success_uses_whisper_and_urdu_hint(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key-not-real"}), \
                mock.patch.dict(sys.modules, {"groq": _fake_groq_module()}):
            result = transcribe_audio(b"fake-audio", "recording.wav", "roman")
        self.assertEqual(result["error"], None)
        self.assertEqual(result["text"], "K-Electric ne ghalat bill bheja hai.")
        captured = _FakeTranscriptions.captured
        self.assertEqual(captured["model"], "whisper-large-v3")
        self.assertEqual(captured["language"], "ur")
        self.assertEqual(captured["file"], ("complaint.wav", b"fake-audio"))

    def test_english_language_hint(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key-not-real"}), \
                mock.patch.dict(sys.modules, {"groq": _fake_groq_module()}):
            transcribe_audio(b"fake-audio", "voice.mp3", "en")
        self.assertEqual(_FakeTranscriptions.captured["language"], "en")

    def test_no_key_does_not_fake_transcript(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = transcribe_audio(b"fake-audio", "voice.ogg", "ur")
        self.assertIsNone(result["text"])
        self.assertEqual(result["error"], "no_key")

    def test_api_failure_is_friendly_error_code(self):
        _FakeTranscriptions.should_fail = True
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key-not-real"}), \
                mock.patch.dict(sys.modules, {"groq": _fake_groq_module()}):
            result = transcribe_audio(b"fake-audio", "voice.webm", "roman")
        self.assertIsNone(result["text"])
        self.assertEqual(result["error"], "api_error")

    def test_empty_and_unsupported_audio_rejected(self):
        self.assertEqual(
            transcribe_audio(b"", "voice.wav")["error"], "empty_audio")
        self.assertEqual(
            transcribe_audio(b"fake", "voice.txt")["error"],
            "unsupported_format")


if __name__ == "__main__":
    unittest.main()
