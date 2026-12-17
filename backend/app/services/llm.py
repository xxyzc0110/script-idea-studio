import json
import re

import httpx

from ..config import settings


def llm_available() -> bool:
    return bool(settings.llm_api_key)


def _strip_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text


async def chat_json(system: str, user: str) -> dict:
    """调用 OpenAI 兼容的 JSON 输出接口。失败时抛出异常，由上层回退本地引擎。"""
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.8,
        "response_format": {"type": "json_object"},
    }
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    text = data["choices"][0]["message"]["content"]
    parsed = json.loads(_strip_fence(text))
    if isinstance(parsed, list):
        return {"items": parsed}
    return parsed
