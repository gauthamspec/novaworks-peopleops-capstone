
import sqlglot
from sqlglot import exp


# Tables managers can access across the organisation, based on
# the existing HRMS API permissions.
GLOBAL_MANAGER_TABLES = {
    "employees",
    "employee_projects",
    "tickets",
}

# Tables restricted to the manager and their direct reports.
TEAM_SCOPED_TABLES = {
    "employee_skills",
    "job_history",
    "leave_balances",
}

# Leave requests need conditional filtering:
# all pending requests are visible to managers;
# non-pending requests are limited to the manager and direct reports.
CONDITIONAL_LEAVE_TABLE = "leave_requests"


def enforce_manager_scope(sql: str, user_id: int) -> tuple[str, dict]:
    """
    Apply manager visibility rules to employee-related SQL tables.

    Global tables remain unrestricted for managers.
    Team-scoped tables are restricted to the manager and direct reports.
    Pending leave requests are globally visible; other leave requests
    are restricted to the manager and direct reports.
    """
    try:
        statements = sqlglot.parse(sql, read="sqlite")
    except sqlglot.errors.ParseError as exc:
        raise ValueError("Unsupported SQL query.") from exc

    if (
        len(statements) != 1
        or not isinstance(statements[0], exp.Select)
    ):
        raise ValueError("Manager queries must contain one supported SELECT statement.")

    query = statements[0]

    # Capture original table nodes before introducing trusted subqueries.
    tables = list(query.find_all(exp.Table))
    params = {"user_id": user_id}

    for table in tables:
        table_name = table.name.lower()

        if table_name in GLOBAL_MANAGER_TABLES:
            continue

        if table_name not in TEAM_SCOPED_TABLES and table_name != CONDITIONAL_LEAVE_TABLE:
            continue

        alias = table.alias_or_name

        if table_name == CONDITIONAL_LEAVE_TABLE:
            inner_sql = (
                "SELECT * FROM leave_requests "
                "WHERE status = 'PENDING' "
                "OR employee_id IN ("
                "SELECT id FROM employees "
                "WHERE id = :user_id OR manager_id = :user_id"
                ")"
            )
        else:
            inner_sql = (
                f"SELECT * FROM {table_name} "
                "WHERE employee_id IN ("
                "SELECT id FROM employees "
                "WHERE id = :user_id OR manager_id = :user_id"
                ")"
            )

        inner_query = sqlglot.parse_one(inner_sql, read="sqlite")

        scoped_table = exp.Subquery(
            this=inner_query,
            alias=exp.TableAlias(
                this=exp.to_identifier(alias)
            ),
        )

        table.replace(scoped_table)

    return query.sql(dialect="sqlite"), params
