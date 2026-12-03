from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import NO_LONGER_AVAILABLE, long, path_listing_id

OPEN_LISTING = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.location, jl.employment_type,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at,
       jl.description
FROM job_listings jl
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
WHERE jl.listing_id = :listing_id AND jl.status = 'open'
"""

LISTING_SKILLS = """
SELECT s.name
FROM listing_skills ls
JOIN skills s ON s.skill_id = ls.skill_id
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

    parameters = [long("listing_id", listing_id)]
    rows = run_query(OPEN_LISTING, parameters)
    if not rows:
        return 404, NO_LONGER_AVAILABLE

    listing = {field: rows[0][field] for field in FIELDS}
    listing["skills"] = [row["name"] for row in run_query(LISTING_SKILLS, parameters)]
    return 200, {"listing": listing}
