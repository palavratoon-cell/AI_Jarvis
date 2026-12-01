CREATE TABLE users (
    id              UUID PRIMARY KEY,
    email           VARCHAR(254) NOT NULL,
    display_name    VARCHAR(120) NOT NULL,
    password_hash   VARCHAR(100) NOT NULL,
    role            VARCHAR(20)  NOT NULL,
    enabled         BOOLEAN      NOT NULL,
    failed_attempts INTEGER      NOT NULL DEFAULT 0,
    locked_until    TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL
);
-- e-mail é normalizado para minúsculas pela aplicação
CREATE UNIQUE INDEX ux_users_email ON users (email);

CREATE TABLE conversations (
    id         UUID PRIMARY KEY,
    user_id    UUID NOT NULL REFERENCES users (id),
    title      VARCHAR(200) NOT NULL,
    mode       VARCHAR(30)  NOT NULL,
    agent_id   VARCHAR(60),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_conversations_user ON conversations (user_id, updated_at);

CREATE TABLE messages (
    id              UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations (id) ON DELETE CASCADE,
    role            VARCHAR(20) NOT NULL,
    content         TEXT NOT NULL,
    evidence_status VARCHAR(40),
    agent_id        VARCHAR(60),
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_messages_conversation ON messages (conversation_id, created_at);

CREATE TABLE model_usage (
    id                UUID PRIMARY KEY,
    message_id        UUID NOT NULL REFERENCES messages (id) ON DELETE CASCADE,
    user_id           UUID NOT NULL REFERENCES users (id),
    provider          VARCHAR(80) NOT NULL,
    model             VARCHAR(120) NOT NULL,
    prompt_tokens     INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    cost_usd          NUMERIC(14, 6) NOT NULL,
    latency_ms        INTEGER NOT NULL,
    cached            BOOLEAN NOT NULL,
    tokens_estimated  BOOLEAN NOT NULL,
    created_at        TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_model_usage_user ON model_usage (user_id);

CREATE TABLE audit_log (
    id         UUID PRIMARY KEY,
    user_id    UUID,
    action     VARCHAR(60)  NOT NULL,
    target     VARCHAR(200),
    outcome    VARCHAR(80)  NOT NULL,
    ip         VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_audit_created ON audit_log (created_at);
