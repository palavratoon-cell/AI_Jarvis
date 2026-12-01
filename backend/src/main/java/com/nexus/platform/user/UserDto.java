package com.nexus.platform.user;

import java.time.Instant;
import java.util.UUID;

public record UserDto(UUID id, String email, String displayName, Role role, boolean enabled, Instant createdAt) {
    public static UserDto from(User u) {
        return new UserDto(u.getId(), u.getEmail(), u.getDisplayName(), u.getRole(), u.isEnabled(), u.getCreatedAt());
    }
}
