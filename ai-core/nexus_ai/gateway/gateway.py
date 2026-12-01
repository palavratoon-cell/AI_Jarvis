"""NEXUS Model Gateway: seleção por especialidade, fallback, cache, limites e proteção de dados."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

import httpx

from nexus_ai.config import Settings
from nexus_ai.gateway import providers as prov
from nexus_ai.gateway.cache import TTLCache
from nexus_ai.gateway.redaction import redact
from nexus_ai.gateway.registry import ActiveProvider, ModelSpec


class NoProviderAvailable(Exception):
    pass


class AllProvidersFailed(Exception):
    def __init__(self, attempts: list[str]) -> None:
        super().__init__("todos os provedores candidatos falharam")
        self.attempts = attempts


@dataclass
class GatewayRequest:
    system: str
    messages: list[dict[str, str]]
    specialty: str = "general"
    require_local: bool = False
    max_tokens: int = 1024
    temperature: float = 0.2


@dataclass
class GatewayResult:
    text: str
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    usage_estimated: bool
    cost_usd: float
    latency_ms: int
    cached: bool
    redactions: list[str]
    attempts: list[str] = field(default_factory=list)


@dataclass
class _Metrics:
    requests: int = 0
    failures: int = 0
    cache_hits: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms_total: int = 0


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class ModelGateway:
    def __init__(
        self,
        providers: list[ActiveProvider],
        settings: Settings,
        http_client: httpx.AsyncClient,
        clock: Callable[[], float] = time.monotonic,
        today: Callable[[], str] = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    ) -> None:
        self._providers = providers
        self._settings = settings
        self._client = http_client
        self._clock = clock
        self._today = today
        self._cache: TTLCache[GatewayResult] = TTLCache(settings.cache_ttl_seconds, settings.cache_max_entries, clock)
        self._metrics: dict[tuple[str, str], _Metrics] = {}
        self._failures: dict[str, int] = {}
        self._open_until: dict[str, float] = {}
        self._budget: dict[tuple[str, str, str], int] = {}

    # ---- consulta -------------------------------------------------------
    def describe(self) -> list[dict]:
        return [
            {
                "provider": p.spec.name, "kind": p.spec.kind, "privacy": p.spec.privacy,
                "priority": p.spec.priority, "enabled": p.enabled, "disabled_reason": p.disabled_reason,
                "circuit_open": self._open_until.get(p.spec.name, 0) > self._clock(),
                "models": [m.model_dump() for m in p.spec.models],
            }
            for p in self._providers
        ]

    def has_enabled_models(self) -> bool:
        return any(p.enabled and p.spec.models for p in self._providers)

    def metrics(self) -> list[dict]:
        out = []
        for (prov_name, model), m in sorted(self._metrics.items()):
            out.append({
                "provider": prov_name, "model": model, "requests": m.requests, "failures": m.failures,
                "cache_hits": m.cache_hits, "prompt_tokens": m.prompt_tokens,
                "completion_tokens": m.completion_tokens, "cost_usd": round(m.cost_usd, 6),
                "avg_latency_ms": int(m.latency_ms_total / m.requests) if m.requests else 0,
            })
        return out

    # ---- seleção --------------------------------------------------------
    def _candidates(self, req: GatewayRequest) -> list[tuple[ActiveProvider, ModelSpec]]:
        now = self._clock()
        day = self._today()
        cands: list[tuple[int, int, ActiveProvider, ModelSpec]] = []
        for p in self._providers:
            if not p.enabled or self._open_until.get(p.spec.name, 0) > now:
                continue
            if req.require_local and p.spec.privacy != "local":
                continue
            for m in p.spec.models:
                if m.daily_token_budget is not None and \
                        self._budget.get((p.spec.name, m.id, day), 0) >= m.daily_token_budget:
                    continue
                match = 0 if req.specialty in m.specialties else 1
                cands.append((match, p.spec.priority, p, m))
        cands.sort(key=lambda c: (c[0], c[1]))
        return [(p, m) for _, _, p, m in cands]

    # ---- execução -------------------------------------------------------
    async def chat(self, req: GatewayRequest) -> GatewayResult:
        max_tokens = min(req.max_tokens, self._settings.max_output_tokens_cap)
        cands = self._candidates(req)
        if not cands:
            raise NoProviderAvailable("nenhum modelo disponível para os requisitos informados")

        attempts: list[str] = []
        for provider, model in cands:
            name = provider.spec.name
            messages = req.messages
            redactions: list[str] = []
            if provider.spec.privacy == "external":
                messages = []
                for msg in req.messages:
                    clean, found = redact(msg["content"])
                    messages.append({"role": msg["role"], "content": clean})
                    redactions += [f for f in found if f not in redactions]

            key = self._cache_key(name, model.id, req.system, messages, max_tokens, req.temperature)
            metrics = self._metrics.setdefault((name, model.id), _Metrics())
            if req.temperature == 0:
                hit = self._cache.get(key)
                if hit is not None:
                    metrics.cache_hits += 1
                    return GatewayResult(**{**hit.__dict__, "cached": True, "latency_ms": 0,
                                            "attempts": attempts.copy()})

            started = self._clock()
            try:
                resp = await prov.complete(self._client, provider, model.id, req.system, messages,
                                           max_tokens, req.temperature, think=model.think)
            except prov.ProviderError as exc:
                metrics.failures += 1
                attempts.append(f"{name}/{model.id}: {exc}")
                self._register_failure(name)
                continue

            self._failures[name] = 0
            latency = int((self._clock() - started) * 1000)
            estimated = resp.prompt_tokens is None or resp.completion_tokens is None
            p_tok = resp.prompt_tokens if resp.prompt_tokens is not None else \
                _estimate_tokens(req.system + "".join(m["content"] for m in messages))
            c_tok = resp.completion_tokens if resp.completion_tokens is not None else _estimate_tokens(resp.text)
            cost = p_tok / 1000 * model.cost_per_1k_input + c_tok / 1000 * model.cost_per_1k_output

            metrics.requests += 1
            metrics.prompt_tokens += p_tok
            metrics.completion_tokens += c_tok
            metrics.cost_usd += cost
            metrics.latency_ms_total += latency
            bkey = (name, model.id, self._today())
            self._budget[bkey] = self._budget.get(bkey, 0) + p_tok + c_tok

            result = GatewayResult(resp.text, name, model.id, p_tok, c_tok, estimated, cost, latency,
                                   False, redactions, attempts.copy())
            if req.temperature == 0:
                self._cache.put(key, result)
            return result

        raise AllProvidersFailed(attempts)

    def _register_failure(self, provider_name: str) -> None:
        count = self._failures.get(provider_name, 0) + 1
        self._failures[provider_name] = count
        if count >= self._settings.provider_failure_threshold:
            self._open_until[provider_name] = self._clock() + self._settings.provider_cooldown_seconds
            self._failures[provider_name] = 0

    @staticmethod
    def _cache_key(provider: str, model: str, system: str, messages: list[dict[str, str]],
                   max_tokens: int, temperature: float) -> str:
        raw = json.dumps([provider, model, system, messages, max_tokens, temperature], sort_keys=True,
                         ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
