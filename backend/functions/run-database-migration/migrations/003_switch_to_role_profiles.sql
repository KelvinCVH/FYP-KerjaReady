-- Role profiles replace chunk retrieval.
DROP TABLE IF EXISTS posting_chunks;

-- Use the JobStreet ID so the knowledge base load can rerun safely.
ALTER TABLE job_postings ALTER COLUMN posting_id DROP IDENTITY IF EXISTS;
ALTER TABLE job_postings ALTER COLUMN posted_date SET NOT NULL;
COMMENT ON TABLE job_postings IS 'Entry-level Malaysian ICT job postings from JobStreet, each mapped to one target role';

INSERT INTO roles (title) VALUES
    ('Software Engineer'),
    ('Frontend Developer'),
    ('Backend Developer'),
    ('Full Stack Developer'),
    ('Mobile Developer'),
    ('AI/ML Engineer'),
    ('Data Scientist'),
    ('Data Engineer'),
    ('Data Analyst'),
    ('Business Analyst'),
    ('QA / Software Tester'),
    ('UI/UX Designer'),
    ('Cybersecurity'),
    ('DevOps Engineer'),
    ('Cloud Engineer'),
    ('Network / Systems Engineer')
ON CONFLICT (title) DO NOTHING;