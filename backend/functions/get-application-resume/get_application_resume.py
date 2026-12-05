from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import NOT_FOUND, path_application_id
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import long, text
from kerjaready_shared.resume_links import view_url

VIEW_SECONDS = 300

RESUME = """
SELECT res.s3_key, res.file_name
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id
WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)
"""


@api_handler
def handler(event, user):
    application_id = path_application_id(event)
    if application_id is None:
        return 404, NOT_FOUND

    rows = run_query(RESUME, [long("application_id", application_id), text("user_id", user["user_id"])])
    if not rows:
        return 404, NOT_FOUND
    return 200, {"url": view_url(rows[0]["s3_key"], VIEW_SECONDS), "file_name": rows[0]["file_name"]}
