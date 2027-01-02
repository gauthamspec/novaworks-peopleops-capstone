
import sqlglot
from sqlglot import exp


FORBIDDEN_COLUMNS = {
    "hashed_password",
    "bank_name",
    "phone",
    "address",
    "blood_type",
    "occupancy",
    "bank_account_number",
    "bank_account_name",
    "bank_branch",
    "bank_ifsc",
    "pan_number",
    "pan_name",
    "pan_dob",
    "date_of_birth",
    "current_salary_usd",
    "profile_photo_path",
    "profile_photo_mime",
}

ALLOWED_TABLES = {
    "employees",
    "projects",
    "employee_projects",
    "departments",
    "skills",
    "employee_skills",
    "job_history",
    "leave_balances",
    "leave_requests",
    "tickets",
}


def validate_select(sql: str) -> str:
    candidate = sql.strip()

    if not candidate:
        raise ValueError("SQL query cannot be empty.")

    if any(token in candidate for token in (";", "--", "/*", "*/")):
        raise ValueError(
            "Multiple SQL statements and SQL comments are not permitted."
        )

    try:
        statements = sqlglot.parse(candidate, read="sqlite")
    except sqlglot.errors.ParseError as exc:
        raise ValueError("Invalid or unsupported SQL query.") from exc

    if len(statements) != 1:
        raise ValueError("Exactly one SQL statement is permitted.")

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise ValueError("Only read-only SELECT queries are permitted.")

    if query.args.get("into") or query.args.get("locks"):
        raise ValueError("SELECT INTO and locking queries are not permitted.")

    cte_names = {
        cte.alias_or_name.lower()
        for cte in query.find_all(exp.CTE)
    }

    physical_tables = [
        table
        for table in query.find_all(exp.Table)
        if table.name.lower() not in cte_names
    ]

    if not physical_tables:
        raise ValueError("Query must reference an approved database table.")

    for table in physical_tables:
        if (
            table.name.lower() not in ALLOWED_TABLES
            or table.db
            or table.catalog
        ):
            raise ValueError("Query references an unsupported table.")

    for node in query.walk():
        if isinstance(node, exp.Table) and not isinstance(
            node.this, exp.Identifier
        ):
            raise ValueError("Table-valued functions are not permitted.")

    for column in query.find_all(exp.Column):
        if column.name.lower() in FORBIDDEN_COLUMNS:
            raise ValueError(
                "Query requests restricted employee information."
            )

    # Always replace the outer LIMIT with a trusted literal.
    limit = query.args.get("limit")

    if limit is None:
        query = query.limit(100)
    else:
        value = limit.expression

        if (
            not isinstance(value, exp.Literal)
            or not value.is_number
            or int(value.this) < 1
            or int(value.this) > 100
        ):
            query.set(
                "limit",
                exp.Limit(expression=exp.Literal.number(100)),
            )

        # Reject excessive or parameterised offsets.
    offset = query.args.get("offset")

    if offset is not None:
        offset_value = offset.expression

        if (
            not isinstance(offset_value, exp.Literal)
            or not offset_value.is_number
            or int(offset_value.this) > 10000
            or int(offset_value.this) < 0
        ):
            raise ValueError(
                "Query OFFSET must be between 0 and 10000."
            )

    return query.sql(dialect="sqlite")


def validate_generated_projection(sql: str) -> None:
    """Reject wildcard projections and CTE shadowing in untrusted model SQL."""
    try:
        tree = sqlglot.parse_one(sql, read="sqlite")
    except sqlglot.errors.ParseError as exc:
        raise ValueError("Invalid SQL query.") from exc
    if tree is None or tree.find(exp.CTE):
        raise ValueError("Common table expressions are not supported for AI queries.")
    for star in tree.find_all(exp.Star):
        if not isinstance(star.parent, exp.Count):
            raise ValueError("Explicit column names are required.")
