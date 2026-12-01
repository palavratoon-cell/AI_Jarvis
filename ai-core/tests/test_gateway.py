from __future__ import annotations

import asyncio

import httpx
import pytest

from nexus_ai.config import Settings
from nexus_ai.gateway.gateway import (AllProvidersFailed, GatewayRequest, NoProviderAvailable)
from nexus_ai.gateway.registry import ModelSpec
from tests.conftest import (TOKEN, body_of, build_gateway, external_provider, local_provider, ollama_ok,
                            openai_ok)


def run(coro):
    return asyncio.run(coro)


def req(**kw) -> GatewayRequest:
    base = dict(system="sys", messages=[{"role": "user", "content": "oi"}])
    base.update(kw)
    return GatewayRequest(**base)


def test_routes_by_specialty_before_priority():
    calls = []

    def handler(r: httpx.Request) -> httpx.Response:
        calls.append(str(r.url))
        return openai_ok()

    gw = build_gateway([local_provider(), external_provider()], handler)
    result = run(gw.chat(req(specialty="math")))
    assert result.provider == "ext" and result.model == "ext-model"


def test_uses_priority_when_specialty_ties():
    gw = build_gateway([external_provider(), local_provider()],
                       lambda r: ollama_ok() if "ollama" in str(r.url) else openai_ok())
    assert run(gw.chat(req(specialty="general"))).provider == "local"


def test_fallback_on_failure():
    def handler(r: httpx.Request) -> httpx.Response:
        if "ollama" in str(r.url):
            return httpx.Response(500)
        return openai_ok("fallback")

    gw = build_gateway([local_provider(), external_provider()], handler)
    result = run(gw.chat(req()))
    assert result.provider == "ext" and result.text == "fallback"
    assert result.attempts and "HTTP 500" in result.attempts[0]
    assert any(m["provider"] == "local" and m["failures"] == 1 for m in gw.metrics())


def test_all_providers_failed():
    gw = build_gateway([local_provider()], lambda r: httpx.Response(503))
    with pytest.raises(AllProvidersFailed) as exc:
        run(gw.chat(req()))
    assert exc.value.attempts


def test_no_provider_when_require_local_and_only_external():
    gw = build_gateway([external_provider()], lambda r: openai_ok())
    with pytest.raises(NoProviderAvailable):
        run(gw.chat(req(require_local=True)))


def test_provider_without_api_key_is_disabled():
    from nexus_ai.gateway.registry import GatewayConfig, activate
    active = activate(GatewayConfig(providers=[external_provider()]), env={})
    assert not active[0].enabled and "EXT_KEY" in active[0].disabled_reason


def test_external_gets_redacted_local_does_not():
    seen = {}

    def handler(r: httpx.Request) -> httpx.Response:
        seen["ext" if "ext.test" in str(r.url) else "local"] = body_of(r)
        return openai_ok() if "ext.test" in str(r.url) else ollama_ok()

    msgs = [{"role": "user", "content": "meu email é joao@example.com"}]
    gw = build_gateway([external_provider(), local_provider()], handler)
    r1 = run(gw.chat(req(messages=msgs, specialty="math")))
    assert r1.redactions == ["email"]
    assert "joao@example.com" not in str(seen["ext"]) and "[REDACTED:email]" in str(seen["ext"])
    assert "Authorization" not in str(seen["ext"])

    r2 = run(gw.chat(req(messages=msgs, specialty="general")))
    assert r2.provider == "local" and r2.redactions == []
    assert "joao@example.com" in str(seen["local"])


def test_cache_only_at_temperature_zero():
    count = [0]

    def handler(r: httpx.Request) -> httpx.Response:
        count[0] += 1
        return ollama_ok()

    gw = build_gateway([local_provider()], handler)
    run(gw.chat(req(temperature=0.0)))
    hit = run(gw.chat(req(temperature=0.0)))
    assert hit.cached and count[0] == 1
    run(gw.chat(req(temperature=0.5)))
    run(gw.chat(req(temperature=0.5)))
    assert count[0] == 3


def test_circuit_breaker_opens_after_threshold_then_recovers():
    now = [0.0]
    state = {"fail": True}

    def handler(r: httpx.Request) -> httpx.Response:
        return httpx.Response(500) if state["fail"] else ollama_ok()

    settings = Settings(service_token=TOKEN, provider_failure_threshold=2, provider_cooldown_seconds=30)
    gw = build_gateway([local_provider()], handler, settings=settings, clock=lambda: now[0])
    for _ in range(2):
        with pytest.raises(AllProvidersFailed):
            run(gw.chat(req()))
    with pytest.raises(NoProviderAvailable):
        run(gw.chat(req()))
    assert gw.describe()[0]["circuit_open"] is True
    now[0] = 31
    state["fail"] = False
    assert run(gw.chat(req())).text == "olá"


def test_daily_budget_blocks_model():
    models = [ModelSpec(id="m", daily_token_budget=20)]
    gw = build_gateway([local_provider(models=models)], lambda r: ollama_ok(prompt=10, completion=10))
    run(gw.chat(req()))
    with pytest.raises(NoProviderAvailable):
        run(gw.chat(req()))


def test_budget_resets_next_day():
    day = ["2026-01-01"]
    models = [ModelSpec(id="m", daily_token_budget=20)]
    gw = build_gateway([local_provider(models=models)], lambda r: ollama_ok(prompt=10, completion=10),
                       today=lambda: day[0])
    run(gw.chat(req()))
    day[0] = "2026-01-02"
    assert run(gw.chat(req())).text == "olá"


def test_cost_and_metrics():
    gw = build_gateway([external_provider()], lambda r: openai_ok(prompt=1000, completion=500))
    result = run(gw.chat(req()))
    assert result.cost_usd == pytest.approx(1.0 + 1.0)  # 1k*1.0 + 0.5k*2.0
    m = gw.metrics()[0]
    assert m["prompt_tokens"] == 1000 and m["completion_tokens"] == 500 and m["requests"] == 1


def test_usage_estimated_when_provider_omits_it():
    gw = build_gateway([local_provider()], lambda r: httpx.Response(200, json={"message": {"content": "abcdefgh"}}))
    result = run(gw.chat(req()))
    assert result.usage_estimated and result.completion_tokens == 2


def test_max_tokens_capped_by_settings():
    seen = {}

    def handler(r: httpx.Request) -> httpx.Response:
        seen.update(body_of(r))
        return ollama_ok()

    settings = Settings(service_token=TOKEN, max_output_tokens_cap=100)
    gw = build_gateway([local_provider()], handler, settings=settings)
    run(gw.chat(req(max_tokens=9999)))
    assert seen["options"]["num_predict"] == 100


def test_malformed_provider_response_is_failure():
    gw = build_gateway([local_provider()], lambda r: httpx.Response(200, json={"unexpected": True}))
    with pytest.raises(AllProvidersFailed):
        run(gw.chat(req()))


def test_anthropic_protocol():
    from nexus_ai.gateway.registry import ProviderSpec, GatewayConfig, activate
    seen = {}

    def handler(r: httpx.Request) -> httpx.Response:
        seen["url"] = str(r.url)
        seen["key"] = r.headers.get("x-api-key")
        seen["body"] = body_of(r)
        return httpx.Response(200, json={"content": [{"type": "text", "text": "claude"}],
                                         "usage": {"input_tokens": 7, "output_tokens": 3}})

    spec = ProviderSpec(name="anth", kind="anthropic", base_url="https://api.anthropic.test", privacy="external",
                        api_key_env="EXT_KEY", models=[ModelSpec(id="c")])
    gw = build_gateway([spec], handler)
    result = run(gw.chat(req(temperature=1.7)))
    assert result.text == "claude" and result.prompt_tokens == 7
    assert seen["url"].endswith("/v1/messages") and seen["key"] == "secret-ext-key"
    assert seen["body"]["system"] == "sys" and seen["body"]["temperature"] == 1.0
