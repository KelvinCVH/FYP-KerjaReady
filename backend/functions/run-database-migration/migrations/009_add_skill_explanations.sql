-- The knowledge base load fills both explanation columns.
ALTER TABLE role_skills ADD COLUMN IF NOT EXISTS why_it_matters text;
ALTER TABLE role_skills ADD COLUMN IF NOT EXISTS how_to_show text;
COMMENT ON COLUMN role_skills.why_it_matters IS 'Why the role asks for the skill, based on its job posting lines';
COMMENT ON COLUMN role_skills.how_to_show IS 'How a candidate who has the skill can show it in a resume';

CREATE TABLE IF NOT EXISTS role_skill_sources(
    role_id bigint NOT NULL,
    skill_id bigint NOT NULL,
    posting_id bigint NOT NULL REFERENCES job_postings (posting_id) ON DELETE CASCADE,
    line text NOT NULL,
    PRIMARY KEY (role_id, skill_id, posting_id),
    FOREIGN KEY (role_id, skill_id) REFERENCES role_skills (role_id, skill_id) ON DELETE CASCADE
);
COMMENT ON TABLE role_skill_sources IS 'The job posting lines each role skill explanation is based on';