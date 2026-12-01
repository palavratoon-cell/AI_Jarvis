package com.nexus.platform.security;

import com.nexus.platform.config.NexusProperties;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.time.Duration;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Limita login (por IP) e chat (por usuário). Usa o IP da conexão; atrás de proxy reverso, configure
 * o encaminhamento de cabeçalhos no servidor (não confiamos em X-Forwarded-For por padrão).
 * Não é um bean: é instanciado apenas na cadeia do Spring Security para não executar duas vezes.
 */
public class RateLimitFilter extends OncePerRequestFilter {

    private final FixedWindowLimiter limiter = new FixedWindowLimiter(Duration.ofMinutes(1));
    private final NexusProperties props;

    public RateLimitFilter(NexusProperties props) {
        this.props = props;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String key = null;
        int limit = 0;
        if (HttpMethod.POST.matches(req.getMethod())) {
            String path = req.getRequestURI();
            if (path.equals("/api/auth/login")) {
                key = "login:" + req.getRemoteAddr();
                limit = props.rateLimit().loginPerMinute();
            } else if (path.equals("/api/chat")) {
                Authentication auth = SecurityContextHolder.getContext().getAuthentication();
                key = "chat:" + (auth != null ? auth.getName() : req.getRemoteAddr());
                limit = props.rateLimit().chatPerMinute();
            }
        }
        if (key != null && !limiter.tryAcquire(key, limit)) {
            res.setStatus(429);
            res.setHeader("Retry-After", "60");
            res.setContentType(MediaType.APPLICATION_PROBLEM_JSON_VALUE);
            res.getWriter().write("{\"status\":429,\"code\":\"rate_limited\",\"detail\":\"Limite de requisições excedido\"}");
            return;
        }
        chain.doFilter(req, res);
    }
}
