from datetime import date, timedelta
import re
from .api_tools import call_hrms_api
from .permissions import can_approve_leave, can_create_announcement

async def run_action(user, token: str, message: str) -> dict:
    q = message.lower()
    # Mutations are explicit and structured; ambiguous requests are never executed.
    if any(x in q for x in ("apply", "submit")) and "leave" in q:
        leave_type = next((x for x in ("SICK", "CASUAL", "EARNED") if x.lower() in q), None)
        dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", message)
        if not leave_type or len(dates) < 2:
            return {"status": "NEEDS_DETAILS", "message": "To submit leave, specify the leave type (SICK, CASUAL, or EARNED), start date and end date in YYYY-MM-DD format, and a reason."}
        reason = re.sub(r"(?is).*?\b(?:because|reason)\b\s*", "", message).strip() or "Submitted through AI Copilot"
        payload = {"leave_type": leave_type, "start_date": dates[0], "end_date": dates[1], "reason": reason[:500], "is_half_day": False, "half_day_period": None}
        try:
            result = await call_hrms_api("POST", "/api/v1/leaves/requests", token, payload)
            return {"status": "SUCCESS", "message": "Your leave request was submitted through the HRMS leave service.", "result": result}
        except Exception as exc:
            return {"status": "FAILED", "message": str(exc)}
    if "ticket" in q and any(x in q for x in ("create", "raise", "open")):
        title = message[:180]
        payload = {"title": title, "description": message, "category": "IT" if any(x in q for x in ("vpn", "laptop", "computer", "network")) else "HR", "priority": "HIGH" if "high" in q or "urgent" in q else "MEDIUM"}
        try:
            result = await call_hrms_api("POST", "/api/v1/tickets", token, payload)
            return {"status": "SUCCESS", "message": "Your support ticket was created through the HRMS ticket service.", "result": result}
        except Exception as exc:
            return {"status": "FAILED", "message": str(exc)}
    if any(x in q for x in ("approve", "reject")) and "leave" in q:
        if not can_approve_leave(user):
            return {"status": "FORBIDDEN", "message": "You do not have permission to approve or reject leave requests."}
        return {"status": "NEEDS_DETAILS", "message": "Manager/admin approval requires a specific leave request ID. Use the HRMS leave approvals screen to confirm the request."}
    if "announcement" in q and any(x in q for x in ("create", "publish")):
        if not can_create_announcement(user):
            return {"status": "FORBIDDEN", "message": "You do not have permission to create announcements."}
        return {"status": "NEEDS_DETAILS", "message": "Announcement creation requires a title and body. Please provide both explicitly."}
    return {"status": "UNSUPPORTED", "message": "I can help submit a leave request or create an IT/HR ticket. Please describe the task clearly."}
