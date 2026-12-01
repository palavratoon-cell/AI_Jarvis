# Backlog Técnico e Critérios de Aceitação

Legenda: P0 obrigatório da fase · P1 próxima iteração · [x] concluído e testado · [~] escrito mas não verificado · [ ] pendente

## Fase 1 — Fundação
**Critérios de aceitação da fase**
- CA1.1 Login retorna JWT; senha incorreta e conta desabilitada retornam 401; 5 falhas bloqueiam a conta temporariamente.
- CA1.2 Endpoints `/api/**` (exceto login) negam acesso sem token (401) e `/api/users` nega não-ADMIN (403).
- CA1.3 Um usuário nunca lê conversas de outro (404).
- CA1.4 `/api/chat` persiste mensagens e devolve resposta do ai-core com `evidence_status` e aviso.
- CA1.5 Model Gateway: seleciona por especialidade, faz fallback em falha, cacheia (temperatura 0), respeita limites e redige dados sensíveis para provedores externos.
- CA1.6 Catálogo com 21 agentes, cada um com identidade, instruções, ferramentas autorizadas (allow-list), limites e permissões.
- CA1.7 Dashboard só mostra métricas reais; as demais `available:false`.
- CA1.8 Testes automatizados passam (ai-core, backend, frontend); build do frontend conclui.
- CA1.9 Docker Compose definido (execução verificada apenas se Docker disponível — ver status).

**Itens**
- [x] Estrutura do monorepo e documentação base
- [x] ai-core: Model Gateway (openai_compat, anthropic, ollama), cache, limites, redação, métricas
- [x] ai-core: catálogo de 21 agentes + modos de operação + prompt epistêmico
- [x] Backend: auth JWT, bootstrap admin, usuários, RBAC, auditoria, rate limit
- [x] Backend: conversas, chat, dashboard, proxy de agentes/modelos
- [x] Frontend: login, shell com menu de 24 itens, dashboard, assistente, agentes, usuários, segurança, configurações (build e 13 testes unitários OK; sem teste E2E em navegador)
- [~] Docker Compose, Dockerfiles, `.env.example` — escritos, NÃO executados (Docker indisponível no ambiente de desenvolvimento)
- [ ] P1 MFA (TOTP) e SSO OIDC
- [ ] P1 Refresh token / revogação
- [ ] P1 Exclusão/exportação de dados do usuário (LGPD)
- [ ] P1 Streaming (SSE) do assistente
- [ ] P1 Testes com Testcontainers (PostgreSQL real)
- [ ] P1 Tailwind/Angular Material se necessário (ADR-010)
- [ ] P1 Migrar rate limit/cache para Redis (multi-instância)

## NEXUS 3.0 — Ollama Core (parcial)
- [x] Model Registry, hardware/plano, cliente Ollama, CLI, 13 pacotes, scripts `.ps1`/`.sh`, compose `ollama`/`ollama-init`/GPU
- [ ] P0 Encaminhar `pack` pelo backend (`ChatDtos`/`AiCoreDtos`) e seletor na UI (ai-core já suporta)
- [ ] P0 Executar e validar os scripts `.sh` e o Docker Compose (sem Linux/Docker no ambiente atual)
- [ ] P1 Perfis STANDARD/PROFESSIONAL/ENTERPRISE em hardware compatível (modelos não baixados aqui)
- [ ] P1 Memória PostgreSQL+pgvector e RAG com `qwen3-embedding` (ingerir as fontes dos pacotes)
- [ ] P1 Provedores ChatGPT/Copilot/Grok, detector de lacunas e núcleo cognitivo, Academy, backup, UI admin do Ollama

## Fase 2 — Aquisição de conhecimento (módulos: ingestion, knowledge-engine, rag)
- [ ] Modelo `knowledge_document` com 16 metadados obrigatórios
- [ ] Conectores reais: arXiv, OpenAlex, Crossref, Semantic Scholar, NASA NTRS, GitHub (respeitando licença, termos e rate limit)
- [ ] Pipeline de 20 etapas (Airflow) com quarentena, deduplicação, hash e detecção de retratação (Crossref)
- [ ] Extração PDF/DOCX/HTML/CSV/XLSX/JSON/XML/YAML/ipynb/código
- [ ] Embeddings + pgvector; busca híbrida (BM25/OpenSearch + vetorial) + re-ranking
- [ ] Citações verificáveis (trecho + hash + versão)
- **CA2**: consulta com resposta citando ≥1 trecho recuperável; sem evidência → declara insuficiência (teste automatizado); taxa de fidelidade medida em dataset de avaliação.

## Fase 3 — Multiagentes (agents, workers)
- [ ] NEXUS CORE (LangGraph), contratos tipados, limites de hops/tokens/tempo
- [ ] Revisão cruzada com verificação de independência de fontes
- [ ] Memórias (curto, longo, semântica, episódica, procedural, projeto), multi-tenant e retenção
- **CA3**: tarefa multidisciplinar decomposta, executada e consolidada; ciclo infinito impossível (teste); permissões negadas são bloqueadas (teste).

## Fase 4 — Code Studio e sandbox
- [ ] Sandbox (contêiner sem rede, limites CPU/memória/tempo), plano → diff → aprovação → checkpoint/rollback
- **CA4**: código malicioso de teste não escapa nem excede limites.

## Fase 5 — NEXUS LAB
- [ ] Motor matemático (SymPy/SciPy), unidades (pint), verificação dimensional, registro completo de simulações
- [ ] Simulações quântica (Qiskit), orbital (Orekit/Basilisk), robótica (PyBullet/MuJoCo), estrutural/CFD conforme viabilidade
- **CA5**: cada simulação registra entradas, unidades, hipóteses, contorno, tolerâncias, versões, limitações.

## Fase 6 — Inteligência científica
- [ ] Neo4j, Graph RAG, detecção de contradições, pesquisa profunda (fluxo de 17 etapas), relatórios

## Fase 7 — Evolução supervisionada
- [ ] Avaliações, feedback, aprendizado operacional, registro de experimentos, fine-tuning com aprovação, rollback

## Fase 8 — Produção
- [ ] Kubernetes/Helm/Terraform, CI/CD (Azure DevOps/Jenkins), OpenTelemetry/Prometheus/Grafana/Loki/Jaeger, SAST/DAST/SCA/SBOM, testes de carga, DR, SLOs medidos

## Requisitos não funcionais (metas a medir — não inventadas)
SLOs de latência/disponibilidade serão definidos após testes de carga reais (Fase 8). Na Fase 1 mede-se apenas latência por requisição ao modelo (`latency_ms`).
