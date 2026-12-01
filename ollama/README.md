# Inteligência local NEXUS (Ollama)

O Ollama é o motor local de inferência e embeddings. Provedores externos são complementares (ver `ai-core/`).

## Conteúdo
| Caminho | Função |
|---|---|
| [model-registry/models.json](model-registry/models.json) | NEXUS Model Registry: modelos, perfis (LIGHT/STANDARD/PROFESSIONAL/ENTERPRISE), requisitos e versão fixada do Ollama |
| [packs/packs.json](packs/packs.json) | 13 pacotes de inteligência por segmento (instruções, escopo, fontes oficiais) |
| `modelfiles/` | Modelfiles gerados por `packs build` (não versionados) |
| `bootstrap/` | `validation-report.json` (evidências de testes reais), `state.json` e logs (locais) |
| `../scripts/` | Instalação, diagnóstico, download e validação (PowerShell e bash) |
| `../ai-core/nexus_ai/ollama/` | Lógica única: hardware, registry/plano, cliente `/api/*`, pacotes, CLI |

## Uso (Windows)
```powershell
# Scripts .ps1 podem estar bloqueados pela política de execução; use Bypass apenas neste processo:
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\bootstrap-nexus.ps1            # tudo, com confirmação
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check-hardware.ps1             # só diagnóstico
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\download-models.ps1 -DryRun    # só o plano
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\validate-models.ps1 -Packs     # testes reais
```
Linux/macOS: `scripts/bootstrap-nexus.sh --yes` (veja o cabeçalho de cada script).

## O que é um "pacote de inteligência"
Um pacote **não é conhecimento novo nem retreinamento**. É um especialista criado com `ollama create`
(modelo-base + instruções do segmento + parâmetros), mais a lista de **fontes oficiais** que a Fase 2 (RAG)
ingerirá. Segmentos: engenharia de software, Python avançado, Java/Spring, PHP, Angular/TypeScript, Vue.js,
Node.js, Machine Learning, engenharia de dados, robótica, engenharia/computação quântica, aeronáutica e espacial.
Nomes: `nexus-<id>`. Na API do ai-core use `"pack": "<id>"` em `/v1/chat`.

## Perfis e escolha automática
`check` mede CPU, RAM, GPU (somente NVIDIA/ROCm comprovados contam como aceleração), disco, Docker e Ollama.
O plano escolhe o maior modelo que cabe (heurística de memória > tamanho do arquivo), respeita espaço em disco e
nunca baixa o que já está instalado. Sobrescreva modelos por papel com `OLLAMA_*_MODEL` no `.env`.
