# Modelo de Dados

## Fase 1 (implementado — migração `V1__foundation.sql`)

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : possui
    CONVERSATIONS ||--o{ MESSAGES : contem
    USERS ||--o{ AUDIT_LOG : gera
    MESSAGES ||--o| MODEL_USAGE : consome
    USERS {
      uuid id PK
      string email UK
      string display_name
      string password_hash
      string role
      boolean enabled
      int failed_attempts
      timestamptz locked_until
      timestamptz created_at
    }
    CONVERSATIONS {
      uuid id PK
      uuid user_id FK
      string title
      string mode
      string agent_id
      timestamptz created_at
      timestamptz updated_at
    }
    MESSAGES {
      uuid id PK
      uuid conversation_id FK
      string role
      text content
      string evidence_status
      timestamptz created_at
    }
    MODEL_USAGE {
      uuid id PK
      uuid message_id FK
      string provider
      string model
      int prompt_tokens
      int completion_tokens
      numeric cost_usd
      int latency_ms
      boolean cached
    }
    AUDIT_LOG {
      uuid id PK
      uuid user_id
      string action
      string target
      string outcome
      string ip
      timestamptz created_at
    }
```

Isolamento: toda consulta de conversas filtra por `user_id` do token (não por parâmetro do cliente). Organizações/projetos (multi-tenant) entram na Fase 3 (`organization_id` em todas as tabelas de domínio).

## Alvo (fases 2–7) — resumo

| Entidade | Campos principais | Fase |
|---|---|---|
| `knowledge_source` | id, tipo, base_url, licença, política de acesso, rate limit | 2 |
| `knowledge_document` | **todos os metadados obrigatórios do prompt (§5.3)**: id, título, autor, organização, url/ref, doi, datas de publicação/aquisição/última verificação, área, licença, versão, hash SHA-256, confiabilidade, status de revisão, evidências | 2 |
| `knowledge_chunk` | id, document_id, ordem, texto, embedding (pgvector), seção | 2 |
| `retraction_flag` | document_id, origem (Crossref/Retraction Watch), data | 2 |
| `kg_entity` / `kg_relation` (Neo4j) | tipo, nome, proveniência, confiança, hipótese? | 6 |
| `agent_run` / `agent_message` | tarefa, agente, entrada/saída tipadas, ferramentas, orçamento | 3 |
| `project`, `project_artifact` | requisitos, decisões, código, versões | 3–4 |
| `simulation_run` | entradas, unidades, hipóteses, contorno, tolerâncias, versões de ferramentas, limitações | 5 |
| `eval_dataset`, `eval_run` | domínio, casos, métricas | 7 |
| `model_registry`, `experiment` | versões, aprovação humana, rollback | 7 |
| `memory_item` | tipo (curto/longo/semântica/episódica/procedural/projeto), escopo (user/project/org), retenção | 3 |
