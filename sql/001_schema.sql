-- =====================================================================
-- AAU Campus Q&A Forum with Reputation
-- Physical Database Schema (PostgreSQL 16+ with pgvector, pg_trgm, pgcrypto)
-- Source: SAD Document Section 3.1.2.4 & 3.1.2.5
-- Usage in pgAdmin 4:
--   1. Create database `campus_qa` with UTF-8 encoding.
--   2. Open Query Tool on `campus_qa` and execute this script.
--   3. Then execute `002_seed.sql` for pilot seed data.
-- =====================================================================

-- Set session timezone to AAU local time (NFR-15)
SET timezone = 'Africa/Addis_Ababa';

-- ============ Extensions ============
-- Note: If `vector` (pgvector) is not yet installed on your Windows PostgreSQL
-- instance, install pgvector first or comment out `vector` / `embedding` lines
-- temporarily until installed.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============ Enumerated types ============
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('STUDENT', 'INSTRUCTOR', 'DEPT_ADMIN', 'SYSTEM_ADMIN');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE account_status AS ENUM ('PENDING', 'ACTIVE', 'SUSPENDED', 'REJECTED');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE year_level AS ENUM ('1ST', '2ND', '3RD', '4TH', 'PG');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE language_code AS ENUM ('en', 'am');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE question_status AS ENUM ('OPEN', 'CLOSED', 'HIDDEN');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE semester_type AS ENUM ('I', 'II', 'SUMMER');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE vote_type AS ENUM ('UP', 'DOWN');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE verification_status AS ENUM ('VERIFIED', 'NEEDS_REVIEW', 'EXPIRED', 'REVOKED');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE flag_reason AS ENUM ('SPAM', 'DUPLICATE', 'INACCURATE_PROCEDURE', 'HARASSMENT');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE flag_status AS ENUM ('PENDING', 'RESOLVED', 'DISMISSED', 'ROLLED_BACK');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE scope_type AS ENUM ('DEPARTMENT', 'COURSE');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE notice_type AS ENUM ('NOTICE', 'PROCEDURE_GUIDE');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE notification_type AS ENUM ('ANSWER', 'ACCEPTED', 'VERIFIED', 'OFFICIAL_NOTICE', 'REMINDER');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE delivery_status AS ENUM ('PENDING', 'SENT', 'FAILED');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE otp_purpose AS ENUM ('REGISTRATION', 'PASSWORD_RESET');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE resource_type AS ENUM ('PAST_EXAM', 'LAB_MANUAL', 'SYLLABUS', 'NOTE');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE review_status AS ENUM ('PENDING', 'VERIFIED', 'REJECTED', 'WITHDRAWN');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE reminder_channel AS ENUM ('IN_APP', 'TELEGRAM');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE plan_status AS ENUM ('COMPLETED', 'PLANNED');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ============ Core tables (7) ============
CREATE TABLE IF NOT EXISTS department (
    department_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_code VARCHAR(20) NOT NULL UNIQUE,
    department_name VARCHAR(120) NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS app_user (
    user_id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name         VARCHAR(100) NOT NULL CHECK (char_length(full_name) >= 3),
    email             VARCHAR(120) NOT NULL UNIQUE
                      CHECK (email ~ '^[a-zA-Z0-9._%+-]+@aau\.edu\.et$'),
    password_hash     VARCHAR(255) NOT NULL,
    role              user_role NOT NULL DEFAULT 'STUDENT',
    account_status    account_status NOT NULL DEFAULT 'PENDING',
    year_level        year_level,
    is_email_verified BOOLEAN NOT NULL DEFAULT FALSE,
    reputation_points INTEGER NOT NULL DEFAULT 0,
    department_id     BIGINT NOT NULL REFERENCES department(department_id),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (role <> 'STUDENT' OR year_level IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS course (
    course_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course_code   VARCHAR(20) NOT NULL UNIQUE,
    course_name   VARCHAR(150) NOT NULL,
    department_id BIGINT NOT NULL REFERENCES department(department_id)
);

CREATE TABLE IF NOT EXISTS question (
    question_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title          VARCHAR(150) NOT NULL CHECK (char_length(title) >= 10),
    body_markdown  TEXT NOT NULL CHECK (char_length(body_markdown) <= 5000),
    attachment_url VARCHAR(255),
    is_anonymous   BOOLEAN NOT NULL DEFAULT FALSE,
    status         question_status NOT NULL DEFAULT 'OPEN',
    user_id        BIGINT NOT NULL REFERENCES app_user(user_id),
    department_id  BIGINT NOT NULL REFERENCES department(department_id),
    course_id      BIGINT REFERENCES course(course_id),
    search_text    TEXT,
    search_vector  TSVECTOR GENERATED ALWAYS AS
                   (to_tsvector('simple', coalesce(search_text, ''))) STORED,
    embedding      VECTOR(384),
    date_posted    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS answer (
    answer_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    body_markdown  TEXT NOT NULL CHECK (char_length(body_markdown) BETWEEN 15 AND 8000),
    attachment_url VARCHAR(255),
    academic_year  VARCHAR(9),
    semester       semester_type,
    is_accepted    BOOLEAN NOT NULL DEFAULT FALSE,
    rank_score     NUMERIC(10,4) NOT NULL DEFAULT 0,
    question_id    BIGINT NOT NULL REFERENCES question(question_id) ON DELETE CASCADE,
    user_id        BIGINT NOT NULL REFERENCES app_user(user_id),
    date_posted    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS vote (
    vote_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vote_type  vote_type NOT NULL,
    is_counted BOOLEAN NOT NULL DEFAULT TRUE,
    user_id    BIGINT NOT NULL REFERENCES app_user(user_id),
    answer_id  BIGINT NOT NULL REFERENCES answer(answer_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, answer_id)
);

CREATE TABLE IF NOT EXISTS verification (
    verification_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    status            verification_status NOT NULL,
    verification_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    review_due_date   DATE,
    notes             VARCHAR(300),
    answer_id         BIGINT NOT NULL REFERENCES answer(answer_id) ON DELETE CASCADE,
    verifier_id       BIGINT NOT NULL REFERENCES app_user(user_id)
);

-- ============ Supporting tables (12) ============
CREATE TABLE IF NOT EXISTS tag (
    tag_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tag_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS question_tag (
    question_id BIGINT REFERENCES question(question_id) ON DELETE CASCADE,
    tag_id      BIGINT REFERENCES tag(tag_id),
    PRIMARY KEY (question_id, tag_id)
);

CREATE TABLE IF NOT EXISTS question_follow (
    user_id     BIGINT REFERENCES app_user(user_id) ON DELETE CASCADE,
    question_id BIGINT REFERENCES question(question_id) ON DELETE CASCADE,
    followed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, question_id)
);

CREATE TABLE IF NOT EXISTS user_preference (
    user_id                 BIGINT PRIMARY KEY REFERENCES app_user(user_id) ON DELETE CASCADE,
    preferred_language      language_code NOT NULL DEFAULT 'en',
    telegram_chat_id        VARCHAR(50) UNIQUE,
    telegram_linked_at      TIMESTAMPTZ,
    alert_answer            BOOLEAN NOT NULL DEFAULT TRUE,
    alert_accepted_verified BOOLEAN NOT NULL DEFAULT TRUE,
    alert_official_notice   BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS email_otp (
    otp_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    otp_hash   VARCHAR(255) NOT NULL,
    purpose    otp_purpose NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts   SMALLINT NOT NULL DEFAULT 0 CHECK (attempts <= 5),
    used_at    TIMESTAMPTZ,
    user_id    BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS post_revision (
    revision_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id   BIGINT REFERENCES question(question_id) ON DELETE CASCADE,
    answer_id     BIGINT REFERENCES answer(answer_id) ON DELETE CASCADE,
    body_markdown TEXT NOT NULL,
    edit_summary  VARCHAR(200),
    edited_by     BIGINT NOT NULL REFERENCES app_user(user_id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((question_id IS NULL) <> (answer_id IS NULL))
);

CREATE TABLE IF NOT EXISTS content_flag (
    flag_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id BIGINT REFERENCES question(question_id) ON DELETE CASCADE,
    answer_id   BIGINT REFERENCES answer(answer_id) ON DELETE CASCADE,
    reason      flag_reason NOT NULL,
    notes       VARCHAR(300),
    status      flag_status NOT NULL DEFAULT 'PENDING',
    resolution  VARCHAR(300),
    flagged_by  BIGINT NOT NULL REFERENCES app_user(user_id),
    reviewed_by BIGINT REFERENCES app_user(user_id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    CHECK ((question_id IS NULL) <> (answer_id IS NULL)),
    UNIQUE (flagged_by, question_id),
    UNIQUE (flagged_by, answer_id)
);

CREATE TABLE IF NOT EXISTS reputation_log (
    log_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    points_change INTEGER NOT NULL,
    reason        VARCHAR(50) NOT NULL,
    user_id       BIGINT NOT NULL REFERENCES app_user(user_id),
    vote_id       BIGINT REFERENCES vote(vote_id) ON DELETE SET NULL,
    answer_id     BIGINT REFERENCES answer(answer_id) ON DELETE SET NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS official_notice (
    notice_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    notice_type     notice_type NOT NULL DEFAULT 'NOTICE',
    title           VARCHAR(120) NOT NULL,
    content         TEXT NOT NULL CHECK (char_length(content) <= 3000),
    scope_type      scope_type NOT NULL,
    department_id   BIGINT REFERENCES department(department_id),
    course_id       BIGINT REFERENCES course(course_id),
    is_pinned       BOOLEAN NOT NULL DEFAULT TRUE,
    send_telegram   BOOLEAN NOT NULL DEFAULT FALSE,
    expires_at      DATE NOT NULL,
    review_due_date DATE,
    created_by      BIGINT NOT NULL REFERENCES app_user(user_id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (
        (scope_type = 'DEPARTMENT' AND department_id IS NOT NULL AND course_id IS NULL)
        OR (scope_type = 'COURSE' AND course_id IS NOT NULL AND department_id IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS notification (
    notification_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    notification_type notification_type NOT NULL,
    message           VARCHAR(300) NOT NULL,
    link_url          VARCHAR(255),
    is_read           BOOLEAN NOT NULL DEFAULT FALSE,
    user_id           BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS telegram_delivery (
    delivery_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    notification_id BIGINT NOT NULL UNIQUE REFERENCES notification(notification_id) ON DELETE CASCADE,
    status          delivery_status NOT NULL DEFAULT 'PENDING',
    attempts        SMALLINT NOT NULL DEFAULT 0 CHECK (attempts <= 5),
    last_error      VARCHAR(300),
    sent_at         TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    action       VARCHAR(50) NOT NULL,
    target_table VARCHAR(50) NOT NULL,
    target_id    BIGINT NOT NULL,
    result       VARCHAR(50) NOT NULL,
    details      JSONB,
    actor_id     BIGINT NOT NULL REFERENCES app_user(user_id),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ Additional feature tables (8) ============
CREATE TABLE IF NOT EXISTS academic_experience (
    experience_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category      VARCHAR(40) NOT NULL,
    content       TEXT NOT NULL CHECK (char_length(content) <= 5000),
    academic_year VARCHAR(9) NOT NULL,
    semester      semester_type NOT NULL,
    upvote_count  INTEGER NOT NULL DEFAULT 0,
    user_id       BIGINT NOT NULL REFERENCES app_user(user_id),
    course_id     BIGINT NOT NULL REFERENCES course(course_id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS course_resource (
    resource_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    resource_type       resource_type NOT NULL,
    title               VARCHAR(150) NOT NULL,
    file_url            VARCHAR(255) NOT NULL,
    academic_year       VARCHAR(9),
    semester            semester_type,
    version_no          SMALLINT NOT NULL DEFAULT 1,
    verification_status review_status NOT NULL DEFAULT 'PENDING',
    course_id           BIGINT NOT NULL REFERENCES course(course_id),
    uploaded_by         BIGINT NOT NULL REFERENCES app_user(user_id),
    verified_by         BIGINT REFERENCES app_user(user_id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS form_template (
    template_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    form_name     VARCHAR(100) NOT NULL,
    version_no    SMALLINT NOT NULL DEFAULT 1,
    file_url      VARCHAR(255) NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    department_id BIGINT REFERENCES department(department_id),
    UNIQUE (form_name, version_no)
);

CREATE TABLE IF NOT EXISTS form_submission (
    submission_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference_id  UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    form_data     JSONB NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'PREPARED',
    template_id   BIGINT NOT NULL REFERENCES form_template(template_id),
    user_id       BIGINT NOT NULL REFERENCES app_user(user_id),
    checked_by    BIGINT REFERENCES app_user(user_id),
    checked_at    TIMESTAMPTZ,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS deadline (
    deadline_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title         VARCHAR(120) NOT NULL,
    deadline_type VARCHAR(30) NOT NULL,
    due_at        TIMESTAMPTZ NOT NULL,
    year_level    year_level,
    department_id BIGINT NOT NULL REFERENCES department(department_id),
    course_id     BIGINT REFERENCES course(course_id),
    created_by    BIGINT NOT NULL REFERENCES app_user(user_id),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reminder (
    reminder_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel       reminder_channel NOT NULL,
    scheduled_for TIMESTAMPTZ NOT NULL,
    status        delivery_status NOT NULL DEFAULT 'PENDING',
    attempts      SMALLINT NOT NULL DEFAULT 0,
    sent_at       TIMESTAMPTZ,
    deadline_id   BIGINT NOT NULL REFERENCES deadline(deadline_id) ON DELETE CASCADE,
    user_id       BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
    UNIQUE (deadline_id, user_id, channel)
);

CREATE TABLE IF NOT EXISTS course_prerequisite (
    course_id          BIGINT REFERENCES course(course_id),
    prerequisite_id    BIGINT REFERENCES course(course_id),
    curriculum_version VARCHAR(20),
    PRIMARY KEY (course_id, prerequisite_id, curriculum_version),
    CHECK (course_id <> prerequisite_id)
);

CREATE TABLE IF NOT EXISTS semester_plan (
    plan_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    plan_status plan_status NOT NULL,
    user_id     BIGINT NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
    course_id   BIGINT NOT NULL REFERENCES course(course_id),
    UNIQUE (user_id, course_id)
);

-- ============ Indexes (Section 3.1.2.5) ============
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_accepted_answer
    ON answer (question_id) WHERE is_accepted;

CREATE INDEX IF NOT EXISTS idx_question_embedding
    ON question USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_question_fts
    ON question USING gin (search_vector);

CREATE INDEX IF NOT EXISTS idx_question_trgm
    ON question USING gin (search_text gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_question_filter
    ON question (department_id, course_id, date_posted DESC);

CREATE INDEX IF NOT EXISTS idx_answer_rank
    ON answer (question_id, rank_score DESC);

CREATE INDEX IF NOT EXISTS idx_vote_answer
    ON vote (answer_id);

CREATE INDEX IF NOT EXISTS idx_verification_answer
    ON verification (answer_id, verification_date DESC);

CREATE INDEX IF NOT EXISTS idx_verification_due
    ON verification (review_due_date);

CREATE INDEX IF NOT EXISTS idx_rep_daily
    ON reputation_log (user_id, created_at);

CREATE INDEX IF NOT EXISTS idx_flag_status
    ON content_flag (status);

CREATE INDEX IF NOT EXISTS idx_notif_user
    ON notification (user_id, is_read, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_reminder_due
    ON reminder (status, scheduled_for);
