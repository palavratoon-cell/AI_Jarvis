# Arquitetura da Solução

## 1. Visão em camadas

```mermaid
flowchart TD
    UI["Frontend Angular<br/>Chat · Projetos · Laboratório"] --> GW["Backend Spring Boot<br/>Autenticação · RBAC · Auditoria · Persistência"]
    GW --> AI["ai-core (FastAPI)<br/>NEXUS CORE · Agentes · Model Gateway"]
    AI --> RAG["RAG (Fase 2)"]
    AI --> LAB["NEXUS LAB (Fase 5)"]
    AI --> MG["Model Gateway"]
    MG --> LOCAL["Ollama / vLLM (local)"]
    MG --> EXT["APIs externas (OpenAI-compat., Anthropic)"]
    GW --> PG[("PostgreSQL")]
    RAG --> VEC[("pgvector / Qdrant")]
    RAG --> KG[("Neo4j")]
    RAG --> S3[("MinIO / S3")]
    ING["Ingestão / Airflow (Fase 2)"] --> RAG
```

Implementado na Fase 1: Frontend, Backend, ai-core (Model Gateway + catálogo de agentes + assistente), PostgreSQL. Os demais blocos estão reservados no monorepo.

## 2. Contexto C4 (nível 2 — contêineres)

| Contêiner | Tecnologia | Responsabilidade | Fase |
|---|---|---|---|
| frontend | Angular + TypeScript | UI, sessão do usuário | 1 |
| backend | Java 21 / Spring Boot 3 | Identidade, autorização, auditoria, conversas, métricas, fachada pública | 1 |
| ai-core | Python 3.12 / FastAPI | Model Gateway, agentes, raciocínio | 1 (gateway, catálogo) / 3 (orquestração) |
| postgres | PostgreSQL 16 | Dados transacionais | 1 |
| vector store | pgvector (padrão) | Embeddings | 2 |
| graph | Neo4j | Grafo de conhecimento | 6 |
| object store | MinIO | Documentos originais | 2 |
| workers/airflow | Python / Airflow | Pipeline de aquisição | 2 |
| sandbox | contêiner isolado | Execução de código e simulações | 4–5 |

## 3. Fronteiras de confiança
- Navegador → backend: HTTPS + JWT (curta duração). Único ponto público.
- backend → ai-core: rede interna + `X-Service-Token` (segredo compartilhado, injetado por ambiente). ai-core **não** é exposto publicamente.
- ai-core → provedores externos: apenas após redação de dados sensíveis; modelos locais preferidos quando a requisição exige privacidade.
- Conteúdo de documentos/web: sempre rotulado como não confiável (Fase 2+).

## 4. Decisões arquiteturais (ADRs)

**ADR-001 — Monorepo modular.** Um repositório, módulos com contratos explícitos. *Justificativa:* menor complexidade operacional; extração para microsserviços por demanda (isolamento/escala).

**ADR-002 — Backend Java (Spring Boot) como fachada; IA em Python.** *Justificativa:* experiência da equipe com Java/Angular/Azure DevOps; ecossistema de IA/ciência é Python. Comunicação por REST + OpenAPI; evolução para gRPC/eventos se necessário. *Trade-off:* dois runtimes; mitigado por contratos versionados.

**ADR-003 — Model Gateway configurado por dados, não por código de fornecedor.** Três adaptadores reais: `openai_compat` (OpenAI, vLLM, DeepSeek, Qwen/DashScope, Mistral, Grok/xAI, Gemini via endpoint compatível, Hugging Face TGI/Inference Endpoints — todos expõem `/chat/completions`), `anthropic` (Messages API) e `ollama` (API nativa). Novos fornecedores = configuração. Nenhuma integração é afirmada sem existir adaptador; a compatibilidade de cada endpoint depende do fornecedor e deve ser validada na configuração.

**ADR-004 — Autenticação própria (JWT HS256 emitido pelo backend) na Fase 1.** Login local com BCrypt, bloqueio por tentativas, bootstrap de admin por variável de ambiente (sem credenciais fixas). OIDC/SSO e MFA (TOTP) entram como item P1 do backlog, sem alterar o contrato de autorização (RBAC por `role`). *Limitação declarada:* MFA/SSO ainda não existem.

**ADR-005 — PostgreSQL + Flyway.** Migrações versionadas e imutáveis; testes em H2 (modo PostgreSQL) com SQL portátil; testes com Testcontainers ficam como item de backlog (Docker indisponível no ambiente de desenvolvimento atual).

**ADR-006 — pgvector como banco vetorial padrão.** Reduz serviços; Qdrant permanece opção se volume/latência exigir. Decisão final na Fase 2 com benchmark.

**ADR-007 — LangGraph para orquestração (Fase 3).** Estados tipados, grafos com limites de passos (sem ciclos infinitos). Não introduzido na Fase 1 para evitar dependência sem uso.

**ADR-008 — Honestidade epistêmica por contrato.** A resposta do ai-core inclui `evidence_status` (`unverified_parametric` até haver RAG) e o prompt de sistema impõe classificação de afirmações e declaração de insuficiência. A UI exibe o aviso.

**ADR-009 — Métricas reais ou "indisponível".** O dashboard devolve `available:false` para métricas de fases não implementadas.

**ADR-010 — Sem Tailwind/Angular Material na Fase 1.** Tema escuro próprio em CSS com variáveis. *Justificativa:* menos dependências e superfície de atualização; Material/Tailwind podem ser adotados quando houver componentes complexos (Monaco, tabelas). Desvio consciente do prompt original.

**ADR-011 — Ollama como motor local primário (NEXUS 3.0).** Versão fixada (0.40.19) em `ollama/model-registry/models.json`; no Windows usa-se o zip standalone oficial com verificação SHA-256 (sem administrador, sem tocar no PATH, servidor só em loopback); no Docker, imagem `ollama/ollama:${OLLAMA_VERSION}`. *Trade-off:* zip é maior que o necessário, mas dispensa instalador/UAC e é reproduzível.

**ADR-012 — Model Registry com perfis e plano por hardware real.** `check` mede RAM/VRAM/disco; só GPU NVIDIA/ROCm comprovada conta como aceleração. O plano nunca baixa o que não cabe e nunca simula instalação. Perfil padrão deste PC: LIGHT.

**ADR-013 — Pacotes de inteligência = especialistas Modelfile, não conhecimento novo.** Cada pacote é modelo-base + instruções de segmento + parâmetros; as fontes oficiais listadas só viram conhecimento após a ingestão RAG (Fase 2). O roteamento no gateway usa a especialidade `pack:<id>`.

## 5. Evolução multiagente (Fase 3, resumo)
NEXUS CORE decompõe o problema em um DAG de tarefas tipadas (ver [contracts.md](contracts.md)), com orçamento máximo de passos/tokens/tempo, permissões por agente (allow-list de ferramentas) e revisão cruzada por agentes com **fontes distintas** (verificação de independência por conjunto de fontes). O catálogo de 21 agentes já existe na Fase 1 como dados versionados.
