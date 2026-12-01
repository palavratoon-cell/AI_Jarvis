package com.nexus.platform;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.nexus.platform.config.NexusProperties;
import com.nexus.platform.security.FixedWindowLimiter;
import com.nexus.platform.security.JwtService;
import com.nexus.platform.user.Role;
import com.nexus.platform.user.User;
import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.atomic.AtomicLong;
import org.junit.jupiter.api.Test;

class UnitTests {

    @Test
    void limiterBlocksAfterLimitAndResetsAfterWindow() {
        AtomicLong now = new AtomicLong(0);
        FixedWindowLimiter limiter = new FixedWindowLimiter(Duration.ofMinutes(1), now::get);
        for (int i = 0; i < 3; i++) assertTrue(limiter.tryAcquire("k", 3));
        assertFalse(limiter.tryAcquire("k", 3));
        assertTrue(limiter.tryAcquire("outra", 3));
        now.set(60_000);
        assertTrue(limiter.tryAcquire("k", 3));
    }

    @Test
    void jwtServiceRejectsWeakOrMissingSecret() {
        var weak = new NexusProperties(new NexusProperties.Jwt("curto", 30), null, null, null, null, null);
        assertThrows(IllegalStateException.class, () -> new JwtService(weak));
        var missing = new NexusProperties(new NexusProperties.Jwt("", 30), null, null, null, null, null);
        assertThrows(IllegalStateException.class, () -> new JwtService(missing));
    }

    @Test
    void userLocksAfterMaxFailuresAndUnlocksAfterDuration() {
        User u = new User("A@B.com", "A", "hash", Role.USER);
        Instant now = Instant.parse("2026-01-01T00:00:00Z");
        for (int i = 0; i < 4; i++) u.registerFailure(5, Duration.ofMinutes(15), now);
        assertFalse(u.isLocked(now));
        u.registerFailure(5, Duration.ofMinutes(15), now);
        assertTrue(u.isLocked(now.plusSeconds(60)));
        assertFalse(u.isLocked(now.plus(Duration.ofMinutes(16))));
        assertTrue(u.getEmail().equals("a@b.com"));
    }
}
