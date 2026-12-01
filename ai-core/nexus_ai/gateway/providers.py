"""Adaptadores reais de provedores. Apenas três protocolos são suportados."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from nexus_ai.gateway.registry import ActiveProvider


class ProviderError(Exception):
    """Falha ao chamar o provedor. Nunca inclui segredos na mensagem."""


@dataclass
class ProviderResponse:
    text: str
    prompt_tokens: int | None
    completion_tokens: int | None


async def _post(client: httpx.AsyncClient, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    try:
        resp = await client.post(url, headers=headers, json=body)
    except httpx.HTTPError as exc:
        raise ProviderError(f"erro de rede: {type(exc).__name__}") from exc
    if resp.status_code >= 400:
        raise ProviderError(f"HTTP {resp.status_code}")
    try:
        return resp.json()
    except ValueError as exc:
        raise ProviderError("resposta não é JSON") from exc


async def complete(
    client: httpx.AsyncClient,
    provider: ActiveProvider,
    model_id: str,
    system: str,
    messages: list[dict[str, str]],
    max_tokens: int,
    temperature: float,
    think: bool | None = None,
) -> ProviderResponse:
    kind = provider.spec.kind
    base = provider.spec.base_url
    try:
        if kind == "openai_compat":
            headers = {"Authorization": f"Bearer {provider.api_key}"} if provider.api_key else {}
            data = await _post(client, f"{base}/chat/completions", headers, {
                "model": model_id,
                "messages": [{"role": "system", "content": system}, *messages],
                "max_tokens": max_tokens,
                "temperature": temperature,
            })
            text = data["choices"][0]["message"]["content"] or ""
            usage = data.get("usage") or {}
            return ProviderResponse(text, usage.get("prompt_tokens"), usage.get("completion_tokens"))

        if kind == "anthropic":
            headers = {"x-api-key": provider.api_key or "", "anthropic-version": "2023-06-01"}
            data = await _post(client, f"{base}/v1/messages", headers, {
                "model": model_id,
                "system": system,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": min(temperature, 1.0),
            })
            text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
            usage = data.get("usage") or {}
            return ProviderResponse(text, usage.get("input_tokens"), usage.get("output_tokens"))

        body: dict[str, Any] = {
            "model": model_id,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if think is not None:
            body["think"] = think
        data = await _post(client, f"{base}/api/chat", {}, body)
        return ProviderResponse(data["message"]["content"], data.get("prompt_eval_count"), data.get("eval_count"))
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise ProviderError("formato de resposta inesperado") from exc
