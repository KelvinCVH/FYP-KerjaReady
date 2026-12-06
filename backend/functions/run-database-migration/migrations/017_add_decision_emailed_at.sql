-- Decision emails (KR-108): when SES accepted the email that tells the candidate about a decision

-- applications table: When SES accepted the decision email; null until then
ALTER TABLE applications ADD COLUMN IF NOT EXISTS decision_emailed_at timestamptz;
COMMENT ON COLUMN applications.decision_emailed_at IS 'When SES accepted the email telling the candidate about the decision; null until then';
