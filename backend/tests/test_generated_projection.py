import pytest
from app.services.ai.sql_guardrails import validate_generated_projection

@pytest.mark.parametrize('sql', ['SELECT * FROM employees', 'SELECT e.* FROM employees e', 'SELECT id FROM employees WHERE id IN (SELECT * FROM employees)', 'WITH employees AS (SELECT id FROM projects) SELECT id FROM employees'])
def test_reject(sql):
    with pytest.raises(ValueError):
        validate_generated_projection(sql)

@pytest.mark.parametrize('sql', ['SELECT COUNT(*) FROM employees', 'SELECT id, name FROM employees'])
def test_allow(sql):
    validate_generated_projection(sql)
