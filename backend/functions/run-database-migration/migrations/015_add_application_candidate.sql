-- Who applied (KR-103): one application per candidate per listing

-- applications table: The candidate who applied. The resume they sent stays in resume_id
ALTER TABLE applications ADD COLUMN IF NOT EXISTS candidate_id uuid NOT NULL REFERENCES users (user_id) ON DELETE CASCADE;
COMMENT ON COLUMN applications.candidate_id IS 'Candidate who applied; resume_id keeps the resume they sent, even after a newer upload';
CREATE UNIQUE INDEX IF NOT EXISTS applications_candidate_id_listing_id_index ON applications (candidate_id, listing_id);
COMMENT ON INDEX applications_candidate_id_listing_id_index IS 'One application per candidate per listing';
