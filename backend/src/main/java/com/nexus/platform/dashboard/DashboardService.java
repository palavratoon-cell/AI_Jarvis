package com.nexus.platform.dashboard;

import com.nexus.platform.ai.AiCoreClient;
import com.nexus.platform.chat.ConversationRepository;
import com.nexus.platform.chat.MessageRepository;
import com.nexus.platform.chat.ModelUsageRepository;
import com.nexus.platform.chat.ModelUsageRepository.UsageRow;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * Indicadores reais. Métricas de fases ainda não implementadas retornam available=false com o motivo;
 * nunca são simuladas.
 */
@Service
public class DashboardService {

    private static final Logger log = LoggerFactory.getLogger(DashboardService.class);

    public record Indicator(String key, String label, Number value, String unit, boolean available, String note) {
        static Indicator of(String key, String label, Number value, String unit) {
            return new Indicator(key, label, value, unit, true, null);
        }

        static Indicator unavailable(String key, String label, String note) {
            return new Indicator(key, label, null, null, false, note);
        }
    }

    public record ModelUsageDto(String provider, String model, long requests, long promptTokens,
                                long completionTokens, BigDecimal costUsd, long avgLatencyMs, long cachedRequests) {}

    public record Dashboard(String scope, List<Indicator> indicators, List<ModelUsageDto> modelUsage) {}

    private final ConversationRepository conversations;
    private final MessageRepository messages;
    private final ModelUsageRepository usages;
    private final AiCoreClient aiCore;

    public DashboardService(ConversationRepository conversations, MessageRepository messages,
                            ModelUsageRepository usages, AiCoreClient aiCore) {
        this.conversations = conversations;
        this.messages = messages;
        this.usages = usages;
        this.aiCore = aiCore;
    }

    public Dashboard build(UUID userId, boolean global) {
        List<UsageRow> rows = global ? usages.aggregateAll() : usages.aggregateByUser(userId);
        long requests = rows.stream().mapToLong(r -> nz(r.requests())).sum();
        long promptTokens = rows.stream().mapToLong(r -> nz(r.promptTokens())).sum();
        long completionTokens = rows.stream().mapToLong(r -> nz(r.completionTokens())).sum();
        long cached = rows.stream().mapToLong(r -> nz(r.cachedRequests())).sum();
        BigDecimal cost = rows.stream().map(r -> r.costUsd() == null ? BigDecimal.ZERO : r.costUsd())
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        long latencyWeighted = rows.stream()
                .mapToLong(r -> Math.round((r.avgLatencyMs() == null ? 0 : r.avgLatencyMs()) * nz(r.requests()))).sum();

        List<Indicator> ind = new ArrayList<>();
        try {
            List<Map<String, Object>> agents = aiCore.agents();
            long active = agents.stream().filter(a -> "active".equals(a.get("status"))).count();
            ind.add(Indicator.of("agents_available", "Agentes disponíveis", active, "agentes"));
            ind.add(Indicator.of("agents_cataloged", "Agentes catalogados", agents.size(), "agentes"));
        } catch (RuntimeException e) {
            log.warn("Dashboard: catálogo de agentes indisponível ({})", e.getClass().getSimpleName());
            ind.add(Indicator.unavailable("agents_available", "Agentes disponíveis", "ai-core indisponível"));
        }
        ind.add(Indicator.unavailable("agents_running", "Agentes em execução", "Disponível na Fase 3 (multiagentes)"));
        long convCount = global ? conversations.count() : conversations.countByUserId(userId);
        long msgCount = global ? messages.count() : messages.countByUser(userId);
        ind.add(Indicator.of("conversations", "Conversas", convCount, "conversas"));
        ind.add(Indicator.of("messages", "Mensagens", msgCount, "mensagens"));
        ind.add(Indicator.of("model_requests", "Requisições a modelos", requests, "requisições"));
        ind.add(Indicator.of("tokens_total", "Tokens consumidos", promptTokens + completionTokens, "tokens"));
        ind.add(Indicator.of("cost_usd", "Custo operacional estimado", cost.setScale(4, RoundingMode.HALF_UP), "USD"));
        if (requests > 0) {
            ind.add(Indicator.of("avg_latency_ms", "Latência média de modelo", latencyWeighted / requests, "ms"));
            ind.add(Indicator.of("cache_hit_rate", "Taxa de cache", Math.round(100.0 * cached / requests), "%"));
        } else {
            ind.add(Indicator.unavailable("avg_latency_ms", "Latência média de modelo", "Sem requisições registradas"));
            ind.add(Indicator.unavailable("cache_hit_rate", "Taxa de cache", "Sem requisições registradas"));
        }
        ind.add(Indicator.unavailable("documents_acquired", "Documentos adquiridos", "Disponível na Fase 2"));
        ind.add(Indicator.unavailable("sources_cataloged", "Fontes científicas catalogadas", "Disponível na Fase 2"));
        ind.add(Indicator.unavailable("knowledge_indexed", "Conhecimentos indexados", "Disponível na Fase 2"));
        ind.add(Indicator.unavailable("researches", "Pesquisas realizadas", "Disponível na Fase 6"));
        ind.add(Indicator.unavailable("projects", "Projetos desenvolvidos", "Disponível na Fase 3"));
        ind.add(Indicator.unavailable("simulations", "Simulações executadas", "Disponível na Fase 5"));
        ind.add(Indicator.unavailable("evidence_rate", "Respostas sustentadas por evidências",
                "Requer RAG e avaliações (Fases 2 e 7)"));
        ind.add(Indicator.unavailable("evaluations", "Resultados de avaliações", "Disponível na Fase 7"));
        ind.add(Indicator.unavailable("compute", "Consumo de CPU/GPU/memória", "Disponível na Fase 8 (observabilidade)"));

        List<ModelUsageDto> usage = rows.stream().map(r -> new ModelUsageDto(r.provider(), r.model(),
                nz(r.requests()), nz(r.promptTokens()), nz(r.completionTokens()),
                r.costUsd() == null ? BigDecimal.ZERO : r.costUsd().setScale(4, RoundingMode.HALF_UP),
                Math.round(r.avgLatencyMs() == null ? 0 : r.avgLatencyMs()), nz(r.cachedRequests()))).toList();

        return new Dashboard(global ? "global" : "user", ind, usage);
    }

    private static long nz(Long v) {
        return v == null ? 0 : v;
    }
}
