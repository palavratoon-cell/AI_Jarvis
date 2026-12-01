package com.nexus.platform.chat;

import com.nexus.platform.ai.AiCoreClient;
import com.nexus.platform.ai.AiCoreDtos;
import com.nexus.platform.audit.AuditService;
import com.nexus.platform.common.ApiException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class ChatService {

    private final ConversationRepository conversations;
    private final MessageRepository messages;
    private final ModelUsageRepository usages;
    private final AiCoreClient aiCore;
    private final AuditService audit;
    private final TransactionTemplate tx;

    public ChatService(ConversationRepository conversations, MessageRepository messages, ModelUsageRepository usages,
                       AiCoreClient aiCore, AuditService audit, TransactionTemplate tx) {
        this.conversations = conversations;
        this.messages = messages;
        this.usages = usages;
        this.aiCore = aiCore;
        this.audit = audit;
        this.tx = tx;
    }

    /** Não mantém transação aberta durante a chamada ao ai-core. */
    public ChatDtos.ChatReply chat(UUID userId, ChatDtos.ChatRequest req, String ip) {
        String mode = req.mode() == null ? "assistant" : req.mode();

        List<AiCoreDtos.Msg> history = new ArrayList<>();
        if (req.conversationId() != null) {
            Conversation conv = conversations.findByIdAndUserId(req.conversationId(), userId)
                    .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "conversation_not_found",
                            "Conversa não encontrada"));
            List<Message> last = new ArrayList<>(messages.findTop20ByConversationIdOrderByCreatedAtDesc(conv.getId()));
            Collections.reverse(last);
            last.forEach(m -> history.add(new AiCoreDtos.Msg(m.getRole(), m.getContent())));
        }
        history.add(new AiCoreDtos.Msg("user", req.message()));

        AiCoreDtos.ChatResponse ai;
        try {
            ai = aiCore.chat(new AiCoreDtos.ChatRequest(mode, blankToNull(req.agentId()), history, 1024, 0.2,
                    Boolean.TRUE.equals(req.requireLocal())));
        } catch (ApiException e) {
            audit.record(userId, "CHAT", req.conversationId() == null ? null : req.conversationId().toString(),
                    "FAILURE:" + e.code(), ip);
            throw e;
        }

        return tx.execute(status -> {
            Conversation conv = req.conversationId() == null
                    ? conversations.save(new Conversation(userId, title(req.message()), mode, blankToNull(req.agentId())))
                    : conversations.findByIdAndUserId(req.conversationId(), userId).orElseThrow();
            messages.save(new Message(conv.getId(), "user", req.message(), null, null));
            Message reply = messages.save(new Message(conv.getId(), "assistant", ai.message().content(),
                    ai.evidenceStatus(), ai.agentId()));
            usages.save(new ModelUsage(reply.getId(), userId, ai.provider(), ai.model(), ai.usage().promptTokens(),
                    ai.usage().completionTokens(), ai.usage().costUsd(), ai.latencyMs(), ai.cached(),
                    ai.usage().estimated()));
            conv.touch();
            conversations.save(conv);
            audit.record(userId, "CHAT", conv.getId().toString(), "SUCCESS", ip);
            return new ChatDtos.ChatReply(conv.getId(), ChatDtos.MessageDto.from(reply), ai.agentId(), ai.mode(),
                    ai.provider(), ai.model(), ai.usage(), ai.latencyMs(), ai.cached(), ai.redactions(),
                    ai.evidenceStatus(), ai.notice());
        });
    }

    public List<ChatDtos.ConversationSummary> list(UUID userId) {
        return conversations.findTop50ByUserIdOrderByUpdatedAtDesc(userId).stream()
                .map(ChatDtos.ConversationSummary::from).toList();
    }

    public ChatDtos.ConversationDetail get(UUID userId, UUID id) {
        Conversation conv = conversations.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "conversation_not_found",
                        "Conversa não encontrada"));
        return new ChatDtos.ConversationDetail(ChatDtos.ConversationSummary.from(conv),
                messages.findByConversationIdOrderByCreatedAtAsc(conv.getId()).stream()
                        .map(ChatDtos.MessageDto::from).toList());
    }

    private static String title(String message) {
        String clean = message.strip().replaceAll("\\s+", " ");
        return clean.length() <= 60 ? clean : clean.substring(0, 57) + "...";
    }

    private static String blankToNull(String s) {
        return s == null || s.isBlank() ? null : s;
    }
}
