import time
from typing import List, Dict, Any, Optional

import httpx

from app.config import settings


def fallback_response(messages: List[Dict[str, str]]) -> str:
    last_user = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            last_user = msg.get("content", "").lower()
            break

    if any(word in last_user for word in ["hello", "hi", "hey"]):
        return "Hi, this is an AI assistant. Is now a quick minute?"

    if "price" in last_user:
        return "I can help with pricing. Could you tell me what use case you're interested in?"

    if "not interested" in last_user:
        return "Understood. Just so I don't waste your time, should I close this out for now?"

    return "Thanks for sharing. Could you tell me a little more about your current outbound calling process?"


async def chat_completion(
    messages: List[Dict[str, str]],
    model: Optional[str] = None
) -> str:
    headers = {
        "Authorization": f"Bearer {settings.nvidia_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model or settings.nvidia_model,
        "messages": messages,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "stream": False
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{settings.nvidia_base_url.rstrip('/')}/chat/completions",
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


async def generate_response(
    messages: List[Dict[str, str]],
    model: Optional[str] = None
) -> str:
    if not settings.nvidia_api_key:
        return fallback_response(messages)

    try:
        return await chat_completion(messages, model)
    except Exception:
        return fallback_response(messages)


async def check_model_health() -> Dict[str, Any]:
    start = time.time()

    if not settings.nvidia_api_key:
        return {
            "status": "unconfigured",
            "model": settings.nvidia_model,
            "latency_ms": 0,
            "details": "Set NVIDIA_API_KEY to enable real model calls."
        }

    try:
        await chat_completion([{"role": "user", "content": "ping"}])
        latency = int((time.time() - start) * 1000)
        return {
            "status": "ok",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": "Model responded successfully."
        }
    except httpx.HTTPStatusError as e:
        latency = int((time.time() - start) * 1000)
        return {
            "status": "error",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": f"HTTP {e.response.status_code}: {e.response.text[:200]}"
        }
    except Exception as e:
        latency = int((time.time() - start) * 1000)
        return {
            "status": "error",
            "model": settings.nvidia_model,
            "latency_ms": latency,
            "details": str(e)
        }
