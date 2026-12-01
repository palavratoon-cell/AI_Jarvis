package com.nexus.platform.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.nexus.platform.common.ApiException;
import com.nexus.platform.config.NexusProperties;
import java.io.IOException;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Supplier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/** Cliente HTTP do ai-core. Traduz falhas em ApiException sem vazar detalhes internos. */
@Component
public class AiCoreClient {

    private static final Logger log = LoggerFactory.getLogger(AiCoreClient.class);
    private static final Set<Integer> PASSTHROUGH = Set.of(404, 413, 422, 501, 502, 503);

    private final RestClient client;
    private final ObjectMapper mapper;

    public AiCoreClient(NexusProperties props, RestClient.Builder builder, ObjectMapper mapper) {
        this.mapper = mapper;
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(5));
        factory.setReadTimeout(Duration.ofSeconds(props.aiCore().readTimeoutSeconds()));
        this.client = builder
                .baseUrl(props.aiCore().baseUrl())
                .requestFactory(factory)
                .defaultHeader("X-Service-Token", props.aiCore().serviceToken())
                .build();
    }

    public AiCoreDtos.ChatResponse chat(AiCoreDtos.ChatRequest request) {
        return call(() -> client.post().uri("/v1/chat").body(request)
                .retrieve().onStatus(s -> s.isError(), this::raise).body(AiCoreDtos.ChatResponse.class));
    }

    public List<Map<String, Object>> agents() {
        return call(() -> client.get().uri("/v1/agents").retrieve().onStatus(s -> s.isError(), this::raise)
                .body(new ParameterizedTypeReference<List<Map<String, Object>>>() {}));
    }

    public List<Map<String, Object>> models() {
        return call(() -> client.get().uri("/v1/models").retrieve().onStatus(s -> s.isError(), this::raise)
                .body(new ParameterizedTypeReference<List<Map<String, Object>>>() {}));
    }

    public List<Map<String, Object>> modes() {
        return call(() -> client.get().uri("/v1/modes").retrieve().onStatus(s -> s.isError(), this::raise)
                .body(new ParameterizedTypeReference<List<Map<String, Object>>>() {}));
    }

    private <T> T call(Supplier<T> action) {
        try {
            return action.get();
        } catch (ResourceAccessException e) {
            log.error("ai-core inacessível: {}", e.getClass().getSimpleName());
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "ai_core_unavailable",
                    "Serviço de inteligência artificial indisponível");
        }
    }

    private void raise(org.springframework.http.HttpRequest req,
                       org.springframework.http.client.ClientHttpResponse res) throws IOException {
        int status = res.getStatusCode().value();
        String code = "ai_core_error";
        String message = "Falha no serviço de inteligência artificial";
        try {
            JsonNode body = mapper.readTree(res.getBody());
            if (body.hasNonNull("error")) code = body.get("error").asText();
            if (body.hasNonNull("message")) message = body.get("message").asText();
        } catch (IOException ignored) {
            // corpo não-JSON: mantém mensagem genérica
        }
        if (status == 401 || status == 403) {
            log.error("ai-core recusou o token de serviço (status {}): verifique NEXUS_SERVICE_TOKEN", status);
            throw new ApiException(HttpStatus.BAD_GATEWAY, "ai_core_misconfigured", message);
        }
        if (PASSTHROUGH.contains(status)) {
            throw new ApiException(HttpStatus.valueOf(status), code, message);
        }
        log.error("ai-core respondeu status {} code {}", status, code);
        throw new ApiException(HttpStatus.BAD_GATEWAY, "ai_core_error", "Falha no serviço de inteligência artificial");
    }
}
