"""Pacotes de inteligência: especialistas por segmento sobre os modelos locais (Modelfile)."""
from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from nexus_ai.ollama.registry import Profile, Registry, RegistryError, ollama_data_dir


class Source(BaseModel):
    name: str
    url: str


class Pack(BaseModel):
    id: str
    title: str
    base_role: str
    temperature: float
    critical: bool
    topics: list[str]
    instructions: str
    sources: list[Source]

    @property
    def model_name(self) -> str:
        return f"nexus-{self.id}"


class PackFile(BaseModel):
    common_rules: str
    critical_rule: str
    packs: list[Pack]

    def get(self, pack_id: str) -> Pack:
        for p in self.packs:
            if p.id == pack_id:
                return p
        raise RegistryError(f"pacote desconhecido: {pack_id}")


def load_packs(path: Path | None = None) -> PackFile:
    path = path or ollama_data_dir() / "packs" / "packs.json"
    if not path.is_file():
        raise RegistryError(f"arquivo de pacotes não encontrado: {path}")
    try:
        pf = PackFile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, json.JSONDecodeError) as exc:
        raise RegistryError(f"pacotes inválidos: {exc}") from exc
    ids = [p.id for p in pf.packs]
    if len(ids) != len(set(ids)):
        raise RegistryError("ids de pacotes duplicados")
    return pf


def system_prompt(pf: PackFile, pack: Pack) -> str:
    parts = [pack.instructions, pf.common_rules]
    if pack.critical:
        parts.append(pf.critical_rule)
    return "\n\n".join(parts)


def installed_role_models(reg: Registry, profile: Profile, installed: set[str]) -> dict[str, str]:
    """Para cada papel do perfil, o primeiro candidato já instalado."""
    out: dict[str, str] = {}
    for role, candidates in profile.models.items():
        for cid in candidates:
            if cid in installed and cid in reg.by_id:
                out[role] = cid
                break
    return out


def resolve_base(pack: Pack, role_models: dict[str, str]) -> str | None:
    """Modelo do papel preferido do pacote; se ausente, cai para o modelo principal."""
    return role_models.get(pack.base_role) or role_models.get("primary")


def parameters(pack: Pack, num_ctx: int) -> dict[str, float | int]:
    return {"temperature": pack.temperature, "num_ctx": num_ctx}


def render_modelfile(pack: Pack, base: str, system: str, params: dict[str, float | int]) -> str:
    if '"""' in system:
        raise RegistryError(f"prompt do pacote {pack.id} contém aspas triplas")
    lines = [f"# Gerado por NEXUS ({pack.title}). Não edite à mão: altere ollama/packs/packs.json.",
             f"FROM {base}"]
    lines += [f"PARAMETER {k} {v}" for k, v in params.items()]
    lines.append(f'SYSTEM """{system}"""')
    return "\n".join(lines) + "\n"
