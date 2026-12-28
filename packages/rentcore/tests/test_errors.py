"""Tests for rentcore.errors."""

from rentcore.errors import RuleViolation


def test_rule_violation_is_value_error():
    assert issubclass(RuleViolation, ValueError)


def test_rule_violation_stores_code_and_params():
    error = RuleViolation("new_reading_lower", previous="1200", new="1190")
    assert error.code == "new_reading_lower"
    assert error.params == {"previous": "1200", "new": "1190"}


def test_rule_violation_params_empty_by_default():
    error = RuleViolation("negative_balance")
    assert error.params == {}


def test_rule_violation_str_contains_code():
    error = RuleViolation("negative_balance")
    assert "negative_balance" in str(error)
