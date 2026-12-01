# Segurança — Requisitos e Threat Model

## Requisitos (status na Fase 1)
| Requisito | Status |
|---|---|
| Autenticação local (BCrypt), bloqueio por tentativas | Implementado |
| RBAC (USER, RESEARCHER, ENGINEER, ADMIN, AUDITOR) | Implementado (ADMIN/demais) |
| ABAC (atributos: projeto, org, criticidade) | Backlog (Fase 3) |
| MFA, SSO/OIDC | Backlog P1 — **não implementado** |
| Segredos fora do código (env) | Implementado; validação de tamanho do segredo JWT na inicialização |
| TLS em trânsito | Responsabilidade do proxy/ingress; não configurado no Compose local |
| Criptografia em repouso | Delegada ao armazenamento (PostgreSQL/volume); não configurada |
| Auditoria de login, chat, gestão de usuários | Implementado |
| Rate limiting | Implementado (backend, por usuário/IP, em memória — instância única) |
| Isolamento entre usuários | Implementado (conversas por `user_id` do token) |
| Redação de dados sensíveis antes de provedor externo | Implementado (CPF, CNPJ, e-mail, cartão, chaves/JWT) |
| Proteção contra prompt injection | Parcial: papel `system` bloqueado no cliente; delimitação de conteúdo externo na Fase 2 |
| Sandbox de execução | Fase 4 |
| SAST/DAST/SCA/SBOM | Fase 8 (pipeline); `pip-audit`/OWASP Dependency-Check no backlog |
| LGPD / retenção | Política documentada, mecanismo de exclusão por usuário no backlog P1 |

## Threat model (STRIDE resumido)
| Ameaça | Vetor | Mitigação |
|---|---|---|
| Spoofing | Força bruta de login | BCrypt, bloqueio temporário, rate limit, mensagens de erro genéricas |
| Spoofing | Chamada direta ao ai-core | Rede interna + `X-Service-Token` comparado em tempo constante |
| Tampering | Alteração de JWT | Assinatura HS256 com segredo ≥ 32 bytes; expiração curta |
| Repudiation | Negar ação | `audit_log` imutável por aplicação (sem endpoints de alteração) |
| Information disclosure | Vazamento de PII a provedor externo | Redação + `require_local` + modelos locais prioritários para privacidade |
| Information disclosure | Acesso a conversa alheia | Consulta sempre por `user_id` do token; teste de isolamento |
| Information disclosure | Segredos em logs | Não logar corpos de requisição nem chaves |
| DoS | Flood / prompts enormes | Rate limit, limite de tamanho de entrada, limite de tokens e orçamento diário por modelo |
| Elevation of privilege | Cliente injeta `system` | Rejeição no contrato (422) |
| Elevation of privilege | Prompt injection via documentos | Fase 2: conteúdo rotulado como dado; agentes sem ferramentas de escrita por padrão |
| Poisoning | Documentos adulterados | Fase 2: hash, validação de origem, quarentena e revisão antes de publicar |
| Autonomia indevida | Agente altera a si próprio | Sem ferramentas de escrita em código/modelos/regras; aprovação humana |

## Sistemas críticos
Respostas sobre aeronáutica, espacial, robótica e controle industrial exibirão aviso permanente de validação profissional independente; controle de dispositivos físicos exigirá simulação prévia, limites operacionais e aprovação humana (Fases 3–5).
