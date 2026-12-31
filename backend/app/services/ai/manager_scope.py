import sqlglot
from sqlglot import exp


EMPLOYEE_TABLES = {
    "employees",
    "employee_projects",
    "employee_skills",
    "job_history",
    "leave_balances",
    "leave_requests",
    "tickets",
}


def enforce_manager_scope(sql: str, user_id: int) -> tuple[str, dict]:
    """
    Restrict employee-related data to the manager and their direct reports.
    Each protected table is filtered independently, including joined tables.
    """
    statements = sqlglot.parse(sql, read="sqlite")

    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Manager queries must contain one supported SELECT statement.")

    query = statements[0]

    # Capture original tables before adding trusted filtering subqueries.
    tables = list(query.find_all(exp.Table))
    params = {"user_id": user_id}

    for table in tables:
        table_name = table.name.lower()

        if table_name not in EMPLOYEE_TABLES:
            continue

        alias = table.alias_or_name

        if table_name == "employees":
            inner_sql = (
                "SELECT * FROM employees "
                "WHERE id = :user_id OR manager_id = :user_id"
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
            alias=exp.TableAlias(this=exp.to_identifier(alias)),
        )

        table.replace(scoped_table)

    return query.sql(dialect="sqlite"), params
