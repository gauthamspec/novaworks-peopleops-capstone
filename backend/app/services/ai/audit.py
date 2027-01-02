import re
import json
from app.models.ai_audit_log import AIAuditLog
from .permissions import role_name

_SENSITIVE_MESSAGE = re.compile(
    r"\b(?:pass(?:word|phrase)|secret|(?:access|refresh|bearer) token|api[ _-]?key|"
    r"bank|account number|pan|payroll|salary|payslip|pension|wages)\b", re.I,
)
_TOKEN = re.compile(
    r"\b(?:eyJ[\w-]+\.[\w-]+\.[\w-]+|sk-[\w-]{12,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
    r"gh[opusr]_[\w]{20,}|github_pat_[\w]{20,}|xox[baprs]-[\w-]{12,}|"
    r"bearer\s+\S+|[A-Z]{5}\d{4}[A-Z]|\d(?:[ -]?\d){8,})\b",
    re.I,
)


def redact_message(message: str) -> str:
    if _SENSITIVE_MESSAGE.search(message) or "PRIVATE KEY-----" in message.upper():
        return "[REDACTED: sensitive content]"
    return _TOKEN.sub("[REDACTED]", message)


def record_references(rows: list[dict]) -> str | None:
    references: dict[str, set[int]] = {}
    for row in rows:
        for key, value in row.items():
            if (key == "id" or key.endswith("_id")) and type(value) is int and value > 0:
                references.setdefault(key, set()).add(value)
    return json.dumps({key: sorted(values) for key, values in references.items()}) if references else None


async def write_audit(db, user, message: str, intent: str, tool_name: str | None = None,
                      status: str = "SUCCESS", records: str | None = None):
    redacted = redact_message(message)
    db.add(AIAuditLog(user_id=user.id, role=role_name(user), message=redacted[:4000],
                      intent=intent, tool_name=tool_name, action_status=status,
                      records_accessed=records))
    await db.commit()
