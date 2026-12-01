package com.nexus.platform.chat;

import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface MessageRepository extends JpaRepository<Message, UUID> {
    List<Message> findByConversationIdOrderByCreatedAtAsc(UUID conversationId);

    List<Message> findTop20ByConversationIdOrderByCreatedAtDesc(UUID conversationId);

    @Query("select count(m) from Message m where m.conversationId in "
            + "(select c.id from Conversation c where c.userId = :userId)")
    long countByUser(UUID userId);
}
