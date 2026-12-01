# NEXUS AI — Advanced Engineering & Scientific Intelligence

Plataforma multiagentes de inteligência artificial para pesquisa, engenharia e ciência, com base de conhecimento verificável (RAG + grafo), laboratório de simulação e governança supervisionada.

> Status: **Fase 1 — Fundação** (ver [documentation/status.md](documentation/status.md)).
> Nenhuma saída da plataforma constitui certificação de engenharia. Resultados em sistemas críticos exigem validação profissional independente.

## Estrutura do monorepo

| Diretório | Responsabilidade | Fase |
|---|---|---|
| [frontend/](frontend/) | Angular — interface | 1 |
| [backend/](backend/) | Spring Boot — API corporativa, autenticação, RBAC, persistência | 1 |
| [ai-core/](ai-core/) | FastAPI — Model Gateway, catálogo de agentes, assistente | 1 |
| [database/](database/) | Scripts de apoio ao PostgreSQL | 1 |
| [docker/](docker/) | Docker Compose e configuração local | 1 |
| [documentation/](documentation/) | Visão, requisitos, ADRs, contratos, segurança, backlog | 1 |
| agents/, rag/, ingestion/, knowledge-engine/, knowledge-graph/, learning-engine/, research-engine/, simulation-engine/, code-studio/, sandbox/, workers/, infrastructure/, kubernetes/, helm/, pipelines/, monitoring/, security/, tests/, evaluations/ | Reservados (ver [documentation/backlog.md](documentation/backlog.md)) | 2–8 |

Módulos reservados contêm apenas um `README.md` com responsabilidade e critérios de aceitação; nenhum código placeholder.

## Execução local

Pré-requisitos: Docker + Docker Compose **ou** Python 3.12, JDK 21, Maven, Node 20+ e PostgreSQL 16.

```powershell
copy .env.example .env                    # editar segredos e variáveis do Ollama
# Inteligência local (Ollama): diagnóstico -> instalação -> modelos -> validação
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\bootstrap-nexus.ps1
# Docker (opcional):
docker compose --env-file .env -f docker/docker-compose.yml up --build
```

Inteligência local, perfis e pacotes por segmento: [ollama/README.md](ollama/README.md).

Execução sem Docker e testes: [documentation/development.md](documentation/development.md).
