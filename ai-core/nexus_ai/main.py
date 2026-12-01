from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from nexus_ai import __version__
from nexus_ai.agents_catalog import AGENTS, agent_to_dict, get_agent
from nexus_ai.config import Settings
from nexus_ai.gateway.gateway import (AllProvidersFailed, GatewayRequest, ModelGateway,
                                      NoProviderAvailable)
from nexus_ai.gateway.registry import activate, load_gateway_config
from nexus_ai.prompts import EVIDENCE_STATUS, MODES, NOTICE, build_system_prompt
from nexus_ai.schemas import ChatMessage, ChatRequest, ChatResponse, Usage, require_service_token

log = logging.getLogger("nexus_ai")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def create_app(settings: Settings | None = None, gateway: ModelGateway | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client: httpx.AsyncClient | None = None
        if gateway is None:
            client = httpx.AsyncClient(timeout=settings.request_timeout_seconds)
            providers = activate(load_gateway_config(settings.models_config_path))
            app.state.gateway = ModelGateway(providers, settings, client)
            for p in providers:
                if not p.enabled:
                    log.warning("provedor %s desabilitado: %s", p.spec.name, p.disabled_reason)
        try:
            yield
        finally:
            if client is not None:
                await client.aclose()

    app = FastAPI(title="NEXUS AI Core", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    if gateway is not None:
        app.state.gateway = gateway

    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"error": exc.code, "message": exc.message})

    @app.get("/health")
    async def health() -> dict:
        gw: ModelGateway = app.state.gateway
        return {"status": "ok", "version": __version__, "models_available": gw.has_enabled_models()}

    auth = [Depends(require_service_token)]

    @app.get("/v1/agents", dependencies=auth)
    async def agents() -> list[dict]:
        return [agent_to_dict(a) for a in AGENTS]

    @app.get("/v1/modes", dependencies=auth)
    async def modes() -> list[dict]:
        return [{"id": m.id, "label": m.label, "default_agent": m.default_agent,
                 "available": m.available, "phase": m.phase} for m in MODES.values()]

    @app.get("/v1/models", dependencies=auth)
    async def models() -> list[dict]:
        return app.state.gateway.describe()

    @app.get("/v1/metrics", dependencies=auth)
    async def metrics() -> list[dict]:
        return app.state.gateway.metrics()

    @app.post("/v1/chat", response_model=ChatResponse, dependencies=auth)
    async def chat(body: ChatRequest) -> ChatResponse:
        mode = MODES[body.mode]
        if not mode.available:
            raise ApiError(501, "mode_not_available", f"Modo '{mode.label}' indisponível: {mode.guidance}")
        if body.mode == "specialist" and not body.agent_id:
            raise ApiError(422, "agent_required", "O modo especialista exige agent_id")

        agent = get_agent(body.agent_id or mode.default_agent)
        if agent is None:
            raise ApiError(404, "agent_not_found", "Agente inexistente")
        if agent.phase_available > 1:
            raise ApiError(501, "agent_not_available",
                           f"{agent.name} estará disponível na Fase {agent.phase_available}")

        if sum(len(m.content) for m in body.messages) > settings.max_input_chars:
            raise ApiError(413, "input_too_large", "Entrada excede o limite permitido")

        gw: ModelGateway = app.state.gateway
        req = GatewayRequest(
            system=build_system_prompt(agent, mode),
            messages=[m.model_dump() for m in body.messages],
            specialty=f"pack:{body.pack}" if body.pack else agent.model_specialty,
            require_local=body.require_local,
            max_tokens=min(body.max_output_tokens, agent.limits["max_output_tokens"]),
            temperature=body.temperature,
        )
        try:
            result = await gw.chat(req)
        except NoProviderAvailable as exc:
            raise ApiError(503, "no_provider_available", str(exc)) from exc
        except AllProvidersFailed as exc:
            log.error("falha em todos os provedores: %s", exc.attempts)
            raise ApiError(502, "all_providers_failed", "Todos os provedores de modelo falharam") from exc

        return ChatResponse(
            message=ChatMessage(role="assistant", content=result.text),
            agent_id=agent.id, mode=body.mode, provider=result.provider, model=result.model,
            usage=Usage(prompt_tokens=result.prompt_tokens, completion_tokens=result.completion_tokens,
                        cost_usd=result.cost_usd, estimated=result.usage_estimated),
            latency_ms=result.latency_ms, cached=result.cached, redactions=result.redactions,
            evidence_status=EVIDENCE_STATUS, notice=NOTICE,
        )

    return app


def app_factory() -> FastAPI:
    """Entrada para `uvicorn nexus_ai.main:app_factory --factory`."""
    return create_app()
