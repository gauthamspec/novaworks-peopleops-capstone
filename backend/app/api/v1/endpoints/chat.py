from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.response import success_response
from app.db.session import get_db
from app.models.employee import Employee
from app.schemas.chat import ChatMessageCreate
from app.services.auth import get_current_user, oauth2_scheme
from app.services.ai.policy_rag import answer_policy
from app.services.ai.sql_agent import run_sql_query
from app.services.ai.action_agent import run_action
from app.services.ai.audit import write_audit

router = APIRouter()

@router.post("/policy")
async def policy_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await answer_policy(db, payload.content)
    await write_audit(db, current_user, payload.content, "POLICY_QA", "policy_rag", "SUCCESS" if result["sources"] else "NO_CONTEXT")
    return success_response(result)

@router.post("/sql")
async def sql_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        result = await run_sql_query(db, current_user, payload.content)
        await write_audit(db, current_user, payload.content, "SQL_QUERY", "safe_sql_agent", "SUCCESS")
        return success_response(result)
    except ValueError as exc:
        await write_audit(db, current_user, payload.content, "SQL_QUERY", "sql_guardrails", "BLOCKED")
        raise HTTPException(status_code=400, detail={"code": "UNSAFE_QUERY", "message": str(exc)})
    except Exception:
        await write_audit(db, current_user, payload.content, "SQL_QUERY", "safe_sql_agent", "FAILED")
        raise HTTPException(status_code=400, detail={"code": "QUERY_FAILED", "message": "The requested HR query could not be completed safely."})

@router.post("/actions")
async def action_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    result = await run_action(current_user, token, payload.content)
    await write_audit(db, current_user, payload.content, "HR_ACTION", "hrms_api_tool", result.get("status", "UNKNOWN"))
    return success_response(result)

@router.post("/router")
async def route_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    message = payload.content.lower()
    if any(term in message for term in ("policy", "work from home", "sick leave", "half-day", "late")):
        intent = "POLICY_QA"
    elif any(term in message for term in ("apply", "submit", "create ticket", "raise ticket", "approve", "announcement")):
        intent = "HR_ACTION"
    elif any(term in message for term in ("project", "employee", "skill", "department")):
        intent = "SQL_QUERY"
    else:
        intent = "UNKNOWN"
    await write_audit(db, current_user, payload.content, intent, "intent_router", "ROUTED")
    return success_response({"intent": intent, "confidence": 0.8 if intent != "UNKNOWN" else 0.3})
