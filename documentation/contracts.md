# Contratos de Comunicação

## 1. Navegador → Backend (`/api`, JWT Bearer)
Especificação gerada via OpenAPI em `/v3/api-docs` (springdoc). Resumo:

| Método | Caminho | Papel | Descrição |
|---|---|---|---|
| POST | /api/auth/login | público | `{email,password}` → `{accessToken,tokenType,expiresIn,user}` |
| GET | /api/auth/me | autenticado | usuário atual |
| GET/POST | /api/users | ADMIN | listar/criar |
| PATCH | /api/users/{id} | ADMIN | alterar `role`/`enabled` |
| GET | /api/agents | autenticado | catálogo (proxy ai-core) |
| GET | /api/models | autenticado | modelos configurados (sem segredos) |
| POST | /api/chat | autenticado | `{conversationId?,mode,agentId?,message}` |
| GET | /api/conversations[/{id}] | autenticado | somente do próprio usuário |
| GET | /api/dashboard | autenticado | métricas reais ou `available:false` |

Erros: `application/problem+json` (RFC 9457). Códigos: 400 validação, 401, 403, 404, 429, 502/503 (ai-core/modelos indisponíveis).

## 2. Backend → ai-core (`/v1`, header `X-Service-Token`)

### POST /v1/chat
Requisição:
```json
{
  "mode": "assistant | specialist | deep_research | engineering | development | simulation | council | learning | audit | innovation",
  "agent_id": "nexus-code",
  "messages": [{"role": "user|assistant", "content": "..."}],
  "max_output_tokens": 1024,
  "temperature": 0.2,
  "require_local": false
}
```
Resposta:
```json
{
  "message": {"role": "assistant", "content": "..."},
  "agent_id": "nexus-core",
  "provider": "ollama", "model": "llama3.1:8b",
  "usage": {"prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0},
  "latency_ms": 0, "cached": false,
  "redactions": ["cpf", "email"],
  "evidence_status": "unverified_parametric",
  "notice": "Resposta baseada no conhecimento interno do modelo, sem citações verificáveis (RAG indisponível)."
}
```
Regras: `role=system` do cliente é **rejeitado** (422). Se nenhum provedor atende → 503 `no_provider_available`.

### GET /v1/agents · GET /v1/models · GET /v1/metrics · GET /health

## 3. Envelope de mensagens entre agentes (Fase 3 — contrato reservado)
```json
{
  "message_id": "uuid", "correlation_id": "uuid", "parent_id": "uuid|null",
  "type": "task_request | task_result | review_request | review_result | support_request | error",
  "from": "nexus-core", "to": "nexus-math",
  "hop": 2, "budget": {"max_hops": 8, "max_tokens": 20000, "deadline_utc": "..."},
  "payload": {},
  "sources": ["doc-id..."], "classification": "fact | hypothesis | estimate | simulation | unverified"
}
```
Regras: roteamento somente pelo NEXUS CORE; `hop > max_hops` aborta; revisão independente exige conjunto de fontes disjunto do autor.

## 4. Ingestão e RAG (Fase 2 — reservado)
`KnowledgeDocument` com todos os metadados obrigatórios (ver [data-model.md](data-model.md)); eventos `document.acquired`, `document.validated`, `document.indexed`, `document.retracted`.
