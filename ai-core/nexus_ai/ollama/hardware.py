"""Diagnóstico real de hardware (sem dependências externas)."""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

_GB = 1024 ** 3


@dataclass
class Gpu:
    name: str
    vendor: str  # nvidia | amd | intel | other
    vram_gb: float | None  # None = não foi possível medir de forma confiável
    usable_for_inference: bool  # só marcado quando há driver/ferramenta que o comprove
    note: str = ""


@dataclass
class Hardware:
    os: str
    arch: str
    cpu_name: str
    cores_logical: int
    ram_total_gb: float
    ram_available_gb: float | None
    gpus: list[Gpu] = field(default_factory=list)
    disk_path: str = ""
    disk_free_gb: float = 0.0
    disk_total_gb: float = 0.0
    docker: bool = False
    docker_compose: bool = False
    ollama_path: str | None = None

    @property
    def usable_vram_gb(self) -> float:
        return max((g.vram_gb or 0.0 for g in self.gpus if g.usable_for_inference), default=0.0)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["usable_vram_gb"] = self.usable_vram_gb
        return d


def _run(cmd: list[str], timeout: int = 15) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def _ram_gb() -> tuple[float, float | None]:
    system = platform.system()
    if system == "Windows":
        class MemStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        st = MemStatus()
        st.dwLength = ctypes.sizeof(MemStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))  # type: ignore[attr-defined]
        return st.ullTotalPhys / _GB, st.ullAvailPhys / _GB
    if system == "Linux":
        info: dict[str, int] = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                info[key] = int(rest.split()[0])  # kB
        return info["MemTotal"] / 1024 ** 2, info.get("MemAvailable", 0) / 1024 ** 2
    if system == "Darwin":
        out = _run(["sysctl", "-n", "hw.memsize"])
        return (int(out) / _GB if out else 0.0), None
    return 0.0, None


def _cpu_name() -> str:
    if platform.system() == "Windows":
        out = _run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"])
        if out and out.strip():
            return out.strip()
    if platform.system() == "Linux":
        try:
            with open("/proc/cpuinfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.lower().startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine()


def _gpus() -> list[Gpu]:
    gpus: list[Gpu] = []
    if shutil.which("nvidia-smi"):
        out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
        for line in (out or "").splitlines():
            name, _, mem = line.rpartition(",")
            try:
                gpus.append(Gpu(name.strip(), "nvidia", float(mem) / 1024, True, "medido via nvidia-smi"))
            except ValueError:
                continue
    if shutil.which("rocm-smi"):
        gpus.append(Gpu("AMD (rocm-smi detectado)", "amd", None, True, "VRAM não consultada; ROCm presente"))
    if gpus:
        return gpus
    names: list[str] = []
    if platform.system() == "Windows":
        out = _run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"])
        names = [n.strip() for n in (out or "").splitlines() if n.strip()]
    elif platform.system() == "Linux" and shutil.which("lspci"):
        out = _run(["lspci"]) or ""
        names = [ln.split(": ", 1)[-1] for ln in out.splitlines() if "VGA" in ln or "3D" in ln]
    for n in names:
        low = n.lower()
        vendor = "intel" if "intel" in low else "amd" if ("amd" in low or "radeon" in low) else "nvidia" if "nvidia" in low else "other"
        gpus.append(Gpu(n, vendor, None, False,
                        "sem ferramenta que comprove aceleração (nvidia-smi/rocm-smi ausente); VRAM não confiável; tratada como CPU"))
    return gpus


def find_ollama() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    candidates = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "NexusAI" / "ollama" / "ollama.exe")  # instalado por scripts/install-ollama.ps1
        candidates.append(Path(local) / "Programs" / "Ollama" / "ollama.exe")
    candidates += [Path("/usr/local/bin/ollama"), Path("/usr/bin/ollama"), Path("/opt/homebrew/bin/ollama")]
    return next((str(c) for c in candidates if c.is_file()), None)


def detect_hardware(disk_path: str | None = None) -> Hardware:
    disk_path = disk_path or str(Path.home())
    ram_total, ram_avail = _ram_gb()
    usage = shutil.disk_usage(disk_path)
    docker = shutil.which("docker") is not None
    compose = False
    if docker:
        compose = _run(["docker", "compose", "version"]) is not None
    return Hardware(
        os=f"{platform.system()} {platform.release()}", arch=platform.machine(), cpu_name=_cpu_name(),
        cores_logical=os.cpu_count() or 1, ram_total_gb=round(ram_total, 2),
        ram_available_gb=None if ram_avail is None else round(ram_avail, 2),
        gpus=_gpus(), disk_path=disk_path, disk_free_gb=round(usage.free / _GB, 2),
        disk_total_gb=round(usage.total / _GB, 2), docker=docker, docker_compose=compose,
        ollama_path=find_ollama(),
    )
