import pytest
from app.services.ai.sql_guardrails import validate_select


def test_select_is_allowed_and_limited():
    assert validate_select("SELECT id, name FROM employees").endswith("LIMIT 100")


def test_unsafe_statement_is_rejected():
    with pytest.raises(ValueError):
        validate_select("DELETE FROM employees")


def test_unknown_table_is_rejected():
    with pytest.raises(ValueError):
        validate_select("SELECT * FROM payroll LIMIT 10")


def test_restricted_column_is_rejected():
    with pytest.raises(ValueError):
        validate_select("SELECT bank_account_number FROM employees LIMIT 10")


def test_multiple_statements_are_rejected():
    with pytest.raises(ValueError):
        validate_select("SELECT id FROM employees LIMIT 10; SELECT id FROM projects LIMIT 10")


def test_limit_is_capped():
    assert "LIMIT 100" in validate_select("SELECT id FROM employees LIMIT 500")
