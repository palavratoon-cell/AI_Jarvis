package com.nexus.platform.ai;

import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Catálogo de agentes, modos e modelos (proxy autenticado do ai-core; nunca expõe segredos). */
@RestController
@RequestMapping("/api")
public class CatalogController {

    private final AiCoreClient aiCore;

    public CatalogController(AiCoreClient aiCore) {
        this.aiCore = aiCore;
    }

    @GetMapping("/agents")
    public List<Map<String, Object>> agents() {
        return aiCore.agents();
    }

    @GetMapping("/modes")
    public List<Map<String, Object>> modes() {
        return aiCore.modes();
    }

    @GetMapping("/models")
    public List<Map<String, Object>> models() {
        return aiCore.models();
    }
}
