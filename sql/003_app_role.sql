-- =====================================================================
-- Least-Privilege PostgreSQL Application Role (SAD Section 3.1.2.6, p.49)
-- Run as PostgreSQL superuser (`postgres`) in pgAdmin 4 Query Tool on `campus_qa`.
-- Replace 'CHANGE_ME_STRONG_APP_PASSWORD' before running, then set DB_USER=campus_qa_app
-- and DB_PASSWORD in backend/.env so the app never connects as `postgres` superuser.
-- =====================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'campus_qa_app') THEN
        CREATE ROLE campus_qa_app WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOINHERIT
            NOREPLICATION
            PASSWORD 'CHANGE_ME_STRONG_APP_PASSWORD';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE campus_qa TO campus_qa_app;
GRANT USAGE ON SCHEMA public TO campus_qa_app;

-- Data access on all existing tables & sequences (no DROP / ALTER / TRUNCATE)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO campus_qa_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO campus_qa_app;

-- Ensure future tables/sequences created by schema owner stay accessible
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO campus_qa_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO campus_qa_app;
