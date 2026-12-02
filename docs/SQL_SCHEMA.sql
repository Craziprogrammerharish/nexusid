-- Application database schema (Keycloak manages its own separate schema/database).
CREATE TABLE IF NOT EXISTS app_sessions (
    session_id VARCHAR(64) PRIMARY KEY,
    subject VARCHAR(255) NOT NULL,
    email VARCHAR(320),
    display_name VARCHAR(255),
    roles_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_app_sessions_subject ON app_sessions(subject);
CREATE INDEX IF NOT EXISTS ix_app_sessions_expires_at ON app_sessions(expires_at);
CREATE INDEX IF NOT EXISTS ix_app_sessions_subject_revoked ON app_sessions(subject, revoked_at);

CREATE TABLE IF NOT EXISTS audit_events (
    id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(80) NOT NULL,
    subject VARCHAR(255),
    outcome VARCHAR(32) NOT NULL,
    detail TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_audit_events_created_at ON audit_events(created_at);
CREATE INDEX IF NOT EXISTS ix_audit_events_event_type ON audit_events(event_type);
