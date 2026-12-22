from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from .sql_guardrails import validate_select
from .permissions import can_use_broad_sql, is_admin

# Deterministic, parameterized query plans avoid trusting generated SQL for execution.
PLANS = {
 "ongoing_projects": "SELECT p.id, p.name, p.status FROM projects p WHERE upper(p.status) = 'ONGOING' LIMIT 100",
 "python_skills": "SELECT e.id AS employee_id, e.name AS employee_name, s.name AS skill FROM employees e JOIN employee_skills es ON es.employee_id=e.id JOIN skills s ON s.id=es.skill_id WHERE lower(s.name) LIKE '%python%' LIMIT 100",
 "fastapi_skills": "SELECT e.id AS employee_id, e.name AS employee_name, s.name AS skill FROM employees e JOIN employee_skills es ON es.employee_id=e.id JOIN skills s ON s.id=es.skill_id WHERE lower(s.name) LIKE '%fastapi%' LIMIT 100",
 "my_projects": "SELECT p.id AS project_id, p.name AS project_name, p.status, ep.role_on_project FROM employee_projects ep JOIN projects p ON p.id=ep.project_id WHERE ep.employee_id=:user_id LIMIT 100",
 "project_assignments": "SELECT e.id AS employee_id, e.name AS employee_name, p.name AS project_name, ep.role_on_project FROM employees e JOIN employee_projects ep ON ep.employee_id=e.id JOIN projects p ON p.id=ep.project_id WHERE lower(p.name) LIKE :project LIMIT 100",
}

def classify_query(message: str) -> str | None:
    q = message.lower()
    if "ongoing" in q and "project" in q: return "ongoing_projects"
    if "python" in q: return "python_skills"
    if "fastapi" in q: return "fastapi_skills"
    if ("my" in q or "current" in q) and "project" in q: return "my_projects"
    if "assigned" in q and "project" in q: return "project_assignments"
    return None

async def run_sql_query(db: AsyncSession, user, message: str) -> dict:
    plan = classify_query(message)
    if not plan:
        return {"answer": "I can currently answer questions about ongoing projects, Python/FastAPI skills, project assignments, and your own projects. Please rephrase using one of these topics.", "sql": None, "rows": []}
    if plan in {"python_skills", "fastapi_skills", "project_assignments"} and not can_use_broad_sql(user):
        return {"answer": "You do not have permission to search other employees' skills or project assignments.", "sql": None, "rows": []}
    raw_sql = PLANS[plan]
    params = {}
    if plan in {"python_skills", "fastapi_skills", "project_assignments"} and not is_admin(user):
        # Managers are restricted to their own direct reports and themselves.
        raw_sql = raw_sql.replace(" LIMIT 100", " AND (e.manager_id = :user_id OR e.id = :user_id) LIMIT 100")
        params["user_id"] = user.id
    sql = validate_select(raw_sql)
    if plan == "my_projects": params["user_id"] = user.id
    if plan == "project_assignments":
        project_name = message.lower().split("assigned to", 1)[-1].strip()
        project_name = re.sub(r"\bproject\b[?.!]*$", "", project_name).strip(" ?.!'")
        params["project"] = f"%{project_name}%"
    result = await db.execute(text(sql), params)
    rows = [dict(row._mapping) for row in result.fetchall()]
    return {"answer": f"Found {len(rows)} matching record(s).", "sql": sql if can_use_broad_sql(user) else None, "rows": rows}
