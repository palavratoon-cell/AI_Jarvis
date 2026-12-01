from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    service_token: str
    models_config_path: str | None = None
    cache_ttl_seconds: int = 300
    cache_max_entries: int = 512
    max_input_chars: int = 32000
    max_output_tokens_cap: int = 4096
    request_timeout_seconds: float = 120.0
    provider_failure_threshold: int = 3
    provider_cooldown_seconds: float = 30.0

    def __post_init__(self) -> None:
        if len(self.service_token) < 16:
            raise ConfigurationError("NEXUS_SERVICE_TOKEN deve ter ao menos 16 caracteres")

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.environ.get("NEXUS_SERVICE_TOKEN", "")
        if not token:
            raise ConfigurationError("NEXUS_SERVICE_TOKEN não definido")
        return cls(
            service_token=token,
            models_config_path=os.environ.get("NEXUS_MODELS_CONFIG") or None,
            cache_ttl_seconds=int(os.environ.get("NEXUS_CACHE_TTL_SECONDS", "300")),
            cache_max_entries=int(os.environ.get("NEXUS_CACHE_MAX_ENTRIES", "512")),
            max_input_chars=int(os.environ.get("NEXUS_MAX_INPUT_CHARS", "32000")),
            max_output_tokens_cap=int(os.environ.get("NEXUS_MAX_OUTPUT_TOKENS", "4096")),
            request_timeout_seconds=float(os.environ.get("NEXUS_REQUEST_TIMEOUT_SECONDS", "120")),
        )
