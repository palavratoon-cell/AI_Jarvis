"""CLI operacional da inteligência local.

python -m nexus_ai.ollama.cli check|plan|pull|packs|validate|gen-config|status
Saída em texto (pt-BR); códigos de saída != 0 em falha, para uso pelos scripts de bootstrap.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from nexus_ai.ollama import packs as packs_mod
from nexus_ai.ollama.client import OllamaClient, OllamaError
from nexus_ai.ollama.hardware import Hardware, detect_hardware
from nexus_ai.ollama.registry import (
    Plan, Registry, RegistryError, build_plan, load_registry, ollama_data_dir, recommend_profile,
)

DEFAULT_URL = "http://localhost:11434"
PULL_ATTEMPTS = 6
OK, FAIL, SKIP = "PASSOU", "FALHOU", "NAO_EXECUTADO"


def _client(args: argparse.Namespace) -> OllamaClient:
    url = args.base_url or os.environ.get("OLLAMA_BASE_URL") or DEFAULT_URL
    return OllamaClient(url, timeout=args.timeout, retries=args.retries)


def _resolve_profile(args: argparse.Namespace, hw: Hardware, reg: Registry) -> str:
    wanted = (args.profile or os.environ.get("NEXUS_INSTALL_PROFILE") or "AUTO").upper()
    if wanted == "AUTO":
        rec = recommend_profile(hw, reg)
        if rec is None:
            raise RegistryError("hardware abaixo do mínimo de qualquer perfil (RAM insuficiente)")
        return rec
    if wanted not in reg.profiles:
        raise RegistryError(f"perfil inválido: {wanted} (use {', '.join(reg.profiles)} ou AUTO)")
    return wanted


def _print_hw(hw: Hardware) -> None:
    print(f"Sistema:     {hw.os} ({hw.arch})")
    print(f"CPU:         {hw.cpu_name} — {hw.cores_logical} threads")
    avail = "?" if hw.ram_available_gb is None else f"{hw.ram_available_gb:.1f}"
    print(f"RAM:         {hw.ram_total_gb:.1f} GB total, {avail} GB disponíveis agora")
    if hw.gpus:
        for g in hw.gpus:
            vram = "VRAM n/d" if g.vram_gb is None else f"{g.vram_gb:.1f} GB VRAM"
            use = "usável pelo Ollama" if g.usable_for_inference else "NÃO usada para inferência"
            print(f"GPU:         {g.name} [{g.vendor}] {vram} — {use}. {g.note}")
    else:
        print("GPU:         nenhuma detectada (execução em CPU)")
    print(f"Disco:       {hw.disk_free_gb:.1f} GB livres de {hw.disk_total_gb:.1f} GB ({hw.disk_path})")
    print(f"Docker:      {'sim' if hw.docker else 'não'} | Compose: {'sim' if hw.docker_compose else 'não'}")
    print(f"Ollama:      {hw.ollama_path or 'não instalado'}")


def _print_plan(plan: Plan) -> None:
    print(f"Perfil: {plan.profile} | disco livre: {plan.disk_free_gb:.1f} GB"
          + (f" | reserva p/ instalar o Ollama: {plan.ollama_reserve_gb:.1f} GB" if plan.ollama_reserve_gb else ""))
    for i in plan.items:
        print(f"  [{i.status:<10}] {i.role:<10} {i.model_id:<24} ~{i.size_gb:>5.2f} GB  {i.reason}")
    for w in plan.warnings:
        print(f"  ! {w}")


async def _installed(client: OllamaClient) -> dict[str, int]:
    return {n: int(m.get("size", 0)) for n, m in (await client.installed()).items()}


# ------------------------------------------------------------------ comandos


async def cmd_check(args: argparse.Namespace) -> int:
    hw = detect_hardware(args.disk_path)
    reg = load_registry()
    rec = recommend_profile(hw, reg)
    if args.json:
        print(json.dumps({"hardware": hw.to_dict(), "recommended_profile": rec}, ensure_ascii=False, indent=2))
        return 0 if rec else 2
    _print_hw(hw)
    print(f"Perfil recomendado: {rec or 'NENHUM (hardware insuficiente)'}")
    return 0 if rec else 2


async def _plan_for(args: argparse.Namespace, hw: Hardware, reg: Registry) -> tuple[str, Plan, bool]:
    profile = _resolve_profile(args, hw, reg)
    reachable = True
    installed: dict[str, int] = {}
    try:
        async with _client(args) as c:
            installed = await _installed(c)
    except OllamaError:
        reachable = False
    return profile, build_plan(hw, reg, profile, installed), reachable


async def cmd_plan(args: argparse.Namespace) -> int:
    hw, reg = detect_hardware(args.disk_path), load_registry()
    profile, plan, reachable = await _plan_for(args, hw, reg)
    if args.json:
        print(json.dumps({"profile": profile, "ollama_reachable": reachable, **plan.to_dict()}, ensure_ascii=False, indent=2))
    else:
        if not reachable:
            print("(Ollama inacessível: o plano assume que nenhum modelo está instalado)")
        _print_plan(plan)
    return 0 if plan.ok else 2


async def cmd_pull(args: argparse.Namespace) -> int:
    hw, reg = detect_hardware(args.disk_path), load_registry()
    profile = _resolve_profile(args, hw, reg)
    async with _client(args) as c:
        try:
            print(f"Ollama {await c.version()} em {args.base_url or os.environ.get('OLLAMA_BASE_URL') or DEFAULT_URL}")
            installed = await _installed(c)
        except OllamaError as exc:
            print(f"ERRO: {exc}\nInstale/inicie o Ollama (scripts/install-ollama).", file=sys.stderr)
            return 3
        plan = build_plan(hw, reg, profile, installed)
        _print_plan(plan)
        todo = plan.models_to_install()
        if not plan.ok:
            print("Plano inviável: libere espaço/escolha outro perfil. Nada foi baixado.", file=sys.stderr)
            return 2
        if not todo:
            print("Nada a baixar: modelos do perfil já instalados.")
            return 0
        if not args.yes:
            print("Execução simulada (dry-run). Use --yes para baixar.")
            return 0
        if os.environ.get("OLLAMA_AUTO_DOWNLOAD_MODELS", "true").strip().lower() == "false":
            print("OLLAMA_AUTO_DOWNLOAD_MODELS=false: download desabilitado por configuração. Nada foi baixado.")
            return 0
        for model_id in todo:
            print(f"\nBaixando {model_id} ...")
            # O pull do Ollama é retomável (blobs parciais são reaproveitados): tenta de novo em falha de rede.
            for attempt in range(1, PULL_ATTEMPTS + 1):
                try:
                    await _pull_with_progress(c, model_id)
                    break
                except OllamaError as exc:
                    if attempt == PULL_ATTEMPTS:
                        print(f"ERRO ao baixar {model_id}: {str(exc)[:300]}", file=sys.stderr)
                        return 4
                    print(f"  falha de rede ({str(exc)[:80]}...); retomando ({attempt}/{PULL_ATTEMPTS - 1})", flush=True)
                    await asyncio.sleep(5)
        after = await _installed(c)
        missing = [m for m in todo if m not in after]
        if missing:
            print(f"ERRO: não constam em /api/tags após o download: {missing}", file=sys.stderr)
            return 4
        print("\nModelos instalados e confirmados em /api/tags: " + ", ".join(todo))
    return 0


async def _pull_with_progress(c: OllamaClient, model_id: str) -> None:
    last_print = 0.0
    last_status = ""
    last_done = ""
    async for ev in c.pull(model_id):
        status = ev.get("status", "")
        total, done = ev.get("total"), ev.get("completed")
        now = time.monotonic()
        if total and done is not None:
            finished = done >= total
            if (now - last_print >= 5 and not (finished and status == last_done)) or (finished and status != last_done):
                print(f"  {status[:22]:<22} {done / 1e6:9.0f}/{total / 1e6:.0f} MB ({100 * done / total:5.1f}%)", flush=True)
                last_print = now
                if finished:
                    last_done = status
        elif status != last_status:
            print(f"  {status}", flush=True)
            last_status = status


async def cmd_packs(args: argparse.Namespace) -> int:
    reg, pf = load_registry(), packs_mod.load_packs()
    if args.action == "list":
        for p in pf.packs:
            print(f"{p.id:<26} {p.title:<34} base={p.base_role:<9} crítico={'sim' if p.critical else 'não'}")
        return 0
    hw = detect_hardware(args.disk_path)
    profile = _resolve_profile(args, hw, reg)
    prof = reg.profiles[profile]
    out_dir = ollama_data_dir() / "modelfiles"
    out_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    async with _client(args) as c:
        try:
            installed = set((await c.installed()).keys())
        except OllamaError as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 3
        roles = packs_mod.installed_role_models(reg, prof, installed)
        if "primary" not in roles:
            print("ERRO: modelo principal do perfil não está instalado; execute o download primeiro.", file=sys.stderr)
            return 2
        for p in pf.packs:
            if args.only and p.id not in args.only:
                continue
            base = packs_mod.resolve_base(p, roles)
            assert base is not None
            system = packs_mod.system_prompt(pf, p)
            params = packs_mod.parameters(p, prof.runtime.num_ctx)
            (out_dir / f"{p.model_name}.Modelfile").write_text(packs_mod.render_modelfile(p, base, system, params), encoding="utf-8")
            try:
                async for _ in c.create(p.model_name, base, system, params):
                    pass
                print(f"[ok] {p.model_name:<34} base={base}")
            except OllamaError as exc:
                failures += 1
                print(f"[ERRO] {p.model_name}: {exc}", file=sys.stderr)
    return 5 if failures else 0


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


async def cmd_validate(args: argparse.Namespace) -> int:
    reg, pf = load_registry(), packs_mod.load_packs()
    hw = detect_hardware(args.disk_path)
    profile = _resolve_profile(args, hw, reg)
    prof = reg.profiles[profile]
    report: dict[str, Any] = {"timestamp": datetime.now(timezone.utc).isoformat(), "profile": profile,
                              "hardware": hw.to_dict(), "checks": []}

    def record(name: str, status: str, detail: str = "", **extra: Any) -> None:
        report["checks"].append({"name": name, "status": status, "detail": detail, **extra})
        print(f"[{status:<13}] {name}: {detail}", flush=True)

    async with _client(args) as c:
        try:
            report["ollama_version"] = await c.version()
            record("api_disponivel", OK, f"Ollama {report['ollama_version']}")
            tags = await c.installed()
        except OllamaError as exc:
            record("api_disponivel", FAIL, str(exc))
            return _finish(report, args)
        report["installed_models"] = {n: {"digest": m.get("digest"), "size": m.get("size"),
                                         "modified_at": m.get("modified_at")} for n, m in tags.items()}
        roles = packs_mod.installed_role_models(reg, prof, set(tags))

        primary = roles.get("primary")
        if primary:
            try:
                t0 = time.monotonic()
                r = await c.chat(primary, [{"role": "user", "content": "Responda somente com o número: quanto é 17 + 25?"}],
                                 options={"temperature": 0, "num_predict": 64}, think=False, keep_alive="2m")
                text = (r.get("message") or {}).get("content", "")
                lat = time.monotonic() - t0
                record("inferencia_modelo_principal", OK if "42" in text else FAIL,
                       f"{primary} respondeu {text.strip()[:80]!r} em {lat:.1f}s", model=primary, latency_s=round(lat, 2))
            except OllamaError as exc:
                record("inferencia_modelo_principal", FAIL, str(exc))
        else:
            record("inferencia_modelo_principal", SKIP, "modelo principal não instalado")

        emb = roles.get("embedding")
        if emb:
            try:
                vecs = await c.embed(emb, ["gato", "felino doméstico", "motor de foguete a propelente líquido"])
                dims = {len(v) for v in vecs}
                sane = len(dims) == 1 and next(iter(dims)) > 0 and all(any(x for x in v) for v in vecs)
                close, far = _cosine(vecs[0], vecs[1]), _cosine(vecs[0], vecs[2])
                record("embeddings", OK if sane and close > far else FAIL,
                       f"{emb}: dimensão={sorted(dims)}, sim(gato,felino)={close:.3f} > sim(gato,foguete)={far:.3f}",
                       model=emb, dimension=sorted(dims)[0] if dims else None)
            except OllamaError as exc:
                record("embeddings", FAIL, str(exc))
        else:
            record("embeddings", SKIP, "modelo de embeddings não instalado")

        if args.packs:
            for p in pf.packs:
                if p.model_name not in tags and f"{p.model_name}:latest" not in tags:
                    record(f"pacote:{p.id}", SKIP, "pacote não criado")
                    continue
                try:
                    r = await c.chat(p.model_name, [{"role": "user", "content": "Em uma frase: qual é o seu escopo?"}],
                                     options={"temperature": 0.2, "num_predict": 96}, think=False, keep_alive="2m")
                    text = (r.get("message") or {}).get("content", "").strip()
                    record(f"pacote:{p.id}", OK if text else FAIL, text[:100] or "resposta vazia")
                except OllamaError as exc:
                    record(f"pacote:{p.id}", FAIL, str(exc))
        try:
            report["loaded_now"] = [{"name": m.get("name"), "size": m.get("size"), "size_vram": m.get("size_vram")}
                                    for m in await c.ps()]
        except OllamaError:
            report["loaded_now"] = None
    return _finish(report, args)


def _finish(report: dict[str, Any], args: argparse.Namespace) -> int:
    failed = [c for c in report["checks"] if c["status"] == FAIL]
    out = Path(args.report) if args.report else ollama_data_dir() / "bootstrap" / "validation-report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Relatório: {out}")
    return 6 if failed else 0


async def cmd_gen_config(args: argparse.Namespace) -> int:
    reg, pf = load_registry(), packs_mod.load_packs()
    hw = detect_hardware(args.disk_path)
    profile = _resolve_profile(args, hw, reg)
    prof = reg.profiles[profile]
    async with _client(args) as c:
        try:
            tags = set((await c.installed()).keys())
        except OllamaError as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 3
    base_url = args.gateway_url or os.environ.get("OLLAMA_BASE_URL") or DEFAULT_URL
    models: list[dict[str, Any]] = []
    for mid in sorted(tags):
        entry = reg.by_id.get(mid)
        if entry is None or entry.role == "embedding":
            continue  # embeddings nunca entram como modelo de conversa
        m: dict[str, Any] = {"id": mid, "specialties": entry.specialties, "context_window": prof.runtime.num_ctx}
        if profile == "LIGHT" and entry.role in ("primary", "coding", "vision"):
            m["think"] = False  # raciocínio estendido é caro em CPU
        models.append(m)
    for p in pf.packs:
        if p.model_name in tags or f"{p.model_name}:latest" in tags:
            m = {"id": p.model_name, "specialties": [f"pack:{p.id}"], "context_window": prof.runtime.num_ctx}
            if profile == "LIGHT":
                m["think"] = False
            models.append(m)
    if not models:
        print("ERRO: nenhum modelo de conversa instalado.", file=sys.stderr)
        return 2
    cfg = {"providers": [{"name": "ollama-local", "kind": "ollama", "base_url": base_url.rstrip("/"),
                          "privacy": "local", "priority": 10, "models": models}]}
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Configuração do gateway escrita em {out} ({len(models)} modelos)")
    return 0


async def cmd_status(args: argparse.Namespace) -> int:
    async with _client(args) as c:
        try:
            print(f"Ollama {await c.version()}")
            for name, m in (await c.installed()).items():
                print(f"  instalado: {name:<40} {m.get('size', 0) / 1e9:6.2f} GB  digest={str(m.get('digest', ''))[:12]}")
            for m in await c.ps():
                print(f"  carregado: {m.get('name')} (RAM+VRAM {m.get('size', 0) / 1e9:.2f} GB, VRAM {m.get('size_vram', 0) / 1e9:.2f} GB)")
        except OllamaError as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 3
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="nexus-ollama", description=__doc__)
    p.add_argument("--base-url", help="padrão: OLLAMA_BASE_URL ou http://localhost:11434")
    p.add_argument("--profile", help="LIGHT|STANDARD|PROFESSIONAL|ENTERPRISE|AUTO (padrão: NEXUS_INSTALL_PROFILE ou AUTO)")
    p.add_argument("--disk-path", help="pasta cujo volume recebe os modelos (padrão: home)")
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--retries", type=int, default=2)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--json", action="store_true"); c.set_defaults(fn=cmd_check)
    c = sub.add_parser("plan"); c.add_argument("--json", action="store_true"); c.set_defaults(fn=cmd_plan)
    c = sub.add_parser("pull"); c.add_argument("--yes", action="store_true", help="autoriza o download"); c.set_defaults(fn=cmd_pull)
    c = sub.add_parser("packs"); c.add_argument("action", choices=["list", "build"])
    c.add_argument("--only", nargs="*"); c.set_defaults(fn=cmd_packs)
    c = sub.add_parser("validate"); c.add_argument("--packs", action="store_true"); c.add_argument("--report")
    c.set_defaults(fn=cmd_validate)
    c = sub.add_parser("gen-config"); c.add_argument("--output", default="config/models.json")
    c.add_argument("--gateway-url", help="URL do Ollama vista pelo ai-core (ex.: http://ollama:11434)")
    c.set_defaults(fn=cmd_gen_config)
    c = sub.add_parser("status"); c.set_defaults(fn=cmd_status)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return asyncio.run(args.fn(args))
    except RegistryError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nInterrompido. Execute novamente: downloads parciais são retomados pelo Ollama.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
