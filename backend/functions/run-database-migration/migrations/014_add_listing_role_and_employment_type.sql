-- Listing role and employment type (KR-105)

-- job_listings table: The role candidates target to find the listing, and how the job is employed
ALTER TABLE job_listings ADD COLUMN IF NOT EXISTS role_id bigint NOT NULL REFERENCES roles (role_id);
ALTER TABLE job_listings ADD COLUMN IF NOT EXISTS employment_type varchar(20) NOT NULL
    CHECK (employment_type IN ('full_time', 'part_time', 'contract', 'internship'));
COMMENT ON COLUMN job_listings.role_id IS 'Role the listing is for; candidates who target it see the listing';
COMMENT ON COLUMN job_listings.employment_type IS 'full_time, part_time, contract or internship';

-- listing_skills table: Skills are now confirmed by the recruiter
COMMENT ON TABLE listing_skills IS 'Skills required by a job listing, detected from its description and confirmed by the recruiter';
