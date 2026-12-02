from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import text

LISTINGS = """
SELECT jl.listing_id, jl.title, r.title AS role_title, jl.location, jl.employment_type, jl.status,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at,
       jl.description,
       (SELECT count(*) FROM applications a WHERE a.listing_id = jl.listing_id) AS applicant_count
FROM job_listings jl
JOIN roles r ON r.role_id = jl.role_id
WHERE jl.recruiter_id = CAST(:user_id AS uuid)
ORDER BY jl.created_at DESC, jl.listing_id DESC
"""

LISTING_SKILLS = """
SELECT ls.listing_id, s.name
FROM listing_skills ls
JOIN job_listings jl ON jl.listing_id = ls.listing_id
JOIN skills s ON s.skill_id = ls.skill_id
WHERE jl.recruiter_id = CAST(:user_id AS uuid)
ORDER BY s.name
"""

FIELDS = (
    "listing_id",
    "title",
    "role_title",
    "location",
    "employment_type",
    "status",
    "posted_at",
    "applicant_count",
    "description",
)


@api_handler
def handler(event, user):
    parameters = [text("user_id", user["user_id"])]
    rows = run_query(LISTINGS, parameters)
    if not rows:
        return 200, {"listings": []}

    skills = {}
    for row in run_query(LISTING_SKILLS, parameters):
        skills.setdefault(row["listing_id"], []).append(row["name"])

    listings = [
        {**{field: row[field] for field in FIELDS}, "skills": skills.get(row["listing_id"], [])} for row in rows
    ]
    return 200, {"listings": listings}
