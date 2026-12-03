from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_options import LOCATIONS
from kerjaready_shared.listing_validation import INVALID_LOCATION, INVALID_ROLE_FILTER, long, null, parse_id, text

OPEN_LISTINGS = """
SELECT jl.listing_id, jl.title, u.company_name, r.title AS role_title, jl.location, jl.employment_type,
       to_char(jl.created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS posted_at
FROM job_listings jl
JOIN users u ON u.user_id = jl.recruiter_id
JOIN roles r ON r.role_id = jl.role_id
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

    parameters = [
        null("role_id") if role_id is None else long("role_id", role_id),
        null("location") if location is None else text("location", location),
    ]
    rows = run_query(OPEN_LISTINGS, parameters)
    return 200, {"listings": [{field: row[field] for field in FIELDS} for row in rows]}
