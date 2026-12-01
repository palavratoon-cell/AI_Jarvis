from __future__ import annotations

import json

import httpx
import pytest

from nexus_ai.ollama import packs as packs_mod
from nexus_ai.ollama.client import OllamaClient, OllamaError
from nexus_ai.ollama.hardware import Gpu, Hardware
from nexus_ai.ollama.registry import (
    RegistryError, build_plan, load_registry, recommend_profile, required_memory_gb,
)

from tests.conftest import local_provider, ollama_ok
from nexus_ai.gateway.registry import ModelSpec


@pytest.fixture
def anyio_backend():
    return "asyncio"


pytestmark = pytest.mark.anyio


def hw(ram=7.7, vram=0.0, disk=50.0, ollama="C:/ollama.exe") -> Hardware:
    gpus = [Gpu("NVIDIA Test", "nvidia", vram, True)] if vram else []
    return Hardware(os="t", arch="x", cpu_name="cpu", cores_logical=8, ram_total_gb=ram, ram_available_gb=ram,
                    gpus=gpus, disk_path="/", disk_free_gb=disk, disk_total_gb=500, ollama_path=ollama)


@pytest.fixture(scope="module")
def reg():
    return load_registry()


# ------------------------------------------------------------------ registry


def test_registry_is_consistent(reg):
    assert {"qwen3:8b", "qwen3-embedding:0.6b", "gpt-oss:20b", "deepseek-r1:8b", "qwen2.5-coder:7b", "gemma3:4b"} <= set(reg.by_id)
    assert reg.by_id["qwen3-embedding:0.6b"].role == "embedding"
    full = sum(m.size_gb for m in reg.models if m.id in reg.profiles["PROFESSIONAL"].models.get("reasoning", [])
               + sum(reg.profiles["PROFESSIONAL"].models.values(), []))
    assert 30 <= full <= 36  # ~33 GB do conjunto completo
    for prof in reg.profiles.values():  # embeddings nunca são o modelo de conversa
        assert all(reg.by_id[m].role != "embedding" for m in prof.models["primary"])


@pytest.mark.parametrize("ram,vram,expected", [
    (3, 0, None), (5, 0, "LIGHT"), (7.7, 0, "LIGHT"), (16, 0, "STANDARD"), (8, 8, "STANDARD"),
    (32, 0, "PROFESSIONAL"), (16, 16, "PROFESSIONAL"), (128, 24, "ENTERPRISE"), (128, 0, "PROFESSIONAL"),
])
def test_profile_recommendation(reg, ram, vram, expected):
    assert recommend_profile(hw(ram, vram), reg) == expected


def test_integrated_gpu_is_not_counted_as_vram(reg):
    h = hw(7.7)
    h.gpus = [Gpu("Intel UHD", "intel", 1.0, False)]
    assert h.usable_vram_gb == 0.0


def test_memory_requirement_is_more_than_file_size(reg):
    m = reg.by_id["qwen3:8b"]
    assert required_memory_gb(m, reg) > m.size_gb * 1.5


def test_plan_light_on_this_class_of_machine(reg):
    plan = build_plan(hw(7.7, disk=20), reg, "LIGHT", env={})
    assert plan.ok
    assert plan.model_for_role("primary") == "qwen3:4b"
    assert plan.model_for_role("embedding") == "qwen3-embedding:0.6b"
    assert set(plan.models_to_install()) == {"qwen3:4b", "qwen3-embedding:0.6b"}


def test_plan_falls_back_to_smaller_primary_when_ram_is_short(reg):
    plan = build_plan(hw(5.0, disk=20), reg, "LIGHT", env={})
    assert plan.model_for_role("primary") == "qwen3:1.7b"


def test_plan_blocks_when_disk_is_insufficient(reg):
    plan = build_plan(hw(7.7, disk=1.3, ollama=None), reg, "LIGHT", env={})
    assert not plan.ok
    assert plan.models_to_install() == []
    assert any("espaço" in i.reason for i in plan.items)
    assert plan.ollama_reserve_gb > 0


def test_plan_skips_already_installed_models(reg):
    plan = build_plan(hw(7.7, disk=20), reg, "LIGHT", installed={"qwen3:4b": 1, "qwen3-embedding:0.6b": 1}, env={})
    assert plan.models_to_install() == []
    assert {i.status for i in plan.items} == {"installed"}


def test_standard_profile_does_not_fit_small_ram(reg):
    plan = build_plan(hw(7.7, disk=50), reg, "STANDARD", env={})
    assert not plan.ok
    assert "RAM insuficiente" in plan.items[0].reason


def test_professional_skips_models_that_do_not_fit_but_keeps_required(reg):
    plan = build_plan(hw(16, disk=100), reg, "PROFESSIONAL", env={})
    by_role = {i.role: i for i in plan.items}
    assert by_role["primary"].status == "to_install"
    assert by_role["embedding"].status == "to_install"
    assert by_role["reasoning"].status == "skipped"  # gpt-oss:20b não cabe em 16 GB com margem


def test_env_override_and_unknown_model(reg):
    plan = build_plan(hw(7.7, disk=20), reg, "LIGHT", env={"OLLAMA_PRIMARY_MODEL": "qwen3:1.7b"})
    assert plan.model_for_role("primary") == "qwen3:1.7b"
    with pytest.raises(RegistryError):
        build_plan(hw(7.7, disk=20), reg, "LIGHT", env={"OLLAMA_PRIMARY_MODEL": "inexistente:1b"})


# --------------------------------------------------------------------- packs


EXPECTED_PACKS = {"software-engineering", "python-advanced", "java", "php", "angular", "vuejs", "nodejs",
                  "machine-learning", "data-engineering", "robotics", "quantum-engineering",
                  "aeronautical-engineering", "space-engineering"}


def test_all_requested_segments_have_a_pack():
    pf = packs_mod.load_packs()
    assert {p.id for p in pf.packs} == EXPECTED_PACKS
    for p in pf.packs:
        assert p.sources and all(s.url.startswith("https://") for s in p.sources)
        assert p.topics and p.instructions


def test_critical_packs_carry_professional_review_notice_and_modelfile_is_valid(reg):
    pf = packs_mod.load_packs()
    aero = pf.get("aeronautical-engineering")
    prompt = packs_mod.system_prompt(pf, aero)
    assert "revisão por profissional habilitado" in prompt
    assert "revisão por profissional habilitado" not in packs_mod.system_prompt(pf, pf.get("php"))
    text = packs_mod.render_modelfile(aero, "qwen3:4b", prompt, packs_mod.parameters(aero, 4096))
    assert text.startswith("# Gerado") and "FROM qwen3:4b" in text and "PARAMETER num_ctx 4096" in text
    assert text.count('"""') == 2


def test_pack_base_resolution_prefers_role_model_then_primary(reg):
    pf = packs_mod.load_packs()
    light = packs_mod.installed_role_models(reg, reg.profiles["LIGHT"], {"qwen3:4b", "qwen3-embedding:0.6b"})
    assert packs_mod.resolve_base(pf.get("python-advanced"), light) == "qwen3:4b"
    pro = packs_mod.installed_role_models(reg, reg.profiles["PROFESSIONAL"],
                                          {"qwen3:8b", "qwen2.5-coder:7b", "deepseek-r1:8b"})
    assert packs_mod.resolve_base(pf.get("python-advanced"), pro) == "qwen2.5-coder:7b"
    assert packs_mod.resolve_base(pf.get("quantum-engineering"), pro) == "deepseek-r1:8b"
    assert packs_mod.resolve_base(pf.get("robotics"), pro) == "qwen3:8b"
    assert packs_mod.resolve_base(pf.get("php"), {}) is None


# -------------------------------------------------------------------- cliente


def client_with(handler) -> OllamaClient:
    return OllamaClient("http://ollama.test:11434", retries=2, transport=httpx.MockTransport(handler))


async def test_client_reads_version_tags_and_embeds():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/version":
            return httpx.Response(200, json={"version": "0.40.19"})
        if req.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen3:4b", "size": 5}]})
        if req.url.path == "/api/embed":
            n = len(json.loads(req.content)["input"])
            return httpx.Response(200, json={"embeddings": [[0.1, 0.2]] * n})
        return httpx.Response(404)

    async with client_with(handler) as c:
        assert await c.version() == "0.40.19"
        assert list(await c.installed()) == ["qwen3:4b"]
        assert await c.embed("m", ["a", "b"]) == [[0.1, 0.2], [0.1, 0.2]]


async def test_client_rejects_inconsistent_embeddings_and_http_errors():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[1.0]]})
        return httpx.Response(500, json={"error": "falhou"})

    async with client_with(handler) as c:
        with pytest.raises(OllamaError, match="inconsistente"):
            await c.embed("m", ["a", "b"])
        with pytest.raises(OllamaError, match="HTTP 500"):
            await c.version()


async def test_client_retries_only_connection_failures():
    calls = {"n": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 3:
            raise httpx.ConnectError("recusada")
        return httpx.Response(200, json={"version": "x"})

    async with client_with(handler) as c:
        assert await c.version() == "x"
    assert calls["n"] == 3


async def test_client_unavailable_after_retries():
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("recusada")

    async with OllamaClient("http://x:1", retries=1, transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(OllamaError, match="indisponível"):
            await c.version()


async def test_pull_streams_progress_and_surfaces_errors():
    def ok(req: httpx.Request) -> httpx.Response:
        lines = [{"status": "pulling manifest"}, {"status": "pulling abc", "total": 10, "completed": 5},
                 {"status": "success"}]
        return httpx.Response(200, content="\n".join(json.dumps(x) for x in lines).encode())

    async with client_with(ok) as c:
        events = [e async for e in c.pull("qwen3:4b")]
    assert events[-1]["status"] == "success" and events[1]["completed"] == 5

    def bad(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=json.dumps({"error": "no space left on device"}).encode())

    async with client_with(bad) as c:
        with pytest.raises(OllamaError, match="no space"):
            _ = [e async for e in c.pull("x")]


async def test_chat_passes_think_and_options():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen.update(json.loads(req.content))
        return httpx.Response(200, json={"message": {"content": "ok"}})

    async with client_with(handler) as c:
        await c.chat("m", [{"role": "user", "content": "oi"}], options={"num_predict": 8}, think=False)
    assert seen["think"] is False and seen["options"] == {"num_predict": 8} and seen["stream"] is False


def test_client_rejects_bad_base_url():
    with pytest.raises(OllamaError):
        OllamaClient("ftp://x")


# ------------------------------------------------- integração gateway/pack/think


def test_pack_request_prefers_pack_model_and_think_flag_is_sent(make_client):
    bodies = []

    def handler(req: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(req.content))
        return ollama_ok("resp")

    models = [ModelSpec(id="qwen3:4b", specialties=["general", "code"], think=False),
              ModelSpec(id="nexus-python-advanced", specialties=["pack:python-advanced"], think=False)]
    c = make_client([local_provider(models)], handler)
    r = c.post("/v1/chat", json={"mode": "assistant", "pack": "python-advanced",
                                 "messages": [{"role": "user", "content": "oi"}]})
    assert r.status_code == 200 and r.json()["model"] == "nexus-python-advanced"
    assert bodies[0]["think"] is False
    r = c.post("/v1/chat", json={"mode": "assistant", "messages": [{"role": "user", "content": "oi"}]})
    assert r.json()["model"] == "qwen3:4b"
    bad = c.post("/v1/chat", json={"mode": "assistant", "pack": "../x", "messages": [{"role": "user", "content": "oi"}]})
    assert bad.status_code == 422
