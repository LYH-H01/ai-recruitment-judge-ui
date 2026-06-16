-- Run this while connected to database "ai_judge".
-- Recommended connection user: postgres or ai_judge.
--
-- This creates the tables used by the current SQLAlchemy models.

CREATE EXTENSION IF NOT EXISTS vector;

GRANT USAGE, CREATE ON SCHEMA public TO ai_judge;
ALTER SCHEMA public OWNER TO ai_judge;

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    hashed_password VARCHAR(256) NOT NULL,
    display_name VARCHAR(64) NOT NULL DEFAULT '',
    role VARCHAR(32) NOT NULL DEFAULT 'hr',
    department VARCHAR(32) NOT NULL DEFAULT '',
    leader_id INTEGER NULL REFERENCES users(id),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS candidates (
    id SERIAL PRIMARY KEY,
    name VARCHAR(64) NOT NULL,
    phone VARCHAR(32) NOT NULL DEFAULT '',
    email VARCHAR(128) NOT NULL DEFAULT '',
    gender VARCHAR(8) NOT NULL DEFAULT '',
    age INTEGER NULL,
    city VARCHAR(64) NOT NULL DEFAULT '',
    current_company VARCHAR(128) NOT NULL DEFAULT '',
    target_position VARCHAR(128) NOT NULL DEFAULT '',
    position_type VARCHAR(32) NOT NULL DEFAULT '',
    source VARCHAR(64) NOT NULL DEFAULT '',
    status VARCHAR(32) NOT NULL DEFAULT 'new',
    creator_id INTEGER NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS file_assets (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NULL REFERENCES candidates(id),
    file_type VARCHAR(32) NOT NULL DEFAULT '',
    original_name VARCHAR(256) NOT NULL DEFAULT '',
    storage_path VARCHAR(512) NOT NULL DEFAULT '',
    mime_type VARCHAR(64) NOT NULL DEFAULT '',
    size BIGINT NOT NULL DEFAULT 0,
    sha256 VARCHAR(64) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS resumes (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    file_asset_id INTEGER NULL REFERENCES file_assets(id),
    raw_text TEXT NOT NULL DEFAULT '',
    position_type VARCHAR(32) NOT NULL DEFAULT '',
    classification VARCHAR(32) NOT NULL DEFAULT '',
    recommendation VARCHAR(64) NOT NULL DEFAULT '',
    total_score INTEGER NULL,
    ai_result_json TEXT NOT NULL DEFAULT '',
    ai_report_markdown TEXT NOT NULL DEFAULT '',
    skill_name VARCHAR(64) NOT NULL DEFAULT '',
    model_version VARCHAR(64) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS interviews (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    round_type VARCHAR(32) NOT NULL DEFAULT '',
    round_name VARCHAR(32) NOT NULL DEFAULT '',
    interviewer VARCHAR(64) NOT NULL DEFAULT '',
    interview_time TIMESTAMPTZ NULL,
    transcript_text TEXT NOT NULL DEFAULT '',
    transcript_jsonl TEXT NOT NULL DEFAULT '',
    recommendation VARCHAR(64) NOT NULL DEFAULT '',
    total_score INTEGER NULL,
    ai_result_json TEXT NOT NULL DEFAULT '',
    ai_report_markdown TEXT NOT NULL DEFAULT '',
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS evaluation_versions (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    target_type VARCHAR(32) NOT NULL,
    target_id INTEGER NOT NULL,
    version_no INTEGER NOT NULL,
    source VARCHAR(32) NOT NULL,
    input_snapshot_json TEXT NOT NULL DEFAULT '',
    result_json TEXT NOT NULL DEFAULT '',
    report_markdown TEXT NOT NULL DEFAULT '',
    change_reason VARCHAR(512) NOT NULL DEFAULT '',
    created_by INTEGER NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS revision_sessions (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    target_type VARCHAR(32) NOT NULL,
    target_id INTEGER NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    created_by INTEGER NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS revision_messages (
    id SERIAL PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES revision_sessions(id),
    role VARCHAR(16) NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ai_tasks (
    id SERIAL PRIMARY KEY,
    task_type VARCHAR(64) NOT NULL,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id),
    target_type VARCHAR(32) NOT NULL DEFAULT '',
    target_id INTEGER NULL,
    position_type VARCHAR(32) NOT NULL DEFAULT '',
    round_type VARCHAR(32) NOT NULL DEFAULT '',
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    request_payload_json TEXT NOT NULL DEFAULT '',
    response_payload_json TEXT NOT NULL DEFAULT '',
    normalized_result_json TEXT NOT NULL DEFAULT '',
    error_message TEXT NOT NULL DEFAULT '',
    started_at TIMESTAMPTZ NULL,
    finished_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NULL REFERENCES users(id),
    action VARCHAR(64) NOT NULL,
    target_type VARCHAR(32) NOT NULL DEFAULT '',
    target_id INTEGER NULL,
    before_json TEXT NOT NULL DEFAULT '',
    after_json TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_users_username ON users(username);
CREATE INDEX IF NOT EXISTS ix_users_leader_id ON users(leader_id);

CREATE INDEX IF NOT EXISTS ix_candidates_name ON candidates(name);
CREATE INDEX IF NOT EXISTS ix_candidates_phone ON candidates(phone);
CREATE INDEX IF NOT EXISTS ix_candidates_position_type ON candidates(position_type);
CREATE INDEX IF NOT EXISTS ix_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS ix_candidates_creator_id ON candidates(creator_id);

CREATE INDEX IF NOT EXISTS ix_file_assets_candidate_id ON file_assets(candidate_id);

CREATE INDEX IF NOT EXISTS ix_resumes_candidate_id ON resumes(candidate_id);

CREATE INDEX IF NOT EXISTS ix_interviews_candidate_id ON interviews(candidate_id);

CREATE INDEX IF NOT EXISTS ix_evaluation_versions_candidate_id ON evaluation_versions(candidate_id);

CREATE INDEX IF NOT EXISTS ix_revision_sessions_candidate_id ON revision_sessions(candidate_id);
CREATE INDEX IF NOT EXISTS ix_revision_messages_session_id ON revision_messages(session_id);

CREATE INDEX IF NOT EXISTS ix_ai_tasks_task_type ON ai_tasks(task_type);
CREATE INDEX IF NOT EXISTS ix_ai_tasks_candidate_id ON ai_tasks(candidate_id);
CREATE INDEX IF NOT EXISTS ix_ai_tasks_status ON ai_tasks(status);

CREATE INDEX IF NOT EXISTS ix_audit_logs_user_id ON audit_logs(user_id);
