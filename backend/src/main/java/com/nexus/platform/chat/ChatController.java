package com.nexus.platform.chat;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ChatController {

    private final ChatService service;

    public ChatController(ChatService service) {
        this.service = service;
    }

    @PostMapping("/api/chat")
    public ChatDtos.ChatReply chat(@Valid @RequestBody ChatDtos.ChatRequest body, Authentication auth,
                                   HttpServletRequest req) {
        return service.chat(UUID.fromString(auth.getName()), body, req.getRemoteAddr());
    }

    @GetMapping("/api/conversations")
    public List<ChatDtos.ConversationSummary> list(Authentication auth) {
        return service.list(UUID.fromString(auth.getName()));
    }

    @GetMapping("/api/conversations/{id}")
    public ChatDtos.ConversationDetail get(@PathVariable UUID id, Authentication auth) {
        return service.get(UUID.fromString(auth.getName()), id);
    }
}
