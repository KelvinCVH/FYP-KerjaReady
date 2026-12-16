-- The worker records the model and prompt version after the API creates the run.
ALTER TABLE agent_runs ALTER COLUMN model_id DROP NOT NULL;
ALTER TABLE agent_runs ALTER COLUMN prompt_version DROP NOT NULL;

-- Use the API's 360-second stale threshold, above the worker's five-minute timeout.
UPDATE agent_runs SET status = 'failed', error = 'Stopped before it finished', finished_at = now()
WHERE status = 'running' AND created_at < now() - make_interval(secs => 360);

CREATE UNIQUE INDEX IF NOT EXISTS agent_runs_one_running_idx ON agent_runs (resume_id, role_id, output_type)
WHERE status = 'running';
COMMENT ON INDEX agent_runs_one_running_idx IS 'Allows one running run per resume, role and output type';