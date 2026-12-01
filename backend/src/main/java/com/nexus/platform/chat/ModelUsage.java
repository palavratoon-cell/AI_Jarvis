package com.nexus.platform.chat;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "model_usage")
public class ModelUsage {

    @Id
    private UUID id;

    @Column(name = "message_id", nullable = false)
    private UUID messageId;

    @Column(name = "user_id", nullable = false)
    private UUID userId;

    @Column(nullable = false, length = 80)
    private String provider;

    @Column(nullable = false, length = 120)
    private String model;

    @Column(name = "prompt_tokens", nullable = false)
    private int promptTokens;

    @Column(name = "completion_tokens", nullable = false)
    private int completionTokens;

    @Column(name = "cost_usd", nullable = false, precision = 14, scale = 6)
    private BigDecimal costUsd;

    @Column(name = "latency_ms", nullable = false)
    private int latencyMs;

    @Column(nullable = false)
    private boolean cached;

    @Column(name = "tokens_estimated", nullable = false)
    private boolean tokensEstimated;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    protected ModelUsage() {}

    public ModelUsage(UUID messageId, UUID userId, String provider, String model, int promptTokens,
                      int completionTokens, double costUsd, long latencyMs, boolean cached, boolean tokensEstimated) {
        this.id = UUID.randomUUID();
        this.messageId = messageId;
        this.userId = userId;
        this.provider = provider;
        this.model = model;
        this.promptTokens = promptTokens;
        this.completionTokens = completionTokens;
        this.costUsd = BigDecimal.valueOf(costUsd).setScale(6, RoundingMode.HALF_UP);
        this.latencyMs = (int) Math.min(latencyMs, Integer.MAX_VALUE);
        this.cached = cached;
        this.tokensEstimated = tokensEstimated;
        this.createdAt = Instant.now();
    }

    public UUID getId() { return id; }
    public UUID getUserId() { return userId; }
    public String getProvider() { return provider; }
    public String getModel() { return model; }
}
