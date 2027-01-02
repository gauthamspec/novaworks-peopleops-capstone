"""OpenAI-compatible chat-completions client."""
import httpx
from app.core.config import settings


class LLMConfigurationError(RuntimeError):
    pass


async def chat_completion(messages: list[dict], *, temperature: float = 0.0,
                          max_tokens: int = 900, json_object: bool = False) -> str:
    if not settings.openai_api_key:
        raise LLMConfigurationError(
            "AI model is not configured. Set OPENAI_API_KEY in backend/.env."
        )
    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    payload = {
        "model": settings.openai_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_object:
        payload["response_format"] = {"type": "json_object"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise RuntimeError("The AI provider returned an invalid response.") from exc
