import re

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|pragma|attach|detach|grant|revoke|vacuum|call|execute)\b",
    re.I,
)
FORBIDDEN_COLUMNS = {
    "hashed_password", "bank_account_number", "bank_account_name", "bank_branch",
    "bank_ifsc", "pan_number", "pan_name", "pan_dob", "date_of_birth",
    "current_salary_usd", "profile_photo_path", "profile_photo_mime",
}
ALLOWED_TABLES = {
    "employees", "projects", "employee_projects", "departments", "skills",
    "employee_skills", "job_history", "leave_balances", "leave_requests", "tickets",
}


def validate_select(sql: str) -> str:
    candidate = sql.strip()
    if not re.match(r"(?is)^select\b", candidate) or FORBIDDEN.search(candidate):
        raise ValueError("Only read-only SELECT queries are permitted.")
    if ";" in candidate:
        raise ValueError("Multiple SQL statements and semicolons are not permitted.")
    if re.search(r"--|/\*|\*/", candidate):
        raise ValueError("SQL comments are not permitted.")
    tables = re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", candidate, re.I)
    if not tables or any(t.lower() not in ALLOWED_TABLES for t in tables):
        raise ValueError("Query references an unsupported table.")
    if any(re.search(rf"\b{re.escape(col)}\b", candidate, re.I) for col in FORBIDDEN_COLUMNS):
        raise ValueError("Query requests restricted employee information.")
    limit = re.search(r"\blimit\s+(\d+)\b", candidate, re.I)
    if limit and int(limit.group(1)) > 100:
        candidate = candidate[:limit.start(1)] + "100" + candidate[limit.end(1):]
    elif not limit:
        candidate += " LIMIT 100"
    return candidate
