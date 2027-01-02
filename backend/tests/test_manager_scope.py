
import sqlite3

import pytest

from app.services.ai.manager_scope import enforce_manager_scope


def test_manager_employee_scope_is_applied():
    sql, params = enforce_manager_scope(
        "SELECT e.id, e.name FROM employees e",
        42,
    )
    assert "FROM employees" in sql
    assert "manager_id = :user_id" in sql
    assert params == {"user_id": 42}


def test_manager_assignment_scope_is_applied():
    sql, params = enforce_manager_scope(
        "SELECT ep.project_id FROM employee_projects ep",
        42,
    )
    assert "FROM employee_projects" in sql
    assert "employee_id IN" in sql
    assert params["user_id"] == 42


def test_manager_can_join_employees_and_projects():
    sql, params = enforce_manager_scope(
        "SELECT e.name, ep.project_id FROM employees e "
        "JOIN employee_projects ep ON ep.employee_id = e.id",
        42,
    )
    assert "FROM employee_projects" in sql
    assert sql.count("manager_id = :user_id") == 2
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


def test_manager_cannot_access_outside_employees_in_database():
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
    connection.close()


def test_manager_cannot_access_outside_assignments_in_database():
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

@pytest.mark.parametrize(
    "table",
    ["employee_skills", "job_history", "leave_balances"],
)
def test_manager_scope_restricts_team_scoped_tables(table):
    sql, params = enforce_manager_scope(
        f"SELECT * FROM {table}",
        42,
    )

    assert "employee_id IN" in sql
    assert "manager_id = :user_id" in sql
    assert params["user_id"] == 42


def test_manager_tickets_include_the_team_and_tickets_assigned_to_them():
    with sqlite3.connect(":memory:") as connection:
        connection.executescript("""
            CREATE TABLE employees (id INTEGER, manager_id INTEGER);
            INSERT INTO employees VALUES (42, NULL), (43, 42), (44, NULL);
            CREATE TABLE tickets (id INTEGER, employee_id INTEGER, assignee_id INTEGER);
            INSERT INTO tickets VALUES (1, 43, NULL), (2, 44, 42), (3, 44, NULL);
        """)
        sql, params = enforce_manager_scope("SELECT t.id FROM tickets t ORDER BY t.id", 42)
        assert connection.execute(sql, params).fetchall() == [(1,), (2,)]


def test_manager_scope_allows_all_pending_leave_requests():
    sql, params = enforce_manager_scope(
        "SELECT * FROM leave_requests",
        42,
    )

    assert "status = 'PENDING'" in sql
    assert "employee_id IN" in sql
    assert "manager_id = :user_id" in sql
    assert params["user_id"] == 42


def test_manager_database_isolation_for_team_tables():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY,
            manager_id INTEGER
        );

        CREATE TABLE job_history (
            id INTEGER PRIMARY KEY,
            employee_id INTEGER,
            designation TEXT
        );

        INSERT INTO employees VALUES
            (42, NULL),
            (43, 42),
            (44, NULL),
            (45, 44);

        INSERT INTO job_history VALUES
            (1, 42, 'Manager'),
            (2, 43, 'Developer'),
            (3, 45, 'Architect');
    """)

    sql, params = enforce_manager_scope(
        "SELECT employee_id, designation "
        "FROM job_history ORDER BY employee_id",
        42,
    )

    rows = connection.execute(sql, params).fetchall()

    assert [row["employee_id"] for row in rows] == [42, 43]

    connection.close()


def test_manager_leave_requests_include_all_pending_but_limit_history():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY,
            manager_id INTEGER
        );

        CREATE TABLE leave_requests (
            id INTEGER PRIMARY KEY,
            employee_id INTEGER,
            status TEXT
        );

        INSERT INTO employees VALUES
            (42, NULL),
            (43, 42),
            (44, NULL),
            (45, 44);

        INSERT INTO leave_requests VALUES
            (1, 42, 'APPROVED'),
            (2, 43, 'REJECTED'),
            (3, 45, 'PENDING'),
            (4, 45, 'APPROVED');
    """)

    sql, params = enforce_manager_scope(
        "SELECT employee_id, status FROM leave_requests "
        "ORDER BY employee_id, id",
        42,
    )

    rows = connection.execute(sql, params).fetchall()

    assert [(row["employee_id"], row["status"]) for row in rows] == [
        (42, "APPROVED"),
        (43, "REJECTED"),
        (45, "PENDING"),
    ]

    connection.close()
def test_manager_scope_restricts_team_table_inside_cte():
    sql, params = enforce_manager_scope(
        "WITH history AS ("
        "SELECT employee_id, designation FROM job_history"
        ") "
        "SELECT * FROM history",
        42,
    )

    assert "FROM job_history" in sql
    assert "manager_id = :user_id" in sql
    assert params == {"user_id": 42}
