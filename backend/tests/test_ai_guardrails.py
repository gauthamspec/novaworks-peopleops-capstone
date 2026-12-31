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
    
def test_negative_limit_is_capped():
    assert "LIMIT 100" in validate_select(
        "SELECT id FROM employees LIMIT -1"
    )


def test_parameterized_limit_is_capped():
    assert "LIMIT 100" in validate_select(
        "SELECT id FROM employees LIMIT :row_limit"
    )


def test_cte_with_unknown_table_is_rejected():
    with pytest.raises(ValueError):
        validate_select(
            "WITH data AS (SELECT * FROM payroll) SELECT * FROM data"
        )


def test_nested_restricted_column_is_rejected():
    with pytest.raises(ValueError):
        validate_select(
            "SELECT id FROM employees WHERE id IN "
            "(SELECT employee_id FROM leave_requests "
            "WHERE reason = (SELECT bank_account_number FROM employees))"
        )


def test_table_valued_function_is_rejected():
    with pytest.raises(ValueError):
        validate_select(
            "SELECT * FROM json_each('[1,2,3]')"
        )


def test_union_query_is_rejected():
    with pytest.raises(ValueError):
        validate_select(
            "SELECT id FROM employees UNION SELECT id FROM projects"
        )

def test_database_qualified_table_is_rejected():
    with pytest.raises(ValueError):
        validate_select("SELECT * FROM main.employees")


def test_excessive_offset_is_rejected():
    with pytest.raises(ValueError):
        validate_select(
            "SELECT id FROM employees LIMIT 10 OFFSET 1000000"
        )


def test_comma_separated_tables_are_validated():
    with pytest.raises(ValueError):
        validate_select(
            "SELECT * FROM employees, payroll"
        )