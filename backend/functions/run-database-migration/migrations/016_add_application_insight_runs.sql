-- Applicant insights (KR-110): an insight run writes about one application, and one can run per application at a time

-- agent_runs table: The application an insight run writes about; null for roadmap and smoke test runs
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS application_id bigint REFERENCES applications (application_id) ON DELETE CASCADE;
COMMENT ON COLUMN agent_runs.application_id IS 'Application an insight run writes about; null for roadmap and smoke test runs';

-- agent_runs table: Insight runs, and only they, have an application
ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS agent_runs_output_type_check;
ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_output_type_check CHECK (output_type IN ('smoke_test', 'roadmap', 'insight'));
ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS agent_runs_application_id_check;
ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_application_id_check CHECK ((output_type = 'insight') = (application_id IS NOT NULL));

-- agent_runs table: The roadmap rule stays the same (one running run per resume, role and output type) but leaves out
-- insight runs. It keeps the name 012 creates, so 012's CREATE INDEX IF NOT EXISTS finds it on later deploys
CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_guidance_idx ON agent_runs (resume_id, role_id, output_type)
WHERE status = 'running' AND application_id IS NULL;
DROP INDEX IF EXISTS agent_runs_one_running_idx;
ALTER INDEX IF EXISTS agent_runs_one_running_guidance_idx RENAME TO agent_runs_one_running_idx;
COMMENT ON INDEX agent_runs_one_running_idx IS 'Allows one running roadmap or smoke test run per resume, role and output type';

-- agent_runs table: One running insight run per application
CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_insight_idx ON agent_runs (application_id)
WHERE status = 'running' AND application_id IS NOT NULL;
COMMENT ON INDEX agent_runs_one_running_insight_idx IS 'Allows one running insight run per application';

-- agent_runs table: The latest insight run for each application
CREATE INDEX IF NOT EXISTS agent_runs_application_latest_idx ON agent_runs (application_id, created_at DESC)
WHERE application_id IS NOT NULL;
COMMENT ON INDEX agent_runs_application_latest_idx IS 'Finds the latest insight run for each application';
