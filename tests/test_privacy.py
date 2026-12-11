"""PII masking tests (from upgrade pack, adapted to unittest)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.privacy import luhn_valid, mask_pii, unmask  # noqa: E402


class TestPrivacy(unittest.TestCase):
    def test_dashed_cnic_masked_and_restored(self):
        r = mask_pii("Mera CNIC 42101-1234567-1 hai")
        assert "42101-1234567-1" not in r.text
        assert "[[CNIC_1]]" in r.text
        restored, missing = unmask(r.text, r.mapping)
        assert restored == "Mera CNIC 42101-1234567-1 hai"
        assert missing == []


    def test_bare_13_digit_treated_as_cnic(self):
        r = mask_pii("cnic 4210112345671 likha hai")
        assert r.counts.get("CNIC") == 1


    def test_phone_formats(self):
        for number in ["0300-1234567", "03001234567", "+92 300 1234567", "+923001234567"]:
            r = mask_pii(f"call {number} please")
            assert number not in r.text, number
            assert r.counts.get("PHONE") == 1, number


    def test_card_requires_valid_luhn(self):
        assert luhn_valid("4111 1111 1111 1111")
        assert not luhn_valid("4111 1111 1111 1112")
        assert mask_pii("card 4111 1111 1111 1111 hai").counts.get("CARD") == 1
        # galat checksum wala 16-digit number card nahi samjha jata
        assert "CARD" not in mask_pii("ref 4111 1111 1111 1112 hai").counts


    def test_iban_and_email(self):
        r = mask_pii("IBAN PK36SCBL0000001123456702 aur mail ali@example.com")
        assert r.counts.get("IBAN") == 1
        assert r.counts.get("EMAIL") == 1


    def test_secrets_removed_permanently(self):
        r = mask_pii("OTP 123456 aur pin hai 4321 kisi ko diya")
        assert "123456" not in r.text and "4321" not in r.text
        assert r.removed_secrets == 2
        assert r.mapping == {}  # secrets wapas nahi aate


    def test_same_value_same_placeholder(self):
        r = mask_pii("0300-1234567 aur dobara 0300-1234567")
        assert r.text.count("[[PHONE_1]]") == 2
        assert r.counts["PHONE"] == 1


    def test_normal_complaint_numbers_not_masked(self):
        text = "Meter reading 412 units hai, bill Rs 1,150 ka aya, complaint number 4521"
        r = mask_pii(text)
        assert r.text == text
        assert r.total_masked == 0


    def test_missing_tokens_reported(self):
        r = mask_pii("phone 0300-1234567")
        _, missing = unmask("LLM ne placeholder drop kar diya", r.mapping)
        assert missing == ["[[PHONE_1]]"]


if __name__ == "__main__":
    unittest.main()
