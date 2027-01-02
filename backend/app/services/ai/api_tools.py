"""Thin HTTP wrappers that invoke existing authenticated HRMS endpoints."""
import httpx
from app.core.config import settings

async def call_hrms_api(method: str, path: str, access_token: str, payload: dict,
                       *, files: dict | None = None) -> dict:
    base = getattr(settings, "internal_api_base_url", "http://127.0.0.1:8000")
    async with httpx.AsyncClient(base_url=base, timeout=20.0) as client:
        body = {"data": payload, "files": files} if files else {"json": payload}
        response = await client.request(method, path, **body,
                                        headers={"Authorization": f"Bearer {access_token}"})
    try: body = response.json()
    except ValueError: body = {"message": "The HRMS API returned an unreadable response."}
    if not response.is_success or body.get("success") is not True:
        detail = body.get("detail") or body.get("error") or "The HRMS request was rejected."
        raise RuntimeError(str(detail))
    return body
