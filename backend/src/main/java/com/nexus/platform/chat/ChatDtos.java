package com.nexus.platform.chat;

import com.nexus.platform.ai.AiCoreDtos;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

public final class ChatDtos {
    private ChatDtos() {}

    public record ChatRequest(
            UUID conversationId,
            @Pattern(regexp = "assistant|specialist|deep_research|engineering|development|simulation|council|learning|audit|innovation",
                    message = "Modo desconhecido") String mode,
            @Size(max = 60) @Pattern(regexp = "[a-z0-9-]*", message = "agentId inválido") String agentId,
            @NotBlank @Size(max = 20000) String message,
            Boolean requireLocal) {}

    public record MessageDto(UUID id, String role, String content, String evidenceStatus, String agentId,
                             Instant createdAt) {
        static MessageDto from(Message m) {
            return new MessageDto(m.getId(), m.getRole(), m.getContent(), m.getEvidenceStatus(), m.getAgentId(),
                    m.getCreatedAt());
        }
    }

    public record ChatReply(UUID conversationId, MessageDto message, String agentId, String mode, String provider,
                            String model, AiCoreDtos.Usage usage, long latencyMs, boolean cached,
                            List<String> redactions, String evidenceStatus, String notice) {}

    public record ConversationSummary(UUID id, String title, String mode, String agentId, Instant updatedAt) {
        static ConversationSummary from(Conversation c) {
            return new ConversationSummary(c.getId(), c.getTitle(), c.getMode(), c.getAgentId(), c.getUpdatedAt());
        }
    }

    public record ConversationDetail(ConversationSummary conversation, List<MessageDto> messages) {}
}
