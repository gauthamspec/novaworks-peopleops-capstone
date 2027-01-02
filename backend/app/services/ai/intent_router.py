import re


def classify_intent(content: str) -> str:
    message = content.strip().lower()
    if re.match(r"^(?:please\s+)?(?:assign ticket|update ticket|create project|(?:deactivate|reactivate) employee|(?:create|raise|open) (?:an? )?(?:it|hr) ticket)\b", message):
        return "HR_ACTION"
    if re.fullmatch(r"summarize policy [1-9][0-9]{0,9}", message):
        return "POLICY_QA"
    # Explicit commands take precedence over policy and project keywords.
    if re.match(r"^(?:please\s+)?(?:assign\s+employee\b.*\bproject\b|(?:approve|reject)\s+leave\b|(?:create|publish)\s+(?:an?\s+)?announcement\b|(?:apply|submit)\b.*\bleave\b|(?:create|raise|open)\s+(?:an?\s+)?(?:support\s+)?ticket\b)", message, re.S):
        return "HR_ACTION"
    if any(term in message for term in ("policy", "work from home", "sick leave", "half-day", "late")):
        return "POLICY_QA"
    if any(term in message for term in ("project", "employee", "skill", "department", "my tickets", "my ticket")):
        return "SQL_QUERY"
    if any(term in message for term in ("apply", "submit", "create ticket", "raise ticket", "approve", "announcement")):
        return "HR_ACTION"
    return "UNKNOWN"
