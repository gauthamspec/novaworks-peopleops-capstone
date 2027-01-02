import logging
import re
from types import SimpleNamespace
from app.services.ai.intent_router import classify_intent
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.response import success_response
from app.db.session import get_db
from app.models.employee import Employee
from app.schemas.chat import ChatMessageCreate
from app.services.auth import get_current_user, oauth2_scheme
from app.services.ai.policy_rag import answer_policy
from app.services.ai.permissions import is_admin
from app.services.ai.sql_agent import run_sql_query
from app.services.ai.action_agent import run_action
from app.services.ai.api_tools import call_hrms_api
from app.services.ai.audit import record_references, write_audit

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/policy")
async def policy_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    summary = re.fullmatch(r"summarize policy ([1-9][0-9]{0,9})", payload.content.strip(), re.I)
    if summary and not is_admin(current_user):
        await write_audit(db, current_user, payload.content, "POLICY_QA", "policy_rag", "FORBIDDEN")
        raise HTTPException(status_code=403, detail="Only administrators can use this policy summary command.")
    try:
        if summary:
            result = await answer_policy(db, "Summarize the supplied policy.", policy_id=int(summary[1]))
        else:
            result = await answer_policy(db, payload.content)
    except Exception as exc:
        logger.error("Policy processing failed: %s", type(exc).__name__)
        actor = SimpleNamespace(id=current_user.id, role=current_user.role)
        await db.rollback()
        await write_audit(db, actor, payload.content, "POLICY_QA", "policy_rag", "FAILED")
        raise HTTPException(status_code=503, detail="Policy answers are temporarily unavailable.") from None
    await write_audit(db, current_user, payload.content, "POLICY_QA", "policy_rag",
                      "SUCCESS" if result["sources"] else "NO_CONTEXT",
                      record_references(result["sources"]))
    return success_response(result)

@router.post("/sql")
async def sql_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    actor = SimpleNamespace(id=current_user.id, role=current_user.role)
    try:
        result = await run_sql_query(db, current_user, payload.content)
        await write_audit(db, current_user, payload.content, "SQL_QUERY", "safe_sql_agent", "SUCCESS",
                          record_references(result["rows"]))
        return success_response(result)
    except ValueError as exc:
        await write_audit(db, current_user, payload.content, "SQL_QUERY", "sql_guardrails", "BLOCKED")
        raise HTTPException(status_code=400, detail={"code": "UNSAFE_QUERY", "message": str(exc)})
    except Exception as exc:
        logger.error("AI SQL execution failed: %s", type(exc).__name__)
        await db.rollback()
        await write_audit(db, actor, payload.content, "SQL_QUERY", "safe_sql_agent", "FAILED")
        raise HTTPException(status_code=400, detail={"code": "QUERY_FAILED", "message": "The requested HR query could not be completed safely."})

@router.post("/actions")
async def action_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    result = await run_action(current_user, token, payload.content)
    tool = result.pop("_tool", "action_validation")
    record = result.get("result", {}).get("data")
    await write_audit(db, current_user, payload.content, "HR_ACTION", tool, result["status"],
                      record_references([record]) if isinstance(record, dict) else None)
    return success_response(result)

@router.post("/router")
async def route_chat(payload: ChatMessageCreate, current_user: Employee = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    intent = classify_intent(payload.content)
    await write_audit(db, current_user, payload.content, intent, "intent_router", "ROUTED")
    return success_response({"intent": intent, "confidence": 0.8 if intent != "UNKNOWN" else 0.3})


@router.post("/actions/policy-upload")
async def policy_upload(
    title: str = Form(min_length=3, max_length=220),
    category: str = Form(min_length=2, max_length=60),
    confirmed: bool = Form(),
    file: UploadFile = File(),
    current_user: Employee = Depends(get_current_user),
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    if not is_admin(current_user):
        result = {"status": "FORBIDDEN", "message": "Only administrators can upload policy documents through Copilot."}
    elif not confirmed:
        result = {"status": "NEEDS_DETAILS", "message": "Review the title, category and file, then confirm the upload."}
    else:
        limit = 2 * 1024 * 1024
        data = await file.read(limit + 1)
        if not 0 < len(data) <= limit:
            result = {"status": "FAILED", "message": "Choose a nonempty policy document under 2 MB."}
        else:
            try:
                response = await call_hrms_api(
                    "POST", "/api/v1/hr-policies/upload", token,
                    {"title": title, "category": category},
                    files={"file": (file.filename, data, file.content_type)},
                )
                policy_id = response["data"]["id"]
                result = {"status": "SUCCESS", "message": f"Policy uploaded. To summarize it, ask 'summarize policy {policy_id}' in Ask HR Policy."}
            except Exception:
                result = {"status": "FAILED", "message": "The HRMS API rejected the upload or could not confirm completion."}
    records = record_references([{"policy_id": policy_id}]) if result["status"] == "SUCCESS" else None
    await write_audit(db, current_user, "Policy upload", "HR_ACTION", "POST /api/v1/hr-policies/upload",
                      result["status"], records)
    return success_response(result)
