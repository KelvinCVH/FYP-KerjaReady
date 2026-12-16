-- Skill completion carries across roadmaps because it belongs to the candidate and skill.

CREATE TABLE IF NOT EXISTS done_skills(
    candidate_id uuid NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    skill_id bigint NOT NULL REFERENCES skills (skill_id) ON DELETE CASCADE,
    marked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (candidate_id, skill_id)
);
COMMENT ON TABLE done_skills IS 'Skills a candidate has marked done on their learning roadmap';

-- Roadmaps are stored in agent_runs.output.
DROP TABLE IF EXISTS roadmap_steps;
