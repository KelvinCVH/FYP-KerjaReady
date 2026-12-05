from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import SUBMITTED
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import text

APPLICATIONS = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.status AS listing_status,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at,
       a.status,
       to_char(a.decided_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS decided_at,
       a.decision_reason,
       res.resume_id, res.file_name
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id
WHERE a.candidate_id = CAST(:user_id AS uuid)
ORDER BY a.applied_at DESC, a.application_id DESC
"""

OPEN = "open"


def reason_text(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return value


def application(row):
    decided = row["status"] != SUBMITTED
    return {
        "listing_id": row["listing_id"],
        "title": row["title"],
        "company_name": row["company_name"],
        "role_title": row["role_title"],
        "listing_open": row["listing_status"] == OPEN,
        "applied_at": row["applied_at"],
        "status": row["status"],
        "decided_at": row.get("decided_at") if decided else None,
        "decision_reason": reason_text(row.get("decision_reason")) if decided else None,
        "resume": {"resume_id": row["resume_id"], "file_name": row["file_name"]},
    }


@api_handler
def handler(event, user):
    rows = run_query(APPLICATIONS, [text("user_id", user["user_id"])])
    return 200, {"applications": [application(row) for row in rows]}
