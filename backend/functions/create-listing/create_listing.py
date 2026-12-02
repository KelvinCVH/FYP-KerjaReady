from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import (
    INVALID_BODY,
    INVALID_ROLE,
    INVALID_SKILLS,
    NO_SKILLS_TO_PUBLISH,
    ROLE,
    SKILLS,
    check,
    listing_parameters,
    long,
    skill_id_list,
    text,
)
from kerjaready_shared.request_body import read_json_body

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


@api_handler
def handler(event, user):
    body = read_json_body(event)
    if body is None:
        return 400, INVALID_BODY
    problem = check(body, NO_SKILLS_TO_PUBLISH)
    if problem:
        return 400, problem

    if not run_query(ROLE, [long("role_id", body["role_id"])]):
        return 400, INVALID_ROLE

    found = run_query(SKILLS, [text("skill_ids", skill_id_list(body))])
    if len(found) != len(body["skill_ids"]):
        return 400, INVALID_SKILLS

    rows = run_query(CREATE_LISTING, listing_parameters(user["user_id"], body))
    return 201, {"listing_id": rows[0]["listing_id"]}
