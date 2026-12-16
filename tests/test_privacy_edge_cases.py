"""Edge-case tests for privacy masking.

All identifiers below are synthetic. Never add a real CNIC, phone
number, or email address to this file.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.privacy import mask_pii, unmask  # noqa: E402


class PrivacyEdgeCaseTests(unittest.TestCase):
    def test_empty_text_masks_nothing(self):
        result = mask_pii("")
        self.assertEqual(result.text, "")
        self.assertEqual(result.total_masked, 0)
        self.assertEqual(result.mapping, {})

    def test_text_without_pii_is_unchanged(self):
        text = "The parcel arrived two days late and the box was damaged."
        result = mask_pii(text)
        self.assertEqual(result.text, text)
        self.assertEqual(result.total_masked, 0)
        self.assertTrue(all(count == 0 for count in result.counts.values()))

    def test_repeated_phone_gets_distinct_placeholders(self):
        text = "Call 0321-7654321 or 0321-7654321 again."
        result = mask_pii(text)
        self.assertNotIn("0321-7654321", result.text)
        self.assertIn("[PHONE_1]", result.text)
        self.assertIn("[PHONE_2]", result.text)
        self.assertEqual(result.counts["PHONE"], 2)
        self.assertEqual(unmask(result.text, result.mapping), text)

    def test_mixed_identifiers_are_each_counted(self):
        text = (
            "CNIC 35202-1234567-1, phone 0321-7654321, "
            "email user@example.com."
        )
        result = mask_pii(text)
        self.assertEqual(result.counts["CNIC"], 1)
        self.assertEqual(result.counts["PHONE"], 1)
        self.assertEqual(result.counts["EMAIL"], 1)
        self.assertEqual(result.total_masked, 3)
        self.assertEqual(unmask(result.text, result.mapping), text)

    def test_surrounding_text_is_preserved(self):
        result = mask_pii("Refund for order 42; contact user@example.com today.")
        self.assertTrue(result.text.startswith("Refund for order 42; contact "))
        self.assertTrue(result.text.endswith(" today."))

    def test_unmask_leaves_unknown_placeholders_unchanged(self):
        self.assertEqual(unmask("Hello [PHONE_9]", {}), "Hello [PHONE_9]")


if __name__ == "__main__":
    unittest.main()
