from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_options import EMPLOYMENT_TYPES, LOCATIONS, TITLE_MAX, description_error
from kerjaready_shared.request_body import read_json_body

INVALID_BODY = {"message": "Check the listing details and try again."}
NO_TITLE = {"message": "Enter a job title."}
LONG_TITLE = {"message": f"Shorten the job title to {TITLE_MAX} characters or fewer."}
INVALID_ROLE = {"message": "Choose the role this job belongs to."}
INVALID_LOCATION = {"message": "Choose a location from the list."}
INVALID_EMPLOYMENT_TYPE = {"message": "Choose an employment type from the list."}
NO_SKILLS = {"message": "Add at least one skill before you publish this listing."}
INVALID_SKILLS = {"message": "Choose skills from the KerjaReady skill list."}

ROLE = "SELECT role_id FROM roles WHERE role_id = :role_id"
SKILLS = "SELECT skill_id FROM skills WHERE skill_id = ANY(CAST(string_to_array(:skill_ids, ',') AS bigint[]))"
CREATE_LISTING = """
WITH listing AS (
    INSERT INTO job_listings (recruiter_id, role_id, title, description, location, employment_type, status)
    VALUES (CAST(:user_id AS uuid), :role_id, :title, :description, :location, :employment_type, 'open')
    RETURNING listing_id
), listing_skill_rows AS (
    INSERT INTO listing_skills (listing_id, skill_id)
    SELECT listing.listing_id, skill_id
    FROM listing CROSS JOIN unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[])) AS skill_id
)
SELECT listing_id FROM listing
"""

BIGINT_MAX = 2**63 - 1


def is_id(value):
    return type(value) is int and 0 < value <= BIGINT_MAX


def text(name, value):
    return {"name": name, "value": {"stringValue": value}}


def long(name, value):
    return {"name": name, "value": {"longValue": value}}


def check(body):
    title = body.get("title")
    if not isinstance(title, str) or not title.strip():
        return NO_TITLE
    if len(title.strip()) > TITLE_MAX:
        return LONG_TITLE
    if not is_id(body.get("role_id")):
        return INVALID_ROLE
    if body.get("location") not in LOCATIONS:
        return INVALID_LOCATION
    employment_type = body.get("employment_type")
    if not isinstance(employment_type, str) or employment_type not in EMPLOYMENT_TYPES:
        return INVALID_EMPLOYMENT_TYPE
    description = body.get("description")
    if not isinstance(description, str):
        return {"message": description_error("")}
    error = description_error(description.strip())
    if error:
        return {"message": error}
    skill_ids = body.get("skill_ids")
    if not isinstance(skill_ids, list) or not skill_ids:
        return NO_SKILLS
    if not all(is_id(skill_id) for skill_id in skill_ids) or len(set(skill_ids)) != len(skill_ids):
        return INVALID_SKILLS
    return None


@api_handler
def handler(event, user):
    body = read_json_body(event)
    if body is None:
        return 400, INVALID_BODY
    problem = check(body)
    if problem:
        return 400, problem

    role_id = body["role_id"]
    if not run_query(ROLE, [long("role_id", role_id)]):
        return 400, INVALID_ROLE

    skill_ids = ",".join(str(skill_id) for skill_id in body["skill_ids"])
    found = run_query(SKILLS, [text("skill_ids", skill_ids)])
    if len(found) != len(body["skill_ids"]):
        return 400, INVALID_SKILLS

    rows = run_query(
        CREATE_LISTING,
        [
            text("user_id", user["user_id"]),
            long("role_id", role_id),
            text("title", body["title"].strip()),
            text("description", body["description"].strip()),
            text("location", body["location"]),
            text("employment_type", body["employment_type"]),
            text("skill_ids", skill_ids),
        ],
    )
    return 201, {"listing_id": rows[0]["listing_id"]}
