import re
from app.models.ai_audit_log import AIAuditLog
from .permissions import role_name

async def write_audit(db, user, message: str, intent: str, tool_name: str | None = None,
                      status: str = "SUCCESS", records: str | None = None):
    redacted = re.sub(r"(?i)\b(?:\d{9,}|[A-Z]{5}\d{4}[A-Z])\b", "[REDACTED]", message)
    redacted = re.sub(r"(?i)(password|account number|bank account|pan)\s*[:=]?\s*\S+", r"\1 [REDACTED]", redacted)
    db.add(AIAuditLog(user_id=user.id, role=role_name(user), message=redacted[:4000],
                      intent=intent, tool_name=tool_name, action_status=status,
                      records_accessed=records))
    await db.commit()
