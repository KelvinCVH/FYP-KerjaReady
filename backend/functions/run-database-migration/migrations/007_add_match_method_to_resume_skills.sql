-- The temporary default backfills rows created before match methods were tracked.
ALTER TABLE resume_skills ADD COLUMN IF NOT EXISTS match_method varchar(10) NOT NULL DEFAULT 'lexical';
ALTER TABLE resume_skills ALTER COLUMN match_method DROP DEFAULT;
ALTER TABLE resume_skills DROP CONSTRAINT IF EXISTS resume_skills_match_method_check;
-- Skip validation because migration 008 allows implied matches on later deploys.
ALTER TABLE resume_skills ADD CONSTRAINT resume_skills_match_method_check CHECK (match_method IN ('lexical', 'semantic')) NOT VALID;
COMMENT ON COLUMN resume_skills.match_method IS 'lexical (a vocabulary alias appears in the line) or semantic (the line is close in meaning to the skill)';