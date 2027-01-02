"""Deterministic, authenticated read-only query plans."""
import re


def resolve_query(message: str, broad: bool, admin: bool = False):
    q = re.sub(r"[^a-z0-9 ]", " ", message.lower())
    q = " ".join(q.split())
    if admin and q == "how many employees have python skills":
        return "SELECT COUNT(DISTINCT es.employee_id) AS employee_count FROM employee_skills es JOIN skills s ON s.id = es.skill_id WHERE lower(s.name) = 'python'", "skill_count"
    if broad and q == "list ongoing projects":
        return "SELECT id AS project_id, name AS project_name, status FROM projects WHERE status = 'ONGOING' ORDER BY id LIMIT 100", "catalog"
    if broad and (re.search(r"\breport(?:s|ing)? directly to me\b", q) or re.search(r"\bmy direct reports\b", q) or q == "how many direct reports do i have"):
        if re.search(r"\b(how many|count|number|headcount|total)\b", q):
            return "SELECT COUNT(e.id) AS employee_count FROM employees e WHERE e.manager_id = :user_id", "count"
        if re.match(r"(?:show|list|who|give|display|my)", q) and not re.search(r"\b(active|inactive|skill|project|department|leave|ticket|status|first|top)\b", q):
            return "SELECT e.id AS employee_id, e.name AS employee_name, e.role, e.status FROM employees e WHERE e.manager_id = :user_id ORDER BY e.name, e.id LIMIT 100", "reports"
    own = bool(re.search(r"\b(my|mine|myself|me|i am|i have|am i personally assigned to)\b", q))
    if own and not re.search(r"\b(team|reports|other|everyone|all employees|manager s)\b", q):
        if re.search(r"\bprojects?\b", q) and not re.search(r"\b(count|how many|total|active|completed)\b", q):
            return "SELECT p.id AS project_id, p.name AS project_name, p.status, ep.role_on_project AS project_role FROM employee_projects ep JOIN projects p ON p.id = ep.project_id WHERE ep.employee_id = :user_id ORDER BY p.name LIMIT 100", "own"
        if re.search(r"\b(leave balance|leave balances|remaining leave)\b", q):
            return "SELECT leave_type, total, used, remaining FROM leave_balances WHERE employee_id = :user_id LIMIT 100", "own"
        if re.search(r"\bleave requests?\b", q):
            return "SELECT id, leave_type, start_date, end_date, status FROM leave_requests WHERE employee_id = :user_id ORDER BY start_date DESC LIMIT 100", "own"
        if re.search(r"\btickets?\b", q):
            return "SELECT id, title, category, priority, status FROM tickets WHERE employee_id = :user_id ORDER BY id DESC LIMIT 100", "own"
        if re.search(r"\b(profile|personal details)\b", q):
            return "SELECT id, name, email, department_id, role, status, joining_date FROM employees WHERE id = :user_id", "own"
    if q in {"show project catalog", "list projects", "show all projects", "project catalog"}:
        return "SELECT id AS project_id, name AS project_name, status FROM projects ORDER BY name LIMIT 100", "catalog"
    return None
