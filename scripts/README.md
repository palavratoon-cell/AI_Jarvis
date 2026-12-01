# Scripts de instalação e operação da inteligência local

Cada script existe em `.ps1` (Windows PowerShell 5.1+) e `.sh` (Linux/macOS/Git Bash). A lógica de decisão
(hardware → perfil → plano → download → validação) vive em um só lugar, a CLI Python
`python -m nexus_ai.ollama.cli`; os scripts apenas preparam o ambiente (venv, servidor) e a invocam.
A única lógica própria de script é a **instalação nativa do Ollama**.

| Script | O que faz |
|---|---|
| `check-hardware` | Detecta CPU, RAM, GPU (NVIDIA/ROCm), disco, Docker, Ollama e recomenda o perfil. Somente leitura. `-Json` / `--json`. |
| `install-ollama` | Windows: baixa o zip oficial **fixado** (versão em `ollama/model-registry/models.json`), valida o SHA-256 publicado na release, extrai em `%LOCALAPPDATA%\NexusAI\ollama`. Não altera PATH nem exige administrador. Linux: Docker ou tar.zst oficial com SHA-256. |
| `download-models` | Mostra o plano (`-DryRun`) ou baixa os modelos do perfil que cabem em disco/RAM e gera os 13 pacotes (Modelfiles) com `-SkipPacks` para omitir. Retoma downloads interrompidos. |
| `validate-models` | Testes reais: versão, `/api/tags`, inferência (17+25), embeddings (dimensão e similaridade) e, com `-Packs`, cada pacote. Grava `ollama/bootstrap/validation-report.json`. Falha se algo não passar. |
| `bootstrap-nexus` | Orquestra: diagnóstico → instalação → modelos → validação, com confirmação (`-AssumeYes` / `--yes` para não interativo). |

## Windows
A política de execução padrão bloqueia `.ps1`. Use, **apenas para o processo**:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\bootstrap-nexus.ps1
```
O servidor é iniciado somente em `127.0.0.1:11434`. Variáveis lidas do `.env` da raiz (ver `.env.example`).
Se `OLLAMA_AUTO_DOWNLOAD_MODELS=false`, nenhum modelo é baixado.
Estado local: `ollama/bootstrap/state.json` (não versionado).

## Status de verificação
`.ps1`: `check-hardware`, `install-ollama` e `download-models` foram executados de verdade neste PC (ver
[status](../documentation/status.md)). Os `.sh` passaram em `bash -n`, mas **não foram executados** (sem Linux/Docker aqui).
