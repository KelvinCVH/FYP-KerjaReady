from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_skills import detect_skills
from kerjaready_shared.listing_validation import NOT_FOUND, long, path_listing_id, text

LISTING = """
SELECT jl.listing_id, jl.title, jl.role_id, jl.location, jl.employment_type, jl.description, jl.status,
       (SELECT count(*) FROM applications a WHERE a.listing_id = jl.listing_id) AS applicant_count
FROM job_listings jl
WHERE jl.listing_id = :listing_id AND jl.recruiter_id = CAST(:user_id AS uuid)
"""

LISTING_SKILLS = """
SELECT s.skill_id, s.name
FROM listing_skills ls
JOIN skills s ON s.skill_id = ls.skill_id
WHERE ls.listing_id = :listing_id
ORDER BY s.name
"""

FIELDS = ("listing_id", "title", "role_id", "location", "employment_type", "description", "status", "applicant_count")


def with_lines(saved, description):
    by_name = {skill["name"]: skill for skill in saved}
    found = detect_skills(description)
    detected = [{**by_name[name], "line": line} for name, line in found.items() if name in by_name]
    added = [{**skill, "line": None} for skill in saved if skill["name"] not in found]
    return detected + added


@api_handler
def handler(event, user):
    listing_id = path_listing_id(event)
    if listing_id is None:
        return 404, NOT_FOUND

    rows = run_query(LISTING, [long("listing_id", listing_id), text("user_id", user["user_id"])])
    if not rows:
        return 404, NOT_FOUND
    row = rows[0]

    saved = [
        {"skill_id": skill["skill_id"], "name": skill["name"]}
        for skill in run_query(LISTING_SKILLS, [long("listing_id", listing_id)])
    ]
    listing = {field: row[field] for field in FIELDS}
    listing["skills_locked"] = row["applicant_count"] > 0
    listing["skills"] = with_lines(saved, row["description"])
    return 200, {"listing": listing}
