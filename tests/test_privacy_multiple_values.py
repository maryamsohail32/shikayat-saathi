"""Multiple distinct values of the same type must stay distinguishable.

A complaint often names two phone numbers or two emails (consumer and
company). Masking must give each distinct value its own placeholder so the
unmasked letter puts the right value back in the right place, while a
repeated value keeps one placeholder.
"""

from core.privacy import mask_pii, unmask


def test_two_phones_get_distinct_placeholders():
    result = mask_pii("Mera number 0300-1234567 hai, company ka 0321-7654321 hai.")
    assert "0300-1234567" not in result.text
    assert "0321-7654321" not in result.text
    assert result.counts["PHONE"] == 2
    restored, missing = unmask(result.text, result.mapping)
    assert missing == []
    assert "0300-1234567" in restored
    assert "0321-7654321" in restored


def test_two_emails_get_distinct_placeholders():
    result = mask_pii("Email a@example.com ya b@example.org par bhejein.")
    assert result.counts["EMAIL"] == 2
    assert len(result.mapping) == 2
    restored, missing = unmask(result.text, result.mapping)
    assert missing == []
    assert "a@example.com" in restored
    assert "b@example.org" in restored


def test_repeated_value_reuses_one_placeholder():
    result = mask_pii("0300-1234567 par call karein, dobara 0300-1234567 hi hai.")
    assert result.counts["PHONE"] == 1
    assert result.text.count("[[PHONE_1]]") == 2


def test_unmask_reports_placeholder_missing_from_output():
    result = mask_pii("Number 0300-1234567 hai.")
    restored, missing = unmask("Letter without the placeholder.", result.mapping)
    assert restored == "Letter without the placeholder."
    assert missing == ["[[PHONE_1]]"]


def test_empty_text_masks_to_empty():
    result = mask_pii("")
    assert result.text == ""
    assert result.mapping == {}
    assert result.total_masked == 0


def test_secret_and_phone_are_both_counted():
    result = mask_pii("OTP 123456 hai aur number 0300-1234567 hai.")
    assert "123456" not in result.text
    assert result.removed_secrets == 1
    assert result.total_masked == 2
