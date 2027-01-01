from rentcore.messages import MESSAGES, get_message


def test_error_messages_have_english_and_nepali():
    assert all(set(value) >= {"en", "ne"} for value in MESSAGES.values())


def test_missing_code_falls_back_to_code():
    assert get_message("NOT_A_REAL_CODE") == "NOT_A_REAL_CODE"


def test_placeholders_format():
    assert "{retry_after_seconds}" not in get_message("RATE_LIMITED", "en", {"retry_after_seconds": 30})
    assert "30" in get_message("RATE_LIMITED", "en", {"retry_after_seconds": 30})
