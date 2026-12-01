# Status da Fase 1 — Fundação

Registro factual do que foi **executado e verificado** e do que **não foi**. Nada aqui é estimativa.

## Resultados verificados

| Módulo | Verificação | Resultado |
|---|---|---|
| ai-core (Python 3.12, FastAPI) | `pytest` | 36 testes passam |
| backend (Java 21, Spring Boot 3.5.0) | `mvn test` (H2 em modo PostgreSQL) | BUILD SUCCESS, 21 testes, 0 falhas |
| frontend (Angular 22) | `npm run build` | Sucesso (bundle inicial ~279 kB) |
| frontend | `npm test` (Vitest/jsdom) | 13 testes passam |
| ai-core em execução real (uvicorn) | `/health`, `/v1/agents` com e sem token, `/v1/chat` sem modelos | 200 / 21 agentes / 401 sem token / 503 sem modelo configurado |

Defeitos reais encontrados e corrigidos durante os testes: precedência do handler de validação (campo `code` ausente), coluna `audit_log.outcome` pequena demais (20 → 80), re-stub de Mockito nos testes do chat.

## O que a Fase 1 entrega

- Autenticação JWT própria, RBAC (USER, RESEARCHER, ENGINEER, AUDITOR, ADMIN), bloqueio por tentativas, rate limit, trilha de auditoria.
- Model Gateway configurável (OpenAI-compatível, Anthropic, Ollama) com roteamento, fallback, circuit breaker, cache (somente `temperature = 0`), orçamento diário de tokens, redação de dados sensíveis para provedores externos e opção `require_local`.
- Catálogo de 21 agentes e modos de operação; ferramentas desabilitadas e permissões negadas.
- Protocolo de honestidade epistêmica: toda resposta é marcada `unverified_parametric` com aviso — não há RAG nem fontes verificadas nesta fase.
- Dashboard com métricas reais ou "Indisponível" (nunca valores simulados).
- Frontend com tema claro/escuro e menu de 24 itens; itens de fases futuras exibem "Não disponível nesta fase".

## Impedimentos e limitações reais

1. **Docker não instalado** neste ambiente: `docker/docker-compose.yml` e os três `Dockerfile` foram escritos mas **nunca executados**.
2. **PostgreSQL nunca exercitado**: os testes do backend usam H2 em modo PostgreSQL. O Flyway `V1__foundation.sql` foi validado apenas contra H2. O backend completo (com PostgreSQL) não foi iniciado nem integrado ao frontend em execução.
3. **Nenhum modelo real conectado**: não há chaves de API nem modelo local neste ambiente. Os adapters são testados com transporte HTTP simulado nos testes; o chat real só funciona após configurar `models.json` (ver `ai-core/config/models.example.json`). Sem isso o chat responde 503, conforme projetado.
4. **Sem teste E2E em navegador** (Playwright/Cypress) e sem teste de acessibilidade automatizado.
5. **Não implementados** (backlog P1): MFA/SSO, refresh token/revogação, exportação/exclusão LGPD, streaming SSE, Testcontainers, Redis para rate limit/cache (hoje em memória, instância única).
6. **Desvio do prompt**: sem Tailwind/Angular Material (ADR-010).
7. Fases 2–8 (RAG, grafo, NEXUS LAB, Code Studio, sandbox, aprendizado, observabilidade completa, Kubernetes) **não foram iniciadas**; os módulos correspondem apenas a diretórios com README.
8. Segurança: nenhuma análise SAST/DAST/SCA foi executada; o token JWT fica em `sessionStorage` (risco de XSS mitigado por renderização em texto puro e CSP no nginx, ainda não verificado em execução).

## Como verificar

Veja [development.md](development.md).
