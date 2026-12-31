
import sqlite3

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


def test_manager_cannot_access_unrelated_employee_records():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY,
            name TEXT,
            manager_id INTEGER
        );

        INSERT INTO employees VALUES
            (42, 'Manager', NULL),
            (43, 'Direct Report', 42),
            (44, 'Other Manager', NULL),
            (45, 'Unrelated Employee', 44);
    """)

    sql, params = enforce_manager_scope(
        "SELECT e.id, e.name FROM employees e ORDER BY e.id",
        42,
    )

    rows = connection.execute(sql, params).fetchall()
    employee_ids = [row["id"] for row in rows]

    assert employee_ids == [42, 43]
    assert 44 not in employee_ids
    assert 45 not in employee_ids

    connection.close()


def test_manager_project_query_excludes_unrelated_projects():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY,
            name TEXT,
            manager_id INTEGER
        );

        CREATE TABLE employee_projects (
            id INTEGER PRIMARY KEY,
            employee_id INTEGER,
            project_id INTEGER
        );

        INSERT INTO employees VALUES
            (42, 'Manager', NULL),
            (43, 'Direct Report', 42),
            (44, 'Other Manager', NULL),
            (45, 'Unrelated Employee', 44);

        INSERT INTO employee_projects VALUES
            (1, 42, 100),
            (2, 43, 101),
            (3, 45, 102);
    """)

    sql, params = enforce_manager_scope(
        "SELECT ep.employee_id, ep.project_id "
        "FROM employee_projects ep ORDER BY ep.project_id",
        42,
    )

    rows = connection.execute(sql, params).fetchall()

    assert [(row["employee_id"], row["project_id"]) for row in rows] == [
        (42, 100),
        (43, 101),
    ]

    connection.close()
