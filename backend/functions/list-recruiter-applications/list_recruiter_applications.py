from kerjaready_shared import insight_runs
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import SUBMITTED
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import text
from kerjaready_shared.match_scores import match_score

LISTINGS = """
SELECT jl.listing_id, jl.title, r.title AS role_title, jl.location, jl.employment_type, jl.status,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at
FROM job_listings jl
JOIN roles r ON r.role_id = jl.role_id
WHERE jl.recruiter_id = CAST(:user_id AS uuid)
ORDER BY jl.created_at DESC, jl.listing_id DESC
"""

APPLICANTS = f"""
SELECT a.application_id, a.listing_id, u.full_name AS candidate_name, u.email AS candidate_email,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at,
       a.status,
       to_char(a.decided_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS decided_at,
       res.file_name AS resume_file_name,
       sk.required_count, sk.evidenced_count,
       to_char(rr.rated_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS skills_matched_at,
       {insight_runs.INSIGHT_COLUMNS}
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN users u ON u.user_id = a.candidate_id
JOIN resumes res ON res.resume_id = a.resume_id AND res.candidate_id = a.candidate_id
CROSS JOIN LATERAL (
    SELECT count(*) AS required_count, count(rs.skill_id) AS evidenced_count
    FROM listing_skills ls
    LEFT JOIN resume_skills rs ON rs.resume_id = a.resume_id AND rs.skill_id = ls.skill_id
    WHERE ls.listing_id = a.listing_id
) sk
LEFT JOIN resume_ratings rr ON rr.resume_id = a.resume_id
{insight_runs.LATEST_INSIGHT}
WHERE jl.recruiter_id = CAST(:user_id AS uuid)
ORDER BY a.applied_at ASC, a.application_id ASC
"""

LISTING_FIELDS = ("listing_id", "title", "role_title", "location", "employment_type", "status", "posted_at")


def applicant(row):
    decided = row["status"] != SUBMITTED
    return {
        "application_id": row["application_id"],
        "candidate_name": row["candidate_name"],
        "candidate_email": row["candidate_email"],
        "applied_at": row["applied_at"],
        "status": row["status"],
        "decided_at": row.get("decided_at") if decided else None,
        "match": match_score(row["evidenced_count"], row["required_count"]),
        "resume_file_name": row["resume_file_name"],
        "insight": insight_runs.insight(row),
        "skills_matched_at": row.get("skills_matched_at"),
    }


@api_handler
def handler(event, user):
    parameters = [text("user_id", user["user_id"])]
    rows = run_query(LISTINGS, parameters)
    if not rows:
        return 200, {"listings": []}

    listings = [{**{field: row[field] for field in LISTING_FIELDS}, "applicants": []} for row in rows]
    by_id = {listing["listing_id"]: listing for listing in listings}
    for row in run_query(APPLICANTS, parameters):
        listing = by_id.get(row["listing_id"])
        if listing is not None:
            listing["applicants"].append(applicant(row))
    return 200, {"listings": listings}
