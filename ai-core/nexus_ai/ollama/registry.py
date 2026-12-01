"""NEXUS Model Registry: catálogo, perfis e planejamento de instalação."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from nexus_ai.ollama.hardware import Hardware

PROFILE_ORDER = ["LIGHT", "STANDARD", "PROFESSIONAL", "ENTERPRISE"]
ROLE_ORDER = ["primary", "embedding", "coding", "science", "vision", "reasoning"]
REQUIRED_ROLES = ("primary", "embedding")
ENV_ROLE_OVERRIDES = {
    "primary": "OLLAMA_PRIMARY_MODEL", "embedding": "OLLAMA_EMBEDDING_MODEL", "coding": "OLLAMA_CODING_MODEL",
    "science": "OLLAMA_SCIENCE_MODEL", "vision": "OLLAMA_VISION_MODEL", "reasoning": "OLLAMA_REASONING_MODEL",
}


class RegistryError(Exception):
    pass


class ModelEntry(BaseModel):
    id: str
    name: str
    vendor: str
    role: str
    specialties: list[str]
    modalities: list[str]
    quantization: str
    size_gb: float
    min_ram_gb: float
    license: str
    tools: bool
    structured_output: bool
    notes: str = ""


class Runtime(BaseModel):
    num_ctx: int
    num_parallel: int
    max_loaded_models: int
    keep_alive: str


class Profile(BaseModel):
    description: str
    min_ram_gb: float
    min_vram_gb: float
    eligibility: Literal["ram_only", "ram_or_vram", "ram_and_vram"]
    models: dict[str, list[str]]
    runtime: Runtime


class Planning(BaseModel):
    ram_overhead_factor: float
    ram_context_overhead_gb: float
    os_reserve_gb: float
    disk_safety_factor: float
    disk_margin_gb: float


class Registry(BaseModel):
    ollama: dict[str, str]
    models: list[ModelEntry]
    profiles: dict[str, Profile]
    planning: Planning
    by_id: dict[str, ModelEntry] = Field(default_factory=dict, exclude=True)

    def model(self, model_id: str) -> ModelEntry:
        try:
            return self.by_id[model_id]
        except KeyError as exc:
            raise RegistryError(f"modelo '{model_id}' não consta no NEXUS Model Registry") from exc


def ollama_data_dir() -> Path:
    env = os.environ.get("NEXUS_OLLAMA_DATA_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[3] / "ollama"


def load_registry(path: Path | None = None) -> Registry:
    path = path or ollama_data_dir() / "model-registry" / "models.json"
    if not path.is_file():
        raise RegistryError(f"registry não encontrado: {path}")
    try:
        reg = Registry.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, json.JSONDecodeError) as exc:
        raise RegistryError(f"registry inválido: {exc}") from exc
    reg.by_id = {m.id: m for m in reg.models}
    for pname, prof in reg.profiles.items():
        for ids in prof.models.values():
            for mid in ids:
                if mid not in reg.by_id:
                    raise RegistryError(f"perfil {pname} referencia modelo inexistente: {mid}")
    return reg


# ---------------------------------------------------------------- elegibilidade


def eligible(hw: Hardware, prof: Profile) -> bool:
    ram, vram = hw.ram_total_gb, hw.usable_vram_gb
    if prof.eligibility == "ram_only":
        return ram >= prof.min_ram_gb
    if prof.eligibility == "ram_and_vram":
        return ram >= prof.min_ram_gb and vram >= prof.min_vram_gb
    return ram >= prof.min_ram_gb or (vram >= prof.min_vram_gb and ram >= 8)


def recommend_profile(hw: Hardware, reg: Registry) -> str | None:
    best = None
    for name in PROFILE_ORDER:
        if eligible(hw, reg.profiles[name]):
            best = name
    return best


def required_memory_gb(model: ModelEntry, reg: Registry) -> float:
    """Memória estimada para executar (pesos + contexto + reserva do SO).

    Heurística conservadora, não apenas o tamanho do arquivo; calibrar com /api/ps.
    """
    p = reg.planning
    estimate = model.size_gb * p.ram_overhead_factor + p.ram_context_overhead_gb + p.os_reserve_gb
    return round(max(model.min_ram_gb, estimate), 2)


def fits_memory(hw: Hardware, model: ModelEntry, reg: Registry) -> bool:
    return hw.ram_total_gb >= required_memory_gb(model, reg)


# ------------------------------------------------------------------- plano


@dataclass
class PlanItem:
    role: str
    model_id: str
    size_gb: float
    status: str  # installed | to_install | skipped
    reason: str = ""


@dataclass
class Plan:
    profile: str
    items: list[PlanItem] = field(default_factory=list)
    ollama_reserve_gb: float = 0.0
    disk_free_gb: float = 0.0
    ok: bool = True
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def models_to_install(self) -> list[str]:
        return [i.model_id for i in self.items if i.status == "to_install"]

    def model_for_role(self, role: str) -> str | None:
        for i in self.items:
            if i.role == role and i.status in ("installed", "to_install"):
                return i.model_id
        return None


OLLAMA_RUNTIME_RESERVE_GB = 4.5  # estimativa: instalador (~1,9 GB) + instalação; ajustar com medição real


def build_plan(
    hw: Hardware, reg: Registry, profile: str, installed: dict[str, int] | None = None,
    env: dict[str, str] | None = None,
) -> Plan:
    if profile not in reg.profiles:
        raise RegistryError(f"perfil desconhecido: {profile}")
    env = os.environ if env is None else env
    installed = installed or {}
    prof = reg.profiles[profile]
    plan = Plan(profile=profile, disk_free_gb=hw.disk_free_gb)
    if not eligible(hw, prof):
        plan.warnings.append(f"hardware abaixo do mínimo do perfil {profile} "
                             f"(RAM {hw.ram_total_gb} GB, VRAM utilizável {hw.usable_vram_gb} GB)")
    if hw.ollama_path is None and not installed:
        plan.ollama_reserve_gb = OLLAMA_RUNTIME_RESERVE_GB
    remaining = hw.disk_free_gb - reg.planning.disk_margin_gb - plan.ollama_reserve_gb

    for role in ROLE_ORDER:
        candidates = prof.models.get(role)
        if not candidates:
            continue
        override = (env.get(ENV_ROLE_OVERRIDES[role]) or "").strip()
        if override:
            reg.model(override)
            candidates = [override]
        chosen: ModelEntry | None = None
        reasons: list[str] = []
        for cid in candidates:
            m = reg.model(cid)
            if not fits_memory(hw, m, reg):
                reasons.append(f"{cid}: RAM insuficiente (precisa ~{required_memory_gb(m, reg)} GB, há {hw.ram_total_gb} GB)")
                continue
            chosen = m
            break
        if chosen is None:
            plan.items.append(PlanItem(role, candidates[0], reg.model(candidates[0]).size_gb, "skipped", "; ".join(reasons)))
            continue
        if chosen.id in installed:
            plan.items.append(PlanItem(role, chosen.id, chosen.size_gb, "installed", "já instalado"))
            continue
        need = chosen.size_gb * reg.planning.disk_safety_factor
        if need > remaining:
            plan.items.append(PlanItem(role, chosen.id, chosen.size_gb, "skipped",
                                       f"espaço em disco insuficiente (precisa ~{need:.1f} GB, restam ~{max(remaining, 0):.1f} GB "
                                       f"após margem/reserva)"))
            continue
        remaining -= need
        plan.items.append(PlanItem(role, chosen.id, chosen.size_gb, "to_install", "será baixado"))

    for role in REQUIRED_ROLES:
        if prof.models.get(role) and plan.model_for_role(role) is None:
            plan.ok = False
            plan.warnings.append(f"modelo obrigatório do papel '{role}' não pode ser instalado neste ambiente")
    return plan
