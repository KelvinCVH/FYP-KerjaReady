from kerjaready_shared import match_scores
from kerjaready_shared.applications import own_application
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import (
    INVALID_MATCH,
    NO_LONGER_AVAILABLE,
    long,
    path_listing_id,
    read_match,
    text,
)

OPEN_LISTING = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.location, jl.employment_type,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at,
       jl.description,
       a.status AS application_status,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at
FROM job_listings jl
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
LEFT JOIN applications a ON a.listing_id = jl.listing_id AND a.candidate_id = CAST(:user_id AS uuid)
WHERE jl.listing_id = :listing_id AND jl.status = 'open'
"""

LISTING_SKILLS = """
SELECT s.name
FROM listing_skills ls
JOIN skills s ON s.skill_id = ls.skill_id
WHERE ls.listing_id = :listing_id
ORDER BY s.name
"""

SCORED_LISTING_SKILLS = """
SELECT s.name, rs.skill_id IS NOT NULL AS evidenced
FROM listing_skills ls
JOIN skills s ON s.skill_id = ls.skill_id
LEFT JOIN resume_skills rs ON rs.resume_id = :resume_id AND rs.skill_id = ls.skill_id
WHERE ls.listing_id = :listing_id
ORDER BY s.name
"""

FIELDS = (
    "listing_id",
    "title",
    "company_name",
    "role_title",
    "location",
    "employment_type",
    "posted_at",
    "description",
)


@api_handler
def handler(event, user):
    listing_id = path_listing_id(event)
    if listing_id is None:
        return 404, NO_LONGER_AVAILABLE

    match = read_match(event.get("queryStringParameters") or {})
    if match is None:
        return 400, INVALID_MATCH

    parameters = [long("listing_id", listing_id)]
    rows = run_query(OPEN_LISTING, parameters + [text("user_id", user["user_id"])])
    if not rows:
        return 404, NO_LONGER_AVAILABLE

    listing = {field: rows[0][field] for field in FIELDS}
    listing["application"] = own_application(rows[0])
    resume = match_scores.latest_assessed_resume(user["user_id"])

    if match and resume is not None:
        skill_rows = run_query(SCORED_LISTING_SKILLS, parameters + [long("resume_id", resume["resume_id"])])
        listing["skills"] = [row["name"] for row in skill_rows]
        listing["evidenced_skills"] = [row["name"] for row in skill_rows if row["evidenced"]]
        listing["not_evidenced_skills"] = [row["name"] for row in skill_rows if not row["evidenced"]]
        listing["match"] = match_scores.match_score(len(listing["evidenced_skills"]), len(skill_rows))
    else:
        listing["skills"] = [row["name"] for row in run_query(LISTING_SKILLS, parameters)]

    return 200, {"listing": listing, "resume": match_scores.resume_summary(resume)}
