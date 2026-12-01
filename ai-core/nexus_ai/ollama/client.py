"""Cliente assíncrono da API oficial do Ollama (/api/*)."""
from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import httpx


class OllamaError(Exception):
    """Falha ao falar com o Ollama. Mensagens não contêm conteúdo de prompts."""


class OllamaClient:
    def __init__(
        self, base_url: str = "http://localhost:11434", timeout: float = 120.0, retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url.startswith(("http://", "https://")):
            raise OllamaError("OLLAMA_BASE_URL deve iniciar com http:// ou https://")
        self._base = base_url.rstrip("/")
        self._retries = max(0, retries)
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=10.0), transport=transport)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> OllamaClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    # ------------------------------------------------------------ infraestrutura

    async def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                resp = await self._client.request(method, f"{self._base}{path}", json=body)
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:  # só reenvia falhas de conexão
                last = exc
                await asyncio.sleep(min(0.5 * 2 ** attempt, 4))
                continue
            except httpx.HTTPError as exc:
                raise OllamaError(f"erro de rede: {type(exc).__name__}") from exc
            if resp.status_code >= 400:
                raise OllamaError(f"HTTP {resp.status_code} em {path}: {_err(resp)}")
            try:
                return resp.json() if resp.content else {}
            except ValueError as exc:
                raise OllamaError(f"resposta inválida em {path}") from exc
        raise OllamaError(f"Ollama indisponível em {self._base}: {type(last).__name__}")

    async def _stream(self, path: str, body: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        try:
            async with self._client.stream("POST", f"{self._base}{path}", json=body) as resp:
                if resp.status_code >= 400:
                    await resp.aread()
                    raise OllamaError(f"HTTP {resp.status_code} em {path}: {_err(resp)}")
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError as exc:
                        raise OllamaError(f"linha inválida em {path}") from exc
                    if "error" in event:
                        raise OllamaError(str(event["error"])[:300])
                    yield event
        except httpx.HTTPError as exc:
            raise OllamaError(f"erro de rede: {type(exc).__name__}") from exc

    # ------------------------------------------------------------------- leitura

    async def version(self) -> str:
        return str((await self._request("GET", "/api/version")).get("version", ""))

    async def tags(self) -> list[dict[str, Any]]:
        return list((await self._request("GET", "/api/tags")).get("models", []))

    async def installed(self) -> dict[str, dict[str, Any]]:
        return {m["name"]: m for m in await self.tags()}

    async def ps(self) -> list[dict[str, Any]]:
        return list((await self._request("GET", "/api/ps")).get("models", []))

    async def show(self, model: str) -> dict[str, Any]:
        return await self._request("POST", "/api/show", {"model": model})

    # ------------------------------------------------------------------ inferência

    async def chat(
        self, model: str, messages: list[dict[str, str]], *, options: dict[str, Any] | None = None,
        think: bool | None = None, fmt: Any = None, keep_alive: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"model": model, "messages": messages, "stream": False}
        if options:
            body["options"] = options
        if think is not None:
            body["think"] = think
        if fmt is not None:
            body["format"] = fmt
        if keep_alive:
            body["keep_alive"] = keep_alive
        return await self._request("POST", "/api/chat", body)

    async def chat_stream(
        self, model: str, messages: list[dict[str, str]], *, options: dict[str, Any] | None = None,
        think: bool | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        body: dict[str, Any] = {"model": model, "messages": messages, "stream": True}
        if options:
            body["options"] = options
        if think is not None:
            body["think"] = think
        async for event in self._stream("/api/chat", body):
            yield event

    async def embed(self, model: str, inputs: list[str]) -> list[list[float]]:
        data = await self._request("POST", "/api/embed", {"model": model, "input": inputs})
        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(inputs):
            raise OllamaError("resposta de embeddings inconsistente")
        return embeddings

    # ------------------------------------------------- administração (privilegiada)

    async def pull(self, model: str) -> AsyncIterator[dict[str, Any]]:
        async for event in self._stream("/api/pull", {"model": model, "stream": True}):
            yield event

    async def create(
        self, name: str, base: str, system: str, parameters: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]:
        body = {"model": name, "from": base, "system": system, "parameters": parameters, "stream": True}
        async for event in self._stream("/api/create", body):
            yield event

    async def delete(self, model: str) -> None:
        await self._request("DELETE", "/api/delete", {"model": model})


def _err(resp: httpx.Response) -> str:
    try:
        return str(resp.json().get("error", ""))[:200]
    except (ValueError, AttributeError):
        return ""
