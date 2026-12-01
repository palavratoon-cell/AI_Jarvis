from __future__ import annotations

import hmac
from typing import Annotated, Literal

from fastapi import Header, HTTPException, Request
from pydantic import BaseModel, Field, model_validator

MODE_IDS = Literal["assistant", "specialist", "deep_research", "engineering", "development",
                   "simulation", "council", "learning", "audit", "innovation"]


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    mode: MODE_IDS = "assistant"
    agent_id: str | None = None
    pack: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,60}$")
    messages: list[ChatMessage] = Field(min_length=1, max_length=100)
    max_output_tokens: int = Field(default=1024, ge=1)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    require_local: bool = False

    @model_validator(mode="after")
    def _last_is_user(self) -> "ChatRequest":
        if self.messages[-1].role != "user":
            raise ValueError("a última mensagem deve ter role=user")
        return self


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    estimated: bool


class ChatResponse(BaseModel):
    message: ChatMessage
    agent_id: str
    mode: str
    provider: str
    model: str
    usage: Usage
    latency_ms: int
    cached: bool
    redactions: list[str]
    evidence_status: str
    notice: str


async def require_service_token(
    request: Request,
    x_service_token: Annotated[str | None, Header()] = None,
) -> None:
    expected: str = request.app.state.settings.service_token
    if not x_service_token or not hmac.compare_digest(x_service_token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="token de serviço inválido")
