package com.nexus.platform.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "nexus")
public record NexusProperties(
        Jwt jwt,
        AiCore aiCore,
        BootstrapAdmin bootstrapAdmin,
        Cors cors,
        Security security,
        RateLimit rateLimit) {

    public record Jwt(String secret, int ttlMinutes) {}

    public record AiCore(String baseUrl, String serviceToken, int readTimeoutSeconds) {}

    public record BootstrapAdmin(String email, String password) {}

    public record Cors(String allowedOrigins) {}

    public record Security(int maxFailedAttempts, int lockMinutes) {}

    public record RateLimit(int loginPerMinute, int chatPerMinute) {}
}
