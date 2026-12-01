package com.nexus.platform.user;

import com.nexus.platform.config.NexusProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/** Cria o primeiro administrador a partir de variáveis de ambiente, somente se não houver usuários. */
@Component
public class AdminBootstrap implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(AdminBootstrap.class);

    private final UserRepository users;
    private final PasswordEncoder encoder;
    private final NexusProperties props;

    public AdminBootstrap(UserRepository users, PasswordEncoder encoder, NexusProperties props) {
        this.users = users;
        this.encoder = encoder;
        this.props = props;
    }

    @Override
    public void run(ApplicationArguments args) {
        if (users.count() > 0) return;
        String email = props.bootstrapAdmin().email();
        String password = props.bootstrapAdmin().password();
        if (email == null || email.isBlank() || password == null || password.isBlank()) {
            log.warn("Nenhum usuário existe e NEXUS_BOOTSTRAP_ADMIN_EMAIL/PASSWORD não foram definidos: "
                    + "ninguém conseguirá autenticar.");
            return;
        }
        if (password.length() < 12) {
            throw new IllegalStateException("NEXUS_BOOTSTRAP_ADMIN_PASSWORD deve ter ao menos 12 caracteres");
        }
        users.save(new User(email, "Administrador", encoder.encode(password), Role.ADMIN));
        log.info("Administrador inicial criado: {}", email.trim().toLowerCase());
    }
}
