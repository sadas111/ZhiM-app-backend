-- zhiM MySQL schema (generated from Alembic migrations)
-- Target DB: zhim
-- Notes:
-- - This file creates tables only (no seed data except alembic_version).
-- - This script is IMPORT-SAFE: it will drop existing tables first so it can be re-run.

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- Drop in reverse dependency order
DROP TABLE IF EXISTS qa_messages;
DROP TABLE IF EXISTS qa_sessions;
DROP TABLE IF EXISTS wrongbook_items;
DROP TABLE IF EXISTS practice_attempt_items;
DROP TABLE IF EXISTS practice_attempts;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS knowledge_search_history;
DROP TABLE IF EXISTS knowledge_notes;
DROP TABLE IF EXISTS knowledge_favorites;
DROP TABLE IF EXISTS knowledge_edges;
DROP TABLE IF EXISTS knowledge_points;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS alembic_version;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 2c62e6e6e4fa
CREATE TABLE users (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id VARCHAR(32) NOT NULL,
    account VARCHAR(128) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(64),
    stage VARCHAR(32),
    grade VARCHAR(32),
    `role` VARCHAR(16) NOT NULL DEFAULT 'student',
    created_at DATETIME NOT NULL DEFAULT now(),
    updated_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_user_id ON users (user_id);
CREATE UNIQUE INDEX ix_users_account ON users (account);

INSERT INTO alembic_version (version_num) VALUES ('2c62e6e6e4fa');

-- Running upgrade 2c62e6e6e4fa -> 346f2dc49e65
CREATE TABLE knowledge_points (
    id INTEGER NOT NULL AUTO_INCREMENT,
    kp_id VARCHAR(64) NOT NULL,
    subject VARCHAR(32) NOT NULL,
    stage VARCHAR(32) NOT NULL,
    grade VARCHAR(32) NOT NULL,
    chapter VARCHAR(64) NOT NULL,
    section VARCHAR(64),
    title VARCHAR(128) NOT NULL,
    importance INTEGER NOT NULL DEFAULT '3',
    definition TEXT,
    key_points TEXT,
    pitfalls TEXT,
    examples JSON,
    extensions TEXT,
    created_at DATETIME NOT NULL DEFAULT now(),
    updated_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_kp_kp_id UNIQUE (kp_id)
);

CREATE UNIQUE INDEX ix_kp_kp_id ON knowledge_points (kp_id);
CREATE INDEX ix_kp_subject ON knowledge_points (subject);
CREATE INDEX ix_kp_stage ON knowledge_points (stage);
CREATE INDEX ix_kp_grade ON knowledge_points (grade);
CREATE INDEX ix_kp_chapter ON knowledge_points (chapter);
CREATE INDEX ix_kp_section ON knowledge_points (section);
CREATE INDEX ix_kp_title ON knowledge_points (title);

CREATE TABLE knowledge_edges (
    id INTEGER NOT NULL AUTO_INCREMENT,
    from_kp_id VARCHAR(64) NOT NULL,
    to_kp_id VARCHAR(64) NOT NULL,
    edge_type VARCHAR(24) NOT NULL DEFAULT 'parent',
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_knowledge_edge UNIQUE (from_kp_id, to_kp_id, edge_type)
);

CREATE INDEX ix_ke_from ON knowledge_edges (from_kp_id);
CREATE INDEX ix_ke_to ON knowledge_edges (to_kp_id);

CREATE TABLE knowledge_favorites (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    kp_id VARCHAR(64) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_fav_user_kp UNIQUE (user_id, kp_id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_kf_user ON knowledge_favorites (user_id);
CREATE INDEX ix_kf_kp ON knowledge_favorites (kp_id);

CREATE TABLE knowledge_notes (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    kp_id VARCHAR(64) NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT now(),
    updated_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_note_user_kp UNIQUE (user_id, kp_id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_kn_user ON knowledge_notes (user_id);
CREATE INDEX ix_kn_kp ON knowledge_notes (kp_id);

CREATE TABLE knowledge_search_history (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    q VARCHAR(255) NOT NULL,
    subject VARCHAR(32),
    stage VARCHAR(32),
    grade VARCHAR(32),
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_ksh_user ON knowledge_search_history (user_id);
CREATE INDEX ix_ksh_q ON knowledge_search_history (q);

UPDATE alembic_version SET version_num='346f2dc49e65' WHERE alembic_version.version_num = '2c62e6e6e4fa';

-- Running upgrade 346f2dc49e65 -> f3f92205c37c
CREATE TABLE questions (
    id INTEGER NOT NULL AUTO_INCREMENT,
    q_id VARCHAR(64) NOT NULL,
    subject VARCHAR(32) NOT NULL,
    kp_id VARCHAR(64) NOT NULL,
    difficulty INTEGER NOT NULL DEFAULT '2',
    qtype VARCHAR(16) NOT NULL DEFAULT 'single',
    stem TEXT NOT NULL,
    options JSON,
    answer TEXT,
    analysis TEXT,
    source VARCHAR(64),
    created_at DATETIME NOT NULL DEFAULT now(),
    updated_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_questions_q_id UNIQUE (q_id)
);

CREATE UNIQUE INDEX ix_questions_q_id ON questions (q_id);
CREATE INDEX ix_questions_subject ON questions (subject);
CREATE INDEX ix_questions_kp_id ON questions (kp_id);
CREATE INDEX ix_questions_difficulty ON questions (difficulty);
CREATE INDEX ix_questions_qtype ON questions (qtype);

CREATE TABLE practice_attempts (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    subject VARCHAR(32) NOT NULL,
    mode VARCHAR(16) NOT NULL DEFAULT 'kp',
    total INTEGER NOT NULL DEFAULT '0',
    correct INTEGER NOT NULL DEFAULT '0',
    accuracy INTEGER NOT NULL DEFAULT '0',
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_pa_user ON practice_attempts (user_id);
CREATE INDEX ix_pa_subject ON practice_attempts (subject);

CREATE TABLE practice_attempt_items (
    id INTEGER NOT NULL AUTO_INCREMENT,
    attempt_id INTEGER NOT NULL,
    q_id VARCHAR(64) NOT NULL,
    kp_id VARCHAR(64) NOT NULL,
    user_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL DEFAULT '0',
    cost_ms INTEGER,
    PRIMARY KEY (id),
    CONSTRAINT uq_attempt_q UNIQUE (attempt_id, q_id),
    FOREIGN KEY(attempt_id) REFERENCES practice_attempts (id) ON DELETE CASCADE
);

CREATE INDEX ix_pai_attempt ON practice_attempt_items (attempt_id);
CREATE INDEX ix_pai_q ON practice_attempt_items (q_id);
CREATE INDEX ix_pai_kp ON practice_attempt_items (kp_id);

CREATE TABLE wrongbook_items (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    q_id VARCHAR(64) NOT NULL,
    kp_id VARCHAR(64) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'new',
    reason TEXT,
    created_at DATETIME NOT NULL DEFAULT now(),
    updated_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    CONSTRAINT uq_wrong_user_q UNIQUE (user_id, q_id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_wb_user ON wrongbook_items (user_id);
CREATE INDEX ix_wb_q ON wrongbook_items (q_id);
CREATE INDEX ix_wb_kp ON wrongbook_items (kp_id);

UPDATE alembic_version SET version_num='f3f92205c37c' WHERE alembic_version.version_num = '346f2dc49e65';

-- Running upgrade f3f92205c37c -> ac414010ea9a
CREATE TABLE qa_sessions (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    title VARCHAR(128) NOT NULL DEFAULT '答疑',
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_qas_user ON qa_sessions (user_id);

CREATE TABLE qa_messages (
    id INTEGER NOT NULL AUTO_INCREMENT,
    session_id INTEGER NOT NULL,
    `role` VARCHAR(16) NOT NULL,
    content TEXT NOT NULL,
    citations JSON,
    rating INTEGER,
    feedback TEXT,
    created_at DATETIME NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    FOREIGN KEY(session_id) REFERENCES qa_sessions (id) ON DELETE CASCADE
);

CREATE INDEX ix_qam_session ON qa_messages (session_id);

UPDATE alembic_version SET version_num='ac414010ea9a' WHERE alembic_version.version_num = 'f3f92205c37c';

SET FOREIGN_KEY_CHECKS = 1;
