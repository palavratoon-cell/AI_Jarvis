# Requisitos de hardware

Atualizado em 2026-12-01. Orienta a compra ou a escolha de uma máquina para rodar o NEXUS AI com Ollama local.

## Origem dos números

- Os mínimos por perfil vêm de [ollama/model-registry/models.json](../ollama/model-registry/models.json) e são **heurísticas**.
- **Só o perfil LIGHT foi exercitado**, neste PC: i5-8365U, 7,7 GB de RAM, Intel UHD 620, sem GPU dedicada. Os demais perfis não foram executados nem medidos.
- As configurações de compra abaixo são recomendações derivadas desses mínimos, não resultados de benchmark.
- O consumo de RAM da pilha completa (Spring Boot, PostgreSQL, Angular, Docker e fases futuras) **não foi medido**.

## Requisitos por perfil (registry)

| Perfil | RAM mínima | VRAM mínima | Modelos | Contexto / paralelismo |
|---|---|---|---|---|
| LIGHT | 5 GB | 0 | `qwen3:4b` (fallback `qwen3:1.7b`), `qwen3-embedding:0.6b` | 4096 / 1 |
| STANDARD | 12 GB | 8 GB | `qwen3:8b`, `qwen3-embedding:0.6b` | 8192 / 1 |
| PROFESSIONAL | 24 GB | 16 GB | STANDARD + `deepseek-r1:8b`, `qwen2.5-coder:7b`, `gemma3:4b`, `gpt-oss:20b` | 8192 / 2 |
| ENTERPRISE | 64 GB | 16 GB (RAM e VRAM) | Mesmo catálogo do PROFESSIONAL | 16384 / 4 |

Tamanhos em disco: `qwen3:4b` ~2,5 GB, `qwen3:8b` ~5,2 GB, `gpt-oss:20b` ~14 GB, `deepseek-r1:8b` ~5,2 GB, `qwen2.5-coder:7b` ~4,7 GB, `gemma3:4b` ~3,3 GB, `qwen3-embedding:0.6b` ~0,64 GB. O conjunto completo soma cerca de 33 GB.

Estimativa de memória usada pelo plano: `RAM necessária = max(mínimo do modelo, tamanho × 1,2 + 1,0 + 2,0 GB de reserva do SO)`. A instalação do Ollama reserva 4,5 GB de disco, e o plano aplica uma margem adicional de 2 GB.

## Configurações recomendadas

| Objetivo | RAM | GPU (VRAM) | Disco | Perfil esperado |
|---|---|---|---|---|
| Mínimo para funcionar bem | 16 GB | Sem GPU dedicada | SSD NVMe 512 GB | LIGHT; STANDARD possível, porém lento em CPU |
| Recomendado (uso diário) | 32 GB | NVIDIA com 8 a 12 GB | SSD NVMe 1 TB | STANDARD com boa velocidade |
| Completo (todos os modelos) | 32 a 64 GB | NVIDIA com 16 GB ou mais | SSD NVMe 1 a 2 TB | PROFESSIONAL |
| Servidor/equipe | 64 GB ou mais | NVIDIA com 16 GB ou mais, de preferência 24 GB | SSD 2 TB ou mais | ENTERPRISE |

Recomendação geral: **32 GB de RAM + NVIDIA com 16 GB de VRAM + NVMe de 1 TB** para aproveitar os 13 pacotes e os modelos especialistas. Com orçamento menor, **32 GB + GPU de 8 a 12 GB** cobre o STANDARD.

## Pontos de atenção

- **Aceleração por GPU:** o projeto só conta GPU NVIDIA (CUDA, via `nvidia-smi`) ou AMD com ROCm (via `rocm-smi`). Gráficos integrados Intel/AMD não são usados para inferência.
- **VRAM pesa mais que a velocidade da placa.** A VRAM define o tamanho de modelo que roda totalmente na GPU.
- **Notebook:** prefira GPU NVIDIA dedicada, 32 GB de RAM e confirme se a memória é expansível.
- **Mac Apple Silicon:** o Ollama roda com memória unificada, e 32 GB ou mais atendem STANDARD e PROFESSIONAL em tese. Os scripts `.sh` e esse caminho **não foram testados**.
- **Sistema operacional:** Windows 11 (scripts `.ps1`, validados parcialmente aqui) ou Linux (scripts `.sh`, só passaram em `bash -n`).
- **Docker e GPU:** `docker/docker-compose.gpu.yml` e o Compose nunca foram executados. Prevê-se um teste inicial na máquina nova.
- **Disco:** SSD NVMe. Some os modelos, o Ollama, imagens Docker, bancos de dados e as bases de conhecimento das fases futuras.

## Alternativa sem comprar hardware

O gateway já possui adapters para provedores externos (OpenAI-compatível, Anthropic). Eles não dependem do hardware, mas exigem chave de API, geram custo por uso e enviam dados para fora. Os adapters foram testados apenas com transporte simulado. A política híbrida local/externo **não foi implementada** (ver [pendencias.md](pendencias.md), seção 7).

## Como verificar a máquina

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check-hardware.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\download-models.ps1 -DryRun
```

O primeiro mostra CPU, RAM, GPU, disco e o perfil recomendado. O segundo mostra o plano de download sem baixar nada. Em Linux/macOS use os `.sh` equivalentes.
