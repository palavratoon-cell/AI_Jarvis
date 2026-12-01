package com.nexus.platform.chat;

import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ConversationRepository extends JpaRepository<Conversation, UUID> {
    Optional<Conversation> findByIdAndUserId(UUID id, UUID userId);

    List<Conversation> findTop50ByUserIdOrderByUpdatedAtDesc(UUID userId);

    long countByUserId(UUID userId);
}
