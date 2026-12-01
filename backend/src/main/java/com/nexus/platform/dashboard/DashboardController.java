package com.nexus.platform.dashboard;

import java.util.UUID;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/dashboard")
public class DashboardController {

    private final DashboardService service;

    public DashboardController(DashboardService service) {
        this.service = service;
    }

    /** ADMIN e AUDITOR veem métricas globais; os demais veem apenas as próprias. */
    @GetMapping
    public DashboardService.Dashboard get(Authentication auth) {
        boolean global = auth.getAuthorities().stream().map(GrantedAuthority::getAuthority)
                .anyMatch(a -> a.equals("ROLE_ADMIN") || a.equals("ROLE_AUDITOR"));
        return service.build(UUID.fromString(auth.getName()), global);
    }
}
