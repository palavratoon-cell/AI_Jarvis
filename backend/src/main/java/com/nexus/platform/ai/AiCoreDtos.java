package com.nexus.platform.ai;

import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import java.util.List;

/** Contratos do ai-core (ver documentation/contracts.md). Serialização em snake_case. */
public final class AiCoreDtos {
    private AiCoreDtos() {}

    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public record Msg(String role, String content) {}

    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public record ChatRequest(String mode, String agentId, List<Msg> messages, int maxOutputTokens,
                              double temperature, boolean requireLocal) {}

    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public record Usage(int promptTokens, int completionTokens, double costUsd, boolean estimated) {}

    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public record ChatResponse(Msg message, String agentId, String mode, String provider, String model, Usage usage,
                               long latencyMs, boolean cached, List<String> redactions, String evidenceStatus,
                               String notice) {}
}
