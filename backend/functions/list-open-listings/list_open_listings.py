from kerjaready_shared import match_scores
from kerjaready_shared.applications import own_application
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_options import LOCATIONS
from kerjaready_shared.listing_validation import (
    INVALID_LOCATION,
    INVALID_MATCH,
    INVALID_ROLE_FILTER,
    long,
    null,
    parse_id,
    read_match,
    text,
)

OPEN_LISTINGS = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.location, jl.employment_type,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at,
       a.status AS application_status,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at
FROM job_listings jl
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
LEFT JOIN applications a ON a.listing_id = jl.listing_id AND a.candidate_id = CAST(:user_id AS uuid)
WHERE jl.status = 'open'
  AND (CAST(:role_id AS bigint) IS NULL OR jl.role_id = CAST(:role_id AS bigint))
  AND (CAST(:location AS text) IS NULL OR jl.location = CAST(:location AS text))
ORDER BY jl.created_at DESC, jl.listing_id DESC
"""

SCORED_OPEN_LISTINGS = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.location, jl.employment_type,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at,
       a.status AS application_status,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at,
       sk.required_count, sk.evidenced_count
FROM job_listings jl
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
LEFT JOIN applications a ON a.listing_id = jl.listing_id AND a.candidate_id = CAST(:user_id AS uuid)
CROSS JOIN LATERAL (
    SELECT count(*) AS required_count, count(rs.skill_id) AS evidenced_count
    FROM listing_skills ls
    LEFT JOIN resume_skills rs ON rs.resume_id = :resume_id AND rs.skill_id = ls.skill_id
    WHERE ls.listing_id = jl.listing_id
) sk
WHERE jl.status = 'open'
  AND (CAST(:role_id AS bigint) IS NULL OR jl.role_id = CAST(:role_id AS bigint))
  AND (CAST(:location AS text) IS NULL OR jl.location = CAST(:location AS text))
ORDER BY jl.created_at DESC, jl.listing_id DESC
"""

FIELDS = ("listing_id", "title", "company_name", "role_title", "location", "employment_type", "posted_at")


@api_handler
def handler(event, user):
    query = event.get("queryStringParameters") or {}

    role_id = None
    if "role_id" in query:
        role_id = parse_id(query["role_id"])
        if role_id is None:
            return 400, INVALID_ROLE_FILTER

    location = query.get("location")
    if location is not None and location not in LOCATIONS:
        return 400, INVALID_LOCATION

    match = read_match(query)
    if match is None:
        return 400, INVALID_MATCH

    resume = match_scores.latest_assessed_resume(user["user_id"])
    scored = match and resume is not None

    parameters = [
        null("role_id") if role_id is None else long("role_id", role_id),
        null("location") if location is None else text("location", location),
        text("user_id", user["user_id"]),
    ]
    if scored:
        rows = run_query(SCORED_OPEN_LISTINGS, parameters + [long("resume_id", resume["resume_id"])])
    else:
        rows = run_query(OPEN_LISTINGS, parameters)

    listings = []
    for row in rows:
        listing = {field: row[field] for field in FIELDS}
        listing["application"] = own_application(row)
        if scored:
            listing["match"] = match_scores.match_score(row["evidenced_count"], row["required_count"])
        listings.append(listing)
    return 200, {"listings": listings, "resume": match_scores.resume_summary(resume)}
