# Use the database clock to report when a resume assessment has timed out.

from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.resume_status import REPORTED_STATUS_SQL

NOT_FOUND = {"message": "We couldn’t find that resume."}


def read_resume_id(event):
    value = (event.get("pathParameters") or {}).get("resume_id", "")
    return int(value) if value.isdigit() else None


@api_handler
def handler(event, user):
    resume_id = read_resume_id(event)
    if resume_id is None:
        return 404, NOT_FOUND

    rows = run_query(
        f"SELECT {REPORTED_STATUS_SQL} AS status, failure_reason FROM resumes "
        "WHERE resume_id = :resume_id AND candidate_id = CAST(:user_id AS uuid)",
        [
            {"name": "resume_id", "value": {"longValue": resume_id}},
            {"name": "user_id", "value": {"stringValue": user["user_id"]}},
        ],
    )
    if not rows:
        return 404, NOT_FOUND

    return 200, {"status": rows[0]["status"], "failure_reason": rows[0].get("failure_reason")}
