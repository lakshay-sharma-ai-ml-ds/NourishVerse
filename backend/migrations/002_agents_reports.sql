-- Richer tracking for the redesigned MaternaAI and TinyBites dashboards
ALTER TABLE journal_entries DROP CONSTRAINT IF EXISTS journal_entries_kind_check;
ALTER TABLE journal_entries ADD CONSTRAINT journal_entries_kind_check
    CHECK (kind IN ('wellbeing','acceptance','introduction','growth','intake','update','meal','water','vitals'));

-- Medical reports (lab values + optional scanned image) for the mother or infant
CREATE TABLE medical_reports (
    id uuid PRIMARY KEY,
    profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    author_id uuid REFERENCES users(id) ON DELETE SET NULL,
    report_date date NOT NULL,
    kind text NOT NULL,
    title text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    notes text NOT NULL DEFAULT '',
    image_mime text,
    image bytea,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX medical_reports_profile ON medical_reports(profile_id, report_date DESC);

-- Agent conversation log (lets the report tab cite what the agents recommended)
CREATE TABLE agent_runs (
    id uuid PRIMARY KEY,
    profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    agent text NOT NULL CHECK (agent IN ('optimizer','helper')),
    prompt text NOT NULL,
    scenario text,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX agent_runs_profile ON agent_runs(profile_id, created_at DESC);
