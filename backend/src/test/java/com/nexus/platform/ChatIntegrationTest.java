package com.nexus.platform;

import static org.hamcrest.Matchers.hasSize;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.nexus.platform.ai.AiCoreDtos;
import com.nexus.platform.common.ApiException;
import com.nexus.platform.user.Role;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;

class ChatIntegrationTest extends IntegrationTestBase {

    @BeforeEach
    void stubAiCore() {
        when(aiCore.chat(any())).thenAnswer(inv -> {
            AiCoreDtos.ChatRequest r = inv.getArgument(0);
            String last = r.messages().get(r.messages().size() - 1).content();
            return new AiCoreDtos.ChatResponse(new AiCoreDtos.Msg("assistant", "eco: " + last),
                    r.agentId() == null ? "nexus-core" : r.agentId(), r.mode(), "ollama-local", "m1",
                    new AiCoreDtos.Usage(10, 5, 0.5, false), 120, false, List.of(), "unverified_parametric",
                    "Resposta baseada no conhecimento interno do modelo");
        });
    }

    private String chatBody(Object conversationId, String message) throws Exception {
        java.util.Map<String, Object> m = new java.util.HashMap<>();
        m.put("message", message);
        m.put("mode", "assistant");
        if (conversationId != null) m.put("conversationId", conversationId);
        return json.writeValueAsString(m);
    }

    @Test
    void chatPersistsConversationAndKeepsHistory() throws Exception {
        String token = tokenFor(uniqueEmail("chat"), Role.USER);

        String first = mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content(chatBody(null, "O que é PID?")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.message.role").value("assistant"))
                .andExpect(jsonPath("$.message.content").value("eco: O que é PID?"))
                .andExpect(jsonPath("$.evidenceStatus").value("unverified_parametric"))
                .andExpect(jsonPath("$.notice").isNotEmpty())
                .andReturn().getResponse().getContentAsString();
        String convId = json.readTree(first).get("conversationId").asText();

        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content(chatBody(convId, "E o termo derivativo?")))
                .andExpect(status().isOk());

        ArgumentCaptor<AiCoreDtos.ChatRequest> captor = ArgumentCaptor.forClass(AiCoreDtos.ChatRequest.class);
        verify(aiCore, org.mockito.Mockito.atLeast(2)).chat(captor.capture());
        AiCoreDtos.ChatRequest second = captor.getValue();
        assertEquals(3, second.messages().size()); // user, assistant, user
        assertEquals("user", second.messages().get(2).role());

        mvc.perform(get("/api/conversations/" + convId).header("Authorization", bearer(token)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.messages", hasSize(4)))
                .andExpect(jsonPath("$.conversation.title").value("O que é PID?"));
        mvc.perform(get("/api/conversations").header("Authorization", bearer(token)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(1)));
    }

    @Test
    void usersCannotReadOrContinueEachOthersConversations() throws Exception {
        String alice = tokenFor(uniqueEmail("alice"), Role.USER);
        String bob = tokenFor(uniqueEmail("bob"), Role.USER);
        String res = mvc.perform(post("/api/chat").header("Authorization", bearer(alice))
                        .contentType(MediaType.APPLICATION_JSON).content(chatBody(null, "segredo da alice")))
                .andReturn().getResponse().getContentAsString();
        String convId = json.readTree(res).get("conversationId").asText();

        mvc.perform(get("/api/conversations/" + convId).header("Authorization", bearer(bob)))
                .andExpect(status().isNotFound());
        mvc.perform(post("/api/chat").header("Authorization", bearer(bob))
                .contentType(MediaType.APPLICATION_JSON).content(chatBody(convId, "oi"))).andExpect(status().isNotFound());
        mvc.perform(get("/api/conversations").header("Authorization", bearer(bob)))
                .andExpect(jsonPath("$", hasSize(0)));
    }

    @Test
    void validatesInput() throws Exception {
        String token = tokenFor(uniqueEmail("val"), Role.USER);
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                .contentType(MediaType.APPLICATION_JSON).content("{\"message\":\"\"}")).andExpect(status().isBadRequest());
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"message\":\"x\",\"mode\":\"hack\"}"))
                .andExpect(status().isBadRequest());
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"message\":\"x\",\"agentId\":\"A;DROP\"}"))
                .andExpect(status().isBadRequest());
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                .contentType(MediaType.APPLICATION_JSON)
                .content(json.writeValueAsString(Map.of("message", "a".repeat(20001))))).andExpect(status().isBadRequest());
        verify(aiCore, never()).chat(any());
    }

    @Test
    void aiCoreErrorsAreMappedAndNothingIsPersisted() throws Exception {
        String token = tokenFor(uniqueEmail("err"), Role.USER);
        doThrow(new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "no_provider_available",
                "nenhum modelo disponível")).when(aiCore).chat(any());
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content(chatBody(null, "oi")))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.code").value("no_provider_available"));
        mvc.perform(get("/api/conversations").header("Authorization", bearer(token)))
                .andExpect(jsonPath("$", hasSize(0)));

        doThrow(new ApiException(HttpStatus.NOT_IMPLEMENTED, "mode_not_available",
                "Modo indisponível")).when(aiCore).chat(any());
        mvc.perform(post("/api/chat").header("Authorization", bearer(token))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"message\":\"x\",\"mode\":\"council\"}"))
                .andExpect(status().isNotImplemented());
    }

    @Test
    void catalogEndpointsRequireAuthAndProxyAiCore() throws Exception {
        mvc.perform(get("/api/agents")).andExpect(status().isUnauthorized());
        when(aiCore.agents()).thenReturn(List.of(Map.of("id", "nexus-core", "status", "active")));
        String token = tokenFor(uniqueEmail("cat"), Role.USER);
        mvc.perform(get("/api/agents").header("Authorization", bearer(token)))
                .andExpect(status().isOk()).andExpect(jsonPath("$[0].id").value("nexus-core"));
    }
}
