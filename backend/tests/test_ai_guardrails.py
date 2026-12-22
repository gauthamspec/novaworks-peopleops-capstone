import pytest
from app.services.ai.sql_guardrails import validate_select
from app.services.ai.embeddings import embed_text, cosine

def test_select_is_limited():
    assert "LIMIT 100" in validate_select("SELECT id, name FROM employees")

@pytest.mark.parametrize("sql", [
    "DROP TABLE employees", "SELECT * FROM employees; DELETE FROM employees",
    "SELECT bank_account_number FROM employees", "SELECT * FROM payroll_records",
    "SELECT * FROM employees -- bypass",
])
def test_unsafe_sql_is_blocked(sql):
    with pytest.raises(ValueError):
        validate_select(sql)

def test_embeddings_are_deterministic():
    a, b = embed_text("leave policy sick leave"), embed_text("leave policy sick leave")
    assert a == b and cosine(a, b) == pytest.approx(1.0)

def test_trailing_semicolon_is_normalized():
    assert validate_select("SELECT id FROM employees;") == "SELECT id FROM employees LIMIT 100"
