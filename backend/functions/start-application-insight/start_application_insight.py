from kerjaready_shared import insight_runs
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import NOT_FOUND, path_application_id
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import long, text
from kerjaready_shared.roadmap_runs import DONE, RUNNING

ALREADY_RUNNING = {"message": "The insight is already being written."}
ALREADY_WRITTEN = {"message": "This application already has an insight."}

LATEST = f"""
SELECT {insight_runs.INSIGHT_COLUMNS}
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id
{insight_runs.LATEST_INSIGHT}
WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)
"""


@api_handler
def handler(event, user):
    application_id = path_application_id(event)
    if application_id is None:
        return 404, NOT_FOUND

    rows = run_query(LATEST, [long("application_id", application_id), text("user_id", user["user_id"])])
    if not rows:
        return 404, NOT_FOUND

    status = insight_runs.reported_status(rows[0])
    if status == RUNNING:
        return 409, ALREADY_RUNNING
    if status == DONE:
        return 409, ALREADY_WRITTEN

    insight_runs.close_stale(application_id)
    if insight_runs.start(application_id) is None:
        return 409, ALREADY_RUNNING
    return 202, {"insight": {"status": RUNNING}}
