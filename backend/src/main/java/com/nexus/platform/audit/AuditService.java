package com.nexus.platform.audit;

import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/** Registro append-only de operações. Nunca recebe conteúdo de mensagens, senhas ou tokens. */
@Service
public class AuditService {

    private final AuditLogRepository repository;

    public AuditService(AuditLogRepository repository) {
        this.repository = repository;
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void record(UUID userId, String action, String target, String outcome, String ip) {
        repository.save(new AuditLog(userId, action, target, outcome, ip));
    }
}
