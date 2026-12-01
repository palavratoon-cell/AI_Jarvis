from __future__ import annotations

import json
from typing import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from nexus_ai.config import Settings
from nexus_ai.gateway.gateway import ModelGateway
from nexus_ai.gateway.registry import ActiveProvider, ModelSpec, ProviderSpec, activate, GatewayConfig
from nexus_ai.main import create_app

TOKEN = "test-service-token-123456"


def local_provider(models=None, priority=10, name="local") -> ProviderSpec:
    return ProviderSpec(name=name, kind="ollama", base_url="http://ollama.test", privacy="local",
                        priority=priority, models=models or [ModelSpec(id="llama-test", specialties=["general", "code"])])


def external_provider(models=None, priority=20, name="ext") -> ProviderSpec:
    return ProviderSpec(name=name, kind="openai_compat", base_url="https://api.ext.test/v1", privacy="external",
                        priority=priority, api_key_env="EXT_KEY",
                        models=models or [ModelSpec(id="ext-model", specialties=["general", "math"],
                                                    cost_per_1k_input=1.0, cost_per_1k_output=2.0)])


def build_gateway(specs: list[ProviderSpec], handler: Callable[[httpx.Request], httpx.Response],
                  settings: Settings | None = None, **kw) -> ModelGateway:
    settings = settings or Settings(service_token=TOKEN)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    providers = activate(GatewayConfig(providers=specs), env={"EXT_KEY": "secret-ext-key"})
    return ModelGateway(providers, settings, client, **kw)


def ollama_ok(text="olá", prompt=10, completion=5) -> httpx.Response:
    return httpx.Response(200, json={"message": {"role": "assistant", "content": text},
                                     "prompt_eval_count": prompt, "eval_count": completion})


def openai_ok(text="ext", prompt=100, completion=50) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}],
                                     "usage": {"prompt_tokens": prompt, "completion_tokens": completion}})


@pytest.fixture
def make_client():
    def _make(specs: list[ProviderSpec], handler, **kw) -> TestClient:
        gw = build_gateway(specs, handler, **kw)
        app = create_app(Settings(service_token=TOKEN), gw)
        c = TestClient(app, headers={"X-Service-Token": TOKEN})
        c.gateway = gw  # type: ignore[attr-defined]
        return c
    return _make


def body_of(request: httpx.Request) -> dict:
    return json.loads(request.content)
