package com.nexus.platform.user;

import com.nexus.platform.audit.AuditService;
import com.nexus.platform.common.ApiException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/users")
public class UserController {

    public record CreateUserRequest(
            @NotBlank @Email @Size(max = 254) String email,
            @NotBlank @Size(max = 120) String displayName,
            @NotBlank @Size(min = 12, max = 128, message = "A senha deve ter entre 12 e 128 caracteres") String password,
            @NotNull Role role) {}

    public record UpdateUserRequest(Role role, Boolean enabled) {}

    private final UserRepository users;
    private final PasswordEncoder encoder;
    private final AuditService audit;

    public UserController(UserRepository users, PasswordEncoder encoder, AuditService audit) {
        this.users = users;
        this.encoder = encoder;
        this.audit = audit;
    }

    @GetMapping
    public List<UserDto> list() {
        return users.findAll().stream().map(UserDto::from).toList();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public UserDto create(@Valid @RequestBody CreateUserRequest body, Authentication auth, HttpServletRequest req) {
        String email = body.email().trim().toLowerCase();
        if (users.existsByEmail(email)) {
            throw new ApiException(HttpStatus.CONFLICT, "email_in_use", "E-mail já cadastrado");
        }
        if (body.password().toLowerCase().contains(email.split("@")[0]) && email.split("@")[0].length() >= 4) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "weak_password", "A senha não pode conter o nome do e-mail");
        }
        User user = users.save(new User(email, body.displayName(), encoder.encode(body.password()), body.role()));
        audit.record(UUID.fromString(auth.getName()), "USER_CREATE", user.getId().toString(), "SUCCESS",
                req.getRemoteAddr());
        return UserDto.from(user);
    }

    @PatchMapping("/{id}")
    @Transactional
    public UserDto update(@PathVariable UUID id, @RequestBody UpdateUserRequest body, Authentication auth,
                          HttpServletRequest req) {
        UUID actor = UUID.fromString(auth.getName());
        User user = users.findById(id)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "user_not_found", "Usuário não encontrado"));
        if (actor.equals(id) && (Boolean.FALSE.equals(body.enabled())
                || (body.role() != null && body.role() != Role.ADMIN))) {
            throw new ApiException(HttpStatus.CONFLICT, "self_lockout",
                    "Um administrador não pode desabilitar ou rebaixar a própria conta");
        }
        if (body.role() != null) user.setRole(body.role());
        if (body.enabled() != null) user.setEnabled(body.enabled());
        users.save(user);
        audit.record(actor, "USER_UPDATE", id.toString(), "SUCCESS", req.getRemoteAddr());
        return UserDto.from(user);
    }
}
