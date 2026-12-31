import pytest

from app.services.ai.manager_scope import enforce_manager_scope


def test_manager_scope_filters_employees():
    sql, params = enforce_manager_scope(
        "SELECT e.id, e.name FROM employees e",
        42,
    )
    assert "manager_id = :user_id" in sql
    assert "id = :user_id" in sql
    assert params == {"user_id": 42}


def test_manager_scope_filters_employee_projects():
    sql, params = enforce_manager_scope(
        "SELECT ep.project_id FROM employee_projects ep",
        42,
    )
    assert "employee_id IN" in sql
    assert "manager_id = :user_id" in sql
    assert params["user_id"] == 42


def test_manager_scope_filters_joined_tables():
    sql, params = enforce_manager_scope(
        "SELECT e.name, ep.project_id FROM employees e "
        "JOIN employee_projects ep ON ep.employee_id = e.id",
        42,
    )
    assert sql.count("manager_id = :user_id") >= 2
    assert "JOIN" in sql
    assert params["user_id"] == 42


def test_manager_scope_rejects_non_select():
    with pytest.raises(ValueError):
        enforce_manager_scope("DELETE FROM employees", 42)


def test_manager_scope_rejects_multiple_statements():
    with pytest.raises(ValueError):
        enforce_manager_scope(
            "SELECT id FROM employees; SELECT id FROM projects",
            42,
        )
