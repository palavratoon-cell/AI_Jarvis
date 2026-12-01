# Pendências — o que falta ser feito

Atualizado em 2026-12-01. Consolida o que **não foi feito ou não foi verificado**. Detalhes por fase: [backlog.md](backlog.md). Resultados já verificados: [status.md](status.md).

Legenda: **P0** bloqueia a entrega da fase · **P1** próxima iteração · **P2** posterior · **[não verificado]** escrito, mas nunca executado/validado.

## 1. Verificação do Ollama local (NEXUS 3.0) — fazer primeiro

Estado real: Ollama 0.40.19 instalado com SHA-256 verificado em `%LOCALAPPDATA%\NexusAI\ollama`. `download-models.ps1` terminou com código 0 e o log mostra os pacotes como `[ok]`. Nada além disso foi validado.

| # | Item | Prioridade | Como concluir |
|---|---|---|---|
| 1.1 | Confirmar `qwen3:4b` e `qwen3-embedding:0.6b` em `/api/tags` e os 13 pacotes `nexus-*` | P0 | Iniciar o servidor e rodar `python -m nexus_ai.ollama.cli status` |
| 1.2 | Inferência real e embeddings reais (dimensão, similaridade) | P0 | `scripts\validate-models.ps1`; evidência em `ollama/bootstrap/validation-report.json` |
| 1.3 | Validar cada pacote de segmento | P0 | `scripts\validate-models.ps1 -Packs` |
| 1.4 | Teste ponta a ponta no ai-core: `gen-config`, subir uvicorn, `/v1/chat` com e sem `pack` | P0 | Registrar o resultado em `status.md` |
| 1.5 | Verificar se o system prompt do pack prevalece sobre o do agente | P0 | Teste empírico; ajustar `packs.py` se não prevalecer |
| 1.6 | Verificar `think:false` e o payload de `/api/create` contra o servidor real | P0 | Mesmo teste do item 1.4 |
| 1.7 | Medir desempenho do qwen3:4b com ~1,3 GB de RAM livre (latência, swap) | P1 | Registrar tokens/s e tempo da primeira resposta |
| 1.8 | Nenhuma interface de download exibe falha de rede de forma amigável | P2 | O CLI já tenta retomar o download (6 tentativas); falta teste automatizado dessa lógica |

## 2. Integração do `pack` (ai-core pronto, resto não)

- [ ] **P0** Backend: encaminhar `pack` em `ChatDtos` e `AiCoreDtos`, com validação do padrão `^[a-z0-9-]{1,60}$` e testes.
- [ ] **P0** Frontend: seletor de pacote na página do assistente (listar via endpoint do ai-core/backend) e testes.
- [ ] **P1** Endpoint para listar pacotes instalados e seu estado (instalado/ausente).

## 3. Itens escritos e nunca executados [não verificado]

- [ ] **P0** Docker Compose (`docker/docker-compose.yml`, `docker-compose.gpu.yml`), serviços `ollama` e `ollama-init` e os Dockerfiles. Docker não existe neste PC.
- [ ] **P0** Scripts `.sh` (`install`, `check-hardware`, `download-models`, `validate-models`, `bootstrap-nexus`). Só passaram em `bash -n`; precisam rodar em Linux/macOS.
- [ ] **P0** `bootstrap-nexus.ps1` ponta a ponta (cada etapa foi exercitada isoladamente).
- [ ] **P1** PostgreSQL real: o backend foi testado só com H2 em modo PostgreSQL; falta Testcontainers e o Flyway rodando em PostgreSQL.
- [ ] **P1** Teste E2E em navegador (Playwright/Cypress) e acessibilidade automatizada.
- [ ] **P1** Caminho GPU NVIDIA: o override do Compose nunca foi testado.

## 4. Modelos e perfis

Somente o perfil **LIGHT** é realista neste PC (i5-8365U, 7,7 GB de RAM, Intel UHD 620 sem aceleração útil).

- [ ] **P1** STANDARD, PROFESSIONAL e ENTERPRISE (`qwen3:8b`, `gpt-oss:20b`, `deepseek-r1:8b`, `qwen2.5-coder:7b`, `gemma3:4b`; ~33 GB no conjunto completo): não foram baixados nem testados. Exigem outra máquina (RAM/VRAM e disco).
- [ ] **P1** Validar a heurística de memória (`size*1.2 + 1.0 + 2.0 GB`) e a reserva de 4,5 GB do instalador com medições reais em outro hardware.
- [ ] **P2** Pré-baixar modelos específicos por segmento (por exemplo `qwen2.5-coder:7b` para pacotes de código) quando houver hardware.

## 5. Pacotes de inteligência por segmento

Os 13 pacotes (engenharia de software, Python avançado, Java, PHP, Angular, Vue.js, Node.js, machine learning, engenharia de dados, robótica, engenharia quântica, aeronáutica, espacial) são **especialistas configurados por Modelfile** (modelo-base + instruções). **Não adicionam conhecimento novo.**

- [ ] **P1** Ingerir as fontes oficiais listadas em `ollama/packs/packs.json` na memória/RAG (depende da seção 6).
- [ ] **P1** Avaliação por pacote: conjunto de perguntas com gabarito para medir se o pacote melhora a resposta frente ao modelo-base.
- [ ] **P1** Revisão técnica de especialista humano nos pacotes marcados como `critical` (quântica, aeronáutica, espacial, robótica).
- [ ] **P2** Versionar pacotes e registrar a data/versão das fontes.

## 6. Memória e RAG (NEXUS 3.0 fase 2 / Fase 2 do roadmap)

- [ ] **P1** PostgreSQL + pgvector; tabela `knowledge_document` com os 16 metadados obrigatórios.
- [ ] **P1** Embeddings com `qwen3-embedding:0.6b`; busca híbrida (BM25 + vetorial) e re-ranking.
- [ ] **P1** Citações verificáveis (trecho + hash + versão). Critério CA2: sem evidência, a resposta declara insuficiência.
- [ ] **P1** Conectores reais: arXiv, OpenAlex, Crossref, Semantic Scholar, NASA NTRS, GitHub, respeitando licença, termos e rate limit.
- [ ] **P1** Pipeline de ingestão com quarentena, deduplicação, hash e detecção de retratação.
- [ ] **P2** Extração de PDF/DOCX/HTML/CSV/XLSX/JSON/XML/YAML/ipynb/código.

## 7. Provedores externos e inteligência híbrida

Nenhuma integração externa foi implementada além dos adapters genéricos do gateway (OpenAI-compatível, Anthropic), testados só com transporte simulado.

- [ ] **P1** ChatGPT/OpenAI, Copilot e Grok: exigem chaves e termos de uso do usuário; não criar integração fictícia.
- [ ] **P1** Política híbrida local/externo (quando escalar, custo, privacidade, `require_local`).
- [ ] **P1** Detector de lacunas de conhecimento (decide quando consultar fonte externa).
- [ ] **P2** Núcleo cognitivo e Academy (aprendizado contínuo).

## 8. Fase 1 — itens P1 que ficaram de fora

- [ ] MFA (TOTP) e SSO OIDC.
- [ ] Refresh token e revogação.
- [ ] Exportação/exclusão de dados do usuário (LGPD).
- [ ] Streaming SSE no assistente.
- [ ] Redis para rate limit e cache (hoje em memória, instância única).
- [ ] Tailwind/Angular Material, se necessário (ADR-010).

## 9. Fases 3 a 8 (não iniciadas)

| Fase | Escopo | Critério de aceitação |
|---|---|---|
| 3 Multiagentes | NEXUS CORE (LangGraph), contratos tipados, limites de hops/tokens/tempo, revisão cruzada, memórias multi-tenant | CA3 |
| 4 Code Studio | Sandbox sem rede, plano → diff → aprovação → checkpoint/rollback | CA4 |
| 5 NEXUS LAB | SymPy/SciPy, unidades, simulações quântica/orbital/robótica/estrutural | CA5 |
| 6 Inteligência científica | Neo4j, Graph RAG, contradições, pesquisa profunda | — |
| 7 Evolução supervisionada | Avaliações, feedback, fine-tuning com aprovação e rollback | — |
| 8 Produção | Kubernetes/Helm/Terraform, CI/CD, observabilidade, SAST/DAST/SCA/SBOM, testes de carga, DR, SLOs | — |

## 10. Administração e operação

- [ ] **P1** Tela de administração do Ollama no frontend (modelos instalados, pull, remoção, estado).
- [ ] **P1** Backup e restauração (volume `ollama_models`, banco, configuração).
- [ ] **P1** Análise de segurança (SAST/DAST/SCA); CSP do nginx e armazenamento do JWT em `sessionStorage` ainda não verificados em execução.
- [ ] **P2** Métricas reais de uso do Ollama no dashboard.

## 11. Documentação a atualizar

- [ ] `status.md`: só descreve a Fase 1; adicionar a seção NEXUS 3.0 com comandos, evidências e impedimentos reais após a validação da seção 1.
- [ ] `architecture.md`: registrar ADRs (Ollama nativo por zip com versão fixa e SHA-256, pacotes como Modelfiles, perfil LIGHT, `.env` único na raiz).
- [ ] `development.md`: revisar a tabela de variáveis frente ao `.env.example` da raiz.
- [ ] READMEs de `scripts/` e das subpastas de `ollama/` (`config`, `model-registry`, `modelfiles`, `bootstrap`, `tests`).
- [ ] Desvio a registrar: o Compose permanece em `docker/`, não na raiz.

## 12. Limpeza do repositório

Arquivos temporários na raiz, gerados durante a instalação, a apagar: `dl2.log`, `dl3.log`, `dl3.exit`, `poll*.txt`, `pytest.txt`, `status-now.txt`, `plan.out.txt`, `plan.exit.txt` e qualquer `*.log`/`*.exit` restante.

## 13. Limitações do ambiente atual

Para escolher uma máquina que rode todos os perfis, veja [requisitos-hardware.md](requisitos-hardware.md).

- Windows 11, 7,7 GB de RAM (~1,3 GB livres em alguns momentos), disco C: com ~7 GB livres, sem GPU dedicada, sem Docker, sem Linux.
- Terminal do editor perde o PATH e atrasa a saída; use arquivos de log.
- Scripts `.ps1` exigem `powershell -NoProfile -ExecutionPolicy Bypass -File ...` (política de execução).

## Ordem sugerida

1. Seção 1 (validar o que já foi instalado).
2. Seção 2 (`pack` no backend e na UI).
3. Seção 11 e 12 (documentação e limpeza).
4. Seção 6 (memória e RAG), que habilita a seção 5.
5. Seção 7 (provedores externos) e seção 3 em hardware com Docker/Linux.
