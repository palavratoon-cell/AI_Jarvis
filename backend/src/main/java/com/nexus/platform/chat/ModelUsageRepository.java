package com.nexus.platform.chat;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface ModelUsageRepository extends JpaRepository<ModelUsage, UUID> {

    record UsageRow(String provider, String model, Long requests, Long promptTokens, Long completionTokens,
                    BigDecimal costUsd, Double avgLatencyMs, Long cachedRequests) {}

    String SELECT = "select new com.nexus.platform.chat.ModelUsageRepository$UsageRow("
            + "u.provider, u.model, count(u), sum(u.promptTokens), sum(u.completionTokens), sum(u.costUsd), "
            + "avg(u.latencyMs), sum(case when u.cached = true then 1L else 0L end)) from ModelUsage u ";

    @Query(SELECT + "group by u.provider, u.model order by u.provider, u.model")
    List<UsageRow> aggregateAll();

    @Query(SELECT + "where u.userId = :userId group by u.provider, u.model order by u.provider, u.model")
    List<UsageRow> aggregateByUser(UUID userId);
}
