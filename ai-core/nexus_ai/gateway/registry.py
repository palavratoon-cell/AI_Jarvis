"""Configuração declarativa de provedores e modelos (JSON)."""
from __future__ import annotations

import json
import os
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from nexus_ai.config import ConfigurationError


class ModelSpec(BaseModel):
    id: str
    specialties: list[str] = Field(default_factory=lambda: ["general"])
    context_window: int | None = None
    think: bool | None = None  # apenas Ollama: False desativa o raciocínio estendido (mais rápido em CPU)
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0
    daily_token_budget: int | None = None


class ProviderSpec(BaseModel):
    name: str
    kind: Literal["openai_compat", "anthropic", "ollama"]
    base_url: str
    privacy: Literal["local", "external"]
    priority: int = 100
    api_key_env: str | None = None
    models: list[ModelSpec]

    @field_validator("base_url")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("base_url deve iniciar com http:// ou https://")
        return v.rstrip("/")


class GatewayConfig(BaseModel):
    providers: list[ProviderSpec] = Field(default_factory=list)


class ActiveProvider(BaseModel):
    spec: ProviderSpec
    api_key: str | None = None
    enabled: bool = True
    disabled_reason: str | None = None


def load_gateway_config(path: str | None) -> GatewayConfig:
    if not path:
        return GatewayConfig()
    if not os.path.isfile(path):
        raise ConfigurationError(f"Arquivo de modelos não encontrado: {path}")
    with open(path, encoding="utf-8") as fh:
        try:
            return GatewayConfig.model_validate(json.load(fh))
        except (ValueError, json.JSONDecodeError) as exc:
            raise ConfigurationError(f"Configuração de modelos inválida: {exc}") from exc


def activate(config: GatewayConfig, env: dict[str, str] | None = None) -> list[ActiveProvider]:
    env = os.environ if env is None else env
    names = [p.name for p in config.providers]
    if len(names) != len(set(names)):
        raise ConfigurationError("Nomes de provedores duplicados")
    active: list[ActiveProvider] = []
    for spec in config.providers:
        key = None
        if spec.api_key_env:
            key = env.get(spec.api_key_env) or None
            if not key:
                active.append(ActiveProvider(spec=spec, enabled=False,
                                             disabled_reason=f"variável {spec.api_key_env} não definida"))
                continue
        active.append(ActiveProvider(spec=spec, api_key=key))
    return active
