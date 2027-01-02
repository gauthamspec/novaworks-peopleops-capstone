
import sqlglot
from sqlglot import exp


TEAM_DATA_TABLES = {
    "employee_projects",
    "employee_skills",
    "job_history",
    "leave_balances",
    "leave_requests",
    "tickets",
}


def enforce_manager_scope(sql: str, user_id: int) -> tuple[str, dict]:
    """
    Apply manager visibility rules to employee-related SQL tables.

    Catalogues are shared. Person-linked rows are limited to the manager
    and direct reports. Include tickets assigned to the manager and pending
    leave requests available through the HRMS approval queue.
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

        if table_name != "employees" and table_name not in TEAM_DATA_TABLES:
            continue

        alias = table.alias_or_name

        team_filter = "id = :user_id OR manager_id = :user_id"
        if table_name == "employees":
            predicate = team_filter
        else:
            predicate = f"employee_id IN (SELECT id FROM employees WHERE {team_filter})"
            if table_name == "leave_requests":
                predicate += " OR status = 'PENDING'"
            elif table_name == "tickets":
                predicate += " OR assignee_id = :user_id"

        inner_query = sqlglot.parse_one(f"SELECT * FROM {table_name} WHERE {predicate}", read="sqlite")

        scoped_table = exp.Subquery(
            this=inner_query,
            alias=exp.TableAlias(
                this=exp.to_identifier(alias)
            ),
        )

        table.replace(scoped_table)

    return query.sql(dialect="sqlite"), params
