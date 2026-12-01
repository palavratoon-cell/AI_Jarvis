package com.nexus.platform;

import static org.hamcrest.Matchers.hasItem;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.nexus.platform.user.Role;
import com.nexus.platform.user.User;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class AuthAndUsersIntegrationTest extends IntegrationTestBase {

    private String loginBody(String email, String password) throws Exception {
        return json.writeValueAsString(Map.of("email", email, "password", password));
    }

    @Test
    void bootstrapAdminCanLoginAndGetsJwt() throws Exception {
        mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content(loginBody("ADMIN@nexus.test", "Admin-Test-Password-1")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.tokenType").value("Bearer"))
                .andExpect(jsonPath("$.expiresIn").value(1800))
                .andExpect(jsonPath("$.user.role").value("ADMIN"))
                .andExpect(jsonPath("$.user.passwordHash").doesNotExist());
    }

    @Test
    void wrongPasswordAndUnknownEmailGiveSameGenericError() throws Exception {
        String email = uniqueEmail("u");
        createUser(email, Role.USER);
        String a = mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content(loginBody(email, "senha-errada-123456")))
                .andExpect(status().isUnauthorized()).andReturn().getResponse().getContentAsString();
        String b = mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                        .content(loginBody("nao-existe@nexus.test", "senha-errada-123456")))
                .andExpect(status().isUnauthorized()).andReturn().getResponse().getContentAsString();
        org.junit.jupiter.api.Assertions.assertEquals(json.readTree(a).get("code"), json.readTree(b).get("code"));
        org.junit.jupiter.api.Assertions.assertEquals(json.readTree(a).get("detail"), json.readTree(b).get("detail"));
    }

    @Test
    void accountIsLockedAfterRepeatedFailures() throws Exception {
        String email = uniqueEmail("lock");
        createUser(email, Role.USER);
        for (int i = 0; i < 5; i++) {
            mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                    .content(loginBody(email, "errada-errada-123"))).andExpect(status().isUnauthorized());
        }
        // senha correta também é recusada enquanto bloqueada
        mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content(loginBody(email, PASSWORD))).andExpect(status().isUnauthorized());
        User u = users.findByEmail(email).orElseThrow();
        org.junit.jupiter.api.Assertions.assertNotNull(u.getLockedUntil());
    }

    @Test
    void disabledUserCannotLoginAndExistingTokenStopsWorking() throws Exception {
        String email = uniqueEmail("dis");
        String token = tokenFor(email, Role.USER);
        assertNotNull(token);
        mvc.perform(get("/api/auth/me").header("Authorization", bearer(token))).andExpect(status().isOk());

        User u = users.findByEmail(email).orElseThrow();
        u.setEnabled(false);
        users.save(u);

        mvc.perform(get("/api/auth/me").header("Authorization", bearer(token))).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content(loginBody(email, PASSWORD))).andExpect(status().isUnauthorized());
    }

    @Test
    void protectedEndpointsRequireValidToken() throws Exception {
        mvc.perform(get("/api/auth/me")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/conversations")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/dashboard")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/auth/me").header("Authorization", "Bearer abc.def.ghi"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void tamperedTokenIsRejected() throws Exception {
        String token = tokenFor(uniqueEmail("tamper"), Role.USER);
        String[] parts = token.split("\\.");
        String forged = parts[0] + "." + parts[1] + "." + "A".repeat(parts[2].length());
        mvc.perform(get("/api/auth/me").header("Authorization", bearer(forged))).andExpect(status().isUnauthorized());
    }

    @Test
    void validationErrorsReturnProblemDetail() throws Exception {
        mvc.perform(post("/api/auth/login").contentType(MediaType.APPLICATION_JSON).content("{\"email\":\"\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("validation_error"));
    }

    @Test
    void onlyAdminCanManageUsers() throws Exception {
        String user = tokenFor(uniqueEmail("plain"), Role.USER);
        String admin = login("admin@nexus.test", "Admin-Test-Password-1");

        mvc.perform(get("/api/users").header("Authorization", bearer(user))).andExpect(status().isForbidden());
        mvc.perform(get("/api/users").header("Authorization", bearer(admin))).andExpect(status().isOk());

        String newEmail = uniqueEmail("new");
        String create = json.writeValueAsString(Map.of("email", newEmail, "displayName", "Novo",
                "password", "Outra-Senha-Forte-1", "role", "ENGINEER"));
        mvc.perform(post("/api/users").header("Authorization", bearer(user)).contentType(MediaType.APPLICATION_JSON)
                .content(create)).andExpect(status().isForbidden());
        mvc.perform(post("/api/users").header("Authorization", bearer(admin)).contentType(MediaType.APPLICATION_JSON)
                        .content(create))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.role").value("ENGINEER"))
                .andExpect(jsonPath("$.password").doesNotExist());
        mvc.perform(post("/api/users").header("Authorization", bearer(admin)).contentType(MediaType.APPLICATION_JSON)
                .content(create)).andExpect(status().isConflict());

        String weak = json.writeValueAsString(Map.of("email", uniqueEmail("w"), "displayName", "W",
                "password", "curta", "role", "USER"));
        mvc.perform(post("/api/users").header("Authorization", bearer(admin)).contentType(MediaType.APPLICATION_JSON)
                .content(weak)).andExpect(status().isBadRequest());
    }

    @Test
    void adminCannotLockThemselvesOutAndRoleChangeAppliesImmediately() throws Exception {
        String admin = login("admin@nexus.test", "Admin-Test-Password-1");
        User self = users.findByEmail("admin@nexus.test").orElseThrow();
        mvc.perform(patch("/api/users/" + self.getId()).header("Authorization", bearer(admin))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"enabled\":false}"))
                .andExpect(status().isConflict());

        String email = uniqueEmail("promote");
        String token = tokenFor(email, Role.USER);
        User target = users.findByEmail(email).orElseThrow();
        mvc.perform(get("/api/users").header("Authorization", bearer(token))).andExpect(status().isForbidden());
        mvc.perform(patch("/api/users/" + target.getId()).header("Authorization", bearer(admin))
                        .contentType(MediaType.APPLICATION_JSON).content("{\"role\":\"ADMIN\"}"))
                .andExpect(status().isOk());
        mvc.perform(get("/api/users").header("Authorization", bearer(token))).andExpect(status().isOk());
    }

    @Test
    void auditLogRecordsLoginsAndIsRestricted() throws Exception {
        String email = uniqueEmail("aud");
        createUser(email, Role.USER);
        login(email, "errada-errada-123");
        String user = tokenFor(uniqueEmail("plain2"), Role.USER);
        String auditor = tokenFor(uniqueEmail("auditor"), Role.AUDITOR);
        mvc.perform(get("/api/audit").header("Authorization", bearer(user))).andExpect(status().isForbidden());
        mvc.perform(get("/api/audit").header("Authorization", bearer(auditor)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[*].action").value(hasItem("LOGIN")));
    }
}
