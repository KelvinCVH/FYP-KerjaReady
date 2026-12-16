ALTER TABLE users ADD COLUMN IF NOT EXISTS privacy_consented_at timestamptz NOT NULL;

DROP INDEX IF EXISTS resume_candidate_id_index;