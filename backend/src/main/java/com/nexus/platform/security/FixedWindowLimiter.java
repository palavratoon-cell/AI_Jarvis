package com.nexus.platform.security;

import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.LongSupplier;

/** Janela fixa por chave. Em memória: válido para instância única (ver backlog: Redis). */
public class FixedWindowLimiter {

    private record Window(long start, int count) {}

    private final long windowMillis;
    private final LongSupplier clock;
    private final Map<String, Window> windows = new ConcurrentHashMap<>();

    public FixedWindowLimiter(Duration window, LongSupplier clockMillis) {
        this.windowMillis = window.toMillis();
        this.clock = clockMillis;
    }

    public FixedWindowLimiter(Duration window) {
        this(window, System::currentTimeMillis);
    }

    /** @return true se a requisição é permitida. */
    public boolean tryAcquire(String key, int limit) {
        long now = clock.getAsLong();
        if (windows.size() > 10_000) {
            windows.entrySet().removeIf(e -> now - e.getValue().start() >= windowMillis);
        }
        boolean[] allowed = {false};
        windows.compute(key, (k, w) -> {
            if (w == null || now - w.start() >= windowMillis) {
                allowed[0] = limit > 0;
                return new Window(now, 1);
            }
            if (w.count() < limit) {
                allowed[0] = true;
                return new Window(w.start(), w.count() + 1);
            }
            return w;
        });
        return allowed[0];
    }
}
