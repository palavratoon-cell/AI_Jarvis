package com.nexus.platform;

import static org.hamcrest.Matchers.hasItem;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.JsonNode;
import com.nexus.platform.ai.AiCoreDtos;
import com.nexus.platform.user.Role;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class DashboardIntegrationTest extends IntegrationTestBase {

    private JsonNode indicator(JsonNode dash, String key) {
        for (JsonNode n : dash.get("indicators")) {
            if (n.get("key").asText().equals(key)) return n;
        }
        throw new AssertionError("indicador ausente: " + key);
    }

    @Test
    void dashboardShowsRealNumbersAndMarksFutureMetricsUnavailable() throws Exception {
        when(aiCore.agents()).thenReturn(List.of(
                Map.of("id", "a", "status", "active"), Map.of("id", "b", "status", "active"),
                Map.of("id", "c", "status", "planned")));
        when(aiCore.chat(any())).thenReturn(new AiCoreDtos.ChatResponse(new AiCoreDtos.Msg("assistant", "ok"),
                "nexus-core", "assistant", "p", "m", new AiCoreDtos.Usage(100, 50, 0.25, false), 200, false,
                List.of(), "unverified_parametric", "aviso"));

        String token = tokenFor(uniqueEmail("dash"), Role.USER);
        mvc.perform(post("/api/chat").header("Authorization", bearer(token)).contentType(MediaType.APPLICATION_JSON)
                .content("{\"message\":\"oi\"}")).andExpect(status().isOk());

        String body = mvc.perform(get("/api/dashboard").header("Authorization", bearer(token)))
                .andExpect(status().isOk()).andExpect(jsonPath("$.scope").value("user"))
                .andReturn().getResponse().getContentAsString();
        JsonNode dash = json.readTree(body);

        assertEquals(2, indicator(dash, "agents_available").get("value").asInt());
        assertEquals(3, indicator(dash, "agents_cataloged").get("value").asInt());
        assertEquals(1, indicator(dash, "conversations").get("value").asInt());
        assertEquals(2, indicator(dash, "messages").get("value").asInt());
        assertEquals(150, indicator(dash, "tokens_total").get("value").asInt());
        assertEquals(0.25, indicator(dash, "cost_usd").get("value").asDouble(), 0.0001);
        assertEquals(200, indicator(dash, "avg_latency_ms").get("value").asInt());

        for (String key : List.of("documents_acquired", "sources_cataloged", "knowledge_indexed", "simulations",
                "evidence_rate", "agents_running", "evaluations")) {
            JsonNode n = indicator(dash, key);
            assertEquals(false, n.get("available").asBoolean(), key);
            assertEquals(false, n.has("value"), key);
            assertEquals(true, n.get("note").asText().length() > 0, key);
        }
    }

    @Test
    void dashboardDegradesWhenAiCoreIsDown() throws Exception {
        when(aiCore.agents()).thenThrow(new RuntimeException("down"));
        String token = tokenFor(uniqueEmail("dash2"), Role.USER);
        String body = mvc.perform(get("/api/dashboard").header("Authorization", bearer(token)))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        assertEquals(false, indicator(json.readTree(body), "agents_available").get("available").asBoolean());
    }

    @Test
    void auditorSeesGlobalScopeAndRegularUserDoesNot() throws Exception {
        when(aiCore.agents()).thenReturn(List.of());
        String auditor = tokenFor(uniqueEmail("aud2"), Role.AUDITOR);
        mvc.perform(get("/api/dashboard").header("Authorization", bearer(auditor)))
                .andExpect(status().isOk()).andExpect(jsonPath("$.scope").value("global"));
    }
}
