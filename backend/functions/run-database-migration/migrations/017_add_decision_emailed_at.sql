ALTER TABLE applications ADD COLUMN IF NOT EXISTS decision_emailed_at timestamptz;
COMMENT ON COLUMN applications.decision_emailed_at IS 'When SES accepted the email telling the candidate about the decision; null until then';
