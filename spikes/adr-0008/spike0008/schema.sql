-- ADR-0008 spike schema (packet 010). Created in a test database only. Not an Alembic migration.

-- Outbox (ARCHITECTURE.md 6.2): pos is allocated as the last step, under the outbox lock.
CREATE SEQUENCE outbox_pos;
CREATE TABLE outbox (
    pos bigint PRIMARY KEY,
    id uuid NOT NULL UNIQUE,
    event_type text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE outbox_relay_progress (
    consumer text PRIMARY KEY,
    last_pos bigint NOT NULL
);
INSERT INTO outbox_relay_progress (consumer, last_pos) VALUES ('jobs', 0), ('live', 0);

-- One row for each event and job kind: job creation happens once (ADR-0008, item 3).
CREATE TABLE outbox_job_effect (
    event_id uuid NOT NULL,
    job_kind text NOT NULL,
    procrastinate_job_id bigint,
    PRIMARY KEY (event_id, job_kind)
);

-- The effect of an event job. The primary key makes a re-run do nothing.
CREATE TABLE event_effect (
    event_id uuid NOT NULL,
    job_kind text NOT NULL,
    done_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (event_id, job_kind)
);
-- Every execution of an event job, also re-runs, for the evidence.
CREATE TABLE effect_attempt (
    id bigserial PRIMARY KEY,
    event_id uuid NOT NULL,
    job_kind text NOT NULL,
    attempt integer NOT NULL,
    applied boolean NOT NULL
);

-- Access stand-ins (JOB-04, AC-27).
CREATE TABLE disclosure_revision (
    id integer PRIMARY KEY CHECK (id = 1),
    value bigint NOT NULL
);
INSERT INTO disclosure_revision (id, value) VALUES (1, 1);

CREATE TABLE spike_user (
    id integer PRIMARY KEY,
    enabled boolean NOT NULL DEFAULT true
);
CREATE TABLE access_grant (
    user_id integer NOT NULL REFERENCES spike_user (id),
    project_id integer NOT NULL,
    PRIMARY KEY (user_id, project_id)
);

-- Export job and file store (ARCHITECTURE.md 7.3-7.5). The render_* columns are spike controls.
CREATE TABLE export_job (
    id bigserial PRIMARY KEY,
    user_id integer NOT NULL REFERENCES spike_user (id),
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'running', 'completed', 'failed')),
    attempt integer NOT NULL DEFAULT 0,
    request_revision bigint NOT NULL,
    render_mode text NOT NULL DEFAULT 'ok',
    render_seconds double precision[] NOT NULL DEFAULT '{0.2}',
    error text,
    published_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX export_job_one_active_per_user
    ON export_job (user_id) WHERE state IN ('queued', 'running');

-- Unlogged: no WAL, so physical backups and WAL hold no file data (JOB-03, DEC-29.2).
CREATE UNLOGGED TABLE export_file (
    export_id bigint PRIMARY KEY REFERENCES export_job (id),
    attempt integer NOT NULL,
    content bytea NOT NULL,
    published_at timestamptz NOT NULL DEFAULT now()
);

-- Evidence: the outcome of every export attempt, also of obsolete attempts.
CREATE TABLE attempt_log (
    id bigserial PRIMARY KEY,
    export_id bigint NOT NULL,
    attempt integer NOT NULL,
    worker text NOT NULL,
    outcome text NOT NULL,
    at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- Evidence tables for periodic tasks and the start-up catch-up.
CREATE TABLE periodic_run (
    id bigserial PRIMARY KEY,
    task text NOT NULL,
    period_ts bigint NOT NULL,
    worker text NOT NULL,
    ran_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE catchup_run (
    id bigserial PRIMARY KEY,
    worker text NOT NULL,
    expired_files integer NOT NULL,
    purged_events integer NOT NULL,
    ran_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
