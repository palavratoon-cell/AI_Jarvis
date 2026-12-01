package com.nexus.platform;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.nexus.platform.ai.AiCoreClient;
import com.nexus.platform.user.Role;
import com.nexus.platform.user.User;
import com.nexus.platform.user.UserRepository;
import java.util.Map;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
public abstract class IntegrationTestBase {

    public static final String PASSWORD = "Str0ng-Test-Pass-9";

    @Autowired protected MockMvc mvc;
    @Autowired protected UserRepository users;
    @Autowired protected PasswordEncoder encoder;
    @Autowired protected ObjectMapper json;
    @MockitoBean protected AiCoreClient aiCore;

    protected User createUser(String email, Role role) {
        return users.findByEmail(email).orElseGet(() ->
                users.save(new User(email, "Teste " + role, encoder.encode(PASSWORD), role)));
    }

    protected String uniqueEmail(String prefix) {
        return prefix + "-" + UUID.randomUUID().toString().substring(0, 8) + "@nexus.test";
    }

    protected String login(String email, String password) throws Exception {
        String body = mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content(json.writeValueAsString(Map.of("email", email, "password", password))))
                .andReturn().getResponse().getContentAsString();
        JsonNode node = json.readTree(body);
        return node.has("accessToken") ? node.get("accessToken").asText() : null;
    }

    protected String tokenFor(String email, Role role) throws Exception {
        createUser(email, role);
        return login(email, PASSWORD);
    }

    protected static String bearer(String token) {
        return "Bearer " + token;
    }
}
