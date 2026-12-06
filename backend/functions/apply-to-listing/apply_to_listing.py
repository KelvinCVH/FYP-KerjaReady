from kerjaready_shared import insight_runs, match_scores
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import NO_LONGER_AVAILABLE, long, path_listing_id, text

NO_ASSESSED_RESUME = {"message": "Upload your resume and wait for its assessment before you apply."}
ALREADY_APPLIED = {"message": "You have already applied to this job."}

APPLY = """
INSERT INTO applications (listing_id, resume_id, candidate_id)
SELECT jl.listing_id, :resume_id, CAST(:user_id AS uuid)
FROM job_listings jl
WHERE jl.listing_id = :listing_id AND jl.status = 'open'
ON CONFLICT (candidate_id, listing_id) DO NOTHING
RETURNING application_id,
          to_char(applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at
"""

OWN_APPLICATION = """
SELECT application_id FROM applications
WHERE candidate_id = CAST(:user_id AS uuid) AND listing_id = :listing_id
"""


@api_handler
def handler(event, user):
    listing_id = path_listing_id(event)
    if listing_id is None:
        return 404, NO_LONGER_AVAILABLE

    resume = match_scores.latest_assessed_resume(user["user_id"])
    if resume is None:
        return 409, NO_ASSESSED_RESUME

    parameters = [long("listing_id", listing_id), text("user_id", user["user_id"])]
    rows = run_query(APPLY, parameters + [long("resume_id", resume["resume_id"])])
    if rows:
        insight_runs.start_quietly(rows[0]["application_id"])
        return 201, {"application_id": rows[0]["application_id"], "applied_at": rows[0]["applied_at"]}

    if run_query(OWN_APPLICATION, parameters):
        return 409, ALREADY_APPLIED
    return 404, NO_LONGER_AVAILABLE
