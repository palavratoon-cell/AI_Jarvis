package com.nexus.platform.auth;

import com.nexus.platform.audit.AuditService;
import com.nexus.platform.common.ApiException;
import com.nexus.platform.config.NexusProperties;
import com.nexus.platform.security.JwtService;
import com.nexus.platform.user.User;
import com.nexus.platform.user.UserDto;
import com.nexus.platform.user.UserRepository;
import java.time.Duration;
import java.time.Instant;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    public record LoginResult(String accessToken, String tokenType, long expiresIn, UserDto user) {}

    private static final String GENERIC = "Credenciais inválidas";

    private final UserRepository users;
    private final PasswordEncoder encoder;
    private final JwtService jwt;
    private final AuditService audit;
    private final NexusProperties props;
    /** Hash descartável para equalizar o tempo de resposta quando o e-mail não existe. */
    private final String dummyHash;

    public AuthService(UserRepository users, PasswordEncoder encoder, JwtService jwt, AuditService audit,
                       NexusProperties props) {
        this.users = users;
        this.encoder = encoder;
        this.jwt = jwt;
        this.audit = audit;
        this.props = props;
        this.dummyHash = encoder.encode("nexus-dummy-password");
    }

    @Transactional(noRollbackFor = ApiException.class)
    public LoginResult login(String email, String password, String ip) {
        String normalized = email.trim().toLowerCase();
        User user = users.findByEmail(normalized).orElse(null);
        if (user == null) {
            encoder.matches(password, dummyHash);
            audit.record(null, "LOGIN", normalized, "FAILURE", ip);
            throw new ApiException(HttpStatus.UNAUTHORIZED, "invalid_credentials", GENERIC);
        }
        Instant now = Instant.now();
        if (user.isLocked(now) || !user.isEnabled()) {
            encoder.matches(password, dummyHash);
            audit.record(user.getId(), "LOGIN", normalized, user.isEnabled() ? "LOCKED" : "DISABLED", ip);
            throw new ApiException(HttpStatus.UNAUTHORIZED, "invalid_credentials", GENERIC);
        }
        if (!encoder.matches(password, user.getPasswordHash())) {
            user.registerFailure(props.security().maxFailedAttempts(),
                    Duration.ofMinutes(props.security().lockMinutes()), now);
            users.save(user);
            audit.record(user.getId(), "LOGIN", normalized, "FAILURE", ip);
            throw new ApiException(HttpStatus.UNAUTHORIZED, "invalid_credentials", GENERIC);
        }
        user.registerSuccess();
        users.save(user);
        audit.record(user.getId(), "LOGIN", normalized, "SUCCESS", ip);
        return new LoginResult(jwt.issue(user), "Bearer", jwt.ttlSeconds(), UserDto.from(user));
    }
}
