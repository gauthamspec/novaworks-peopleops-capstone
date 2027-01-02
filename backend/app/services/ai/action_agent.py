import re
from pydantic import BaseModel, ValidationError
from app.schemas.announcement import AnnouncementCreate
from app.schemas.employee import EmployeeProjectAssign, ProjectCreate
from app.schemas.leave import LeaveRequestCreate
from app.schemas.ticket import TicketAssign, TicketCreate, TicketStatusUpdate
from .api_tools import call_hrms_api
from .permissions import can_approve_leave, can_create_announcement, is_admin


_ID = r"([1-9][0-9]{0,9})"
_EXTENDED_ACTIONS = (
    (r"assign ticket\b", rf"assign ticket {_ID} to employee {_ID} confirm",
     False, "POST", "/api/v1/tickets/{0}/assign", TicketAssign, {"assignee_id": (1, int)},
     "assign ticket 12 to employee 3 confirm"),
    (r"update ticket\b", rf"update ticket {_ID} status: (OPEN|IN_PROGRESS|RESOLVED) confirm",
     False, "POST", "/api/v1/tickets/{0}/status", TicketStatusUpdate, {"status": (1, str.upper)},
     "update ticket 12 status: RESOLVED confirm"),
    (r"create project\b", r"create project name: ([^\n]{2,120})\n(?:description: ([^\n]{1,1000})\n)?confirm",
     True, "POST", "/api/v1/employees/projects/catalog", ProjectCreate, {"name": (0, str.strip), "description": (1, str.strip)},
     "create project name: Example\ndescription: Project details\nconfirm"),
    (r"deactivate employee\b", rf"deactivate employee {_ID} confirm",
     True, "DELETE", "/api/v1/employees/{0}", None, {}, "deactivate employee 3 confirm"),
    (r"reactivate employee\b", rf"reactivate employee {_ID} confirm",
     True, "PATCH", "/api/v1/employees/{0}/reactivate", None, {}, "reactivate employee 3 confirm"),
)


async def _submit(method: str, path: str, token: str, payload: dict,
                  schema: type[BaseModel] | None = None) -> dict:
    if schema:
        try:
            payload = schema.model_validate(payload).model_dump(mode="json", exclude_unset=True)
        except ValidationError:
            return {"status": "NEEDS_DETAILS", "message": "Some action details are invalid. Review the dates, identifiers, or text and try again."}
    tool = f"{method} {path}"
    try:
        result = await call_hrms_api(method, path, token, payload)
        record = result.get("data", {})
        message = "HRMS action completed."
        if isinstance(record, dict):
            record_id = record.get("id")
            status = record.get("status")
            if type(record_id) is int:
                message += f" Record #{record_id}."
            if status in ("APPROVED", "PENDING", "REJECTED", "OPEN", "IN_PROGRESS",
                          "RESOLVED", "ACTIVE", "INACTIVE", "ONGOING", "PLANNED"):
                message += f" Current status: {status.replace('_', ' ').lower()}."
        return {"status": "SUCCESS", "message": message, "result": result, "_tool": tool}
    except Exception:
        return {"status": "FAILED", "message": "The HRMS API rejected the action or could not confirm completion. Check the HRMS record before retrying.", "_tool": tool}


async def _extended_action(user, token: str, message: str) -> dict | None:
    for prefix, pattern, admin_only, method, path, schema, fields, example in _EXTENDED_ACTIONS:
        if not re.match(prefix, message, re.I):
            continue
        allowed = is_admin(user) if admin_only else can_approve_leave(user)
        if not allowed:
            return {"status": "FORBIDDEN", "message": "You do not have permission for this action."}
        match = re.fullmatch(pattern, message, re.I)
        if not match:
            return {"status": "NEEDS_DETAILS", "message": f"Review the details and use:\n{example}"}
        groups = match.groups()
        payload = {key: convert(groups[index]) for key, (index, convert) in fields.items()
                   if groups[index] is not None}
        return await _submit(method, path.format(*groups), token, payload, schema)
    return None

async def run_action(user, token: str, message: str) -> dict:
    message = re.sub(r"^please\s+", "", message.strip(), flags=re.I)
    extended = await _extended_action(user, token, message)
    if extended is not None:
        return extended
    q = message.lower()
    # Privileged mutations require an exact command with explicit confirmation.
    privileged = await _privileged_action(user, token, message) if not re.match(r"^\s*(apply|submit|create (?:a )?ticket|raise|open (?:a )?ticket)\b", message, re.I) else None
    if privileged is not None:
        return privileged
    # Mutations are explicit and structured; ambiguous requests are never executed.
    if re.match(r"^(?:apply|submit)\b.*\bleave\b", q):
        leave_type = next((x for x in ("SICK", "CASUAL", "EARNED") if x.lower() in q), None)
        dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", message)
        reason_match = re.search(r"\b(?:because|reason)\s*:?\s*(.+?)\s+confirm$", message, re.I)
        if not leave_type or len(dates) != 2 or not reason_match:
            return {"status": "NEEDS_DETAILS", "message": "Review the details and use: apply SICK leave from 2027-01-04 to 2027-01-04 because unwell confirm."}
        reason = reason_match[1].strip()
        payload = {"leave_type": leave_type, "start_date": dates[0], "end_date": dates[1], "reason": reason[:500], "is_half_day": False, "half_day_period": None}
        return await _submit("POST", "/api/v1/leaves/requests", token, payload, LeaveRequestCreate)
    if re.match(r"^(?:create|raise|open) (?:an? )?(?:support |it |hr )?ticket\b", q):
        if not re.search(r"\sconfirm$", q):
            return {"status": "NEEDS_DETAILS", "message": "Describe the ticket, review the details, and add confirm."}
        description = message[:-len("confirm")].strip()
        payload = {"title": description[:180], "description": description, "category": "IT" if any(x in q for x in ("vpn", "laptop", "computer", "network")) else "HR", "priority": "HIGH" if "high" in q or "urgent" in q else "MEDIUM"}
        return await _submit("POST", "/api/v1/tickets", token, payload, TicketCreate)
    return {"status": "UNSUPPORTED", "message": "Use an explicit leave, ticket, approval, announcement or project assignment command."}


async def _privileged_action(user, token, message):
    q = message.lower()
    approval = "leave" in q and any(x in q for x in ("approve", "reject"))
    announcement = "announcement" in q and any(x in q for x in ("create", "publish"))
    assignment = "project" in q and "assign" in q
    if not (approval or announcement or assignment):
        return None
    if not (can_create_announcement(user) if announcement else can_approve_leave(user)):
        return {"status": "FORBIDDEN", "message": "You do not have permission for this action."}
    match = re.fullmatch(r"(approve|reject) leave request (?:id )?([1-9][0-9]{0,9}) confirm", message.strip(), re.I)
    if match:
        path = f"/api/v1/leaves/requests/{match[2]}/{match[1].lower()}"
        payload = {}
        schema = None
    else:
        match = re.fullmatch(r'create announcement title: ([^\n]{3,180})\nbody: ([\s\S]{5,5000})\nconfirm', message.strip(), re.I)
        if match:
            path = "/api/v1/announcements"
            payload = {"title": match[1].strip(), "body": match[2].strip()}
            schema = AnnouncementCreate
        else:
            match = re.fullmatch(r"assign employee ([1-9][0-9]{0,9}) to project ([1-9][0-9]{0,9}) role: ([^\n]{2,120}) confirm", message.strip(), re.I)
            if not match:
                return {"status": "NEEDS_DETAILS", "message": "Use: approve leave request 123 confirm; reject leave request 123 confirm; assign employee 3 to project 4 role: Engineer confirm; or create announcement title: Title\nbody: Message\nconfirm. Review details before adding confirm."}
            path = f"/api/v1/employees/{match[1]}/projects"
            payload = {"project_id": int(match[2]), "role_on_project": match[3].strip()}
            schema = EmployeeProjectAssign
    return await _submit("POST", path, token, payload, schema)
