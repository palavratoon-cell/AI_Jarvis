package com.nexus.platform.audit;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/audit")
public class AuditController {

    public record AuditDto(UUID id, UUID userId, String action, String target, String outcome, String ip,
                           Instant createdAt) {}

    private final AuditLogRepository repository;

    public AuditController(AuditLogRepository repository) {
        this.repository = repository;
    }

    @GetMapping
    public List<AuditDto> latest() {
        return repository.findTop100ByOrderByCreatedAtDesc().stream()
                .map(a -> new AuditDto(a.getId(), a.getUserId(), a.getAction(), a.getTarget(), a.getOutcome(),
                        a.getIp(), a.getCreatedAt()))
                .toList();
    }
}
