from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import (
    INVALID_BODY,
    INVALID_ROLE,
    INVALID_SKILLS,
    NO_SKILLS_TO_SAVE,
    NOT_FOUND,
    ROLE,
    SKILLS,
    check,
    listing_parameters,
    long,
    path_listing_id,
    skill_id_list,
    text,
)
from kerjaready_shared.request_body import read_json_body

CLOSED = {"message": "This listing is closed, so it can't be edited."}
SKILLS_LOCKED = {"message": "Skills are locked because candidates have applied."}

SAME_SKILLS = """ARRAY(SELECT ls.skill_id FROM listing_skills ls WHERE ls.listing_id = jl.listing_id ORDER BY ls.skill_id)
          = ARRAY(SELECT id FROM unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[])) AS id ORDER BY id)"""

UPDATE_LISTING = f"""
WITH updated AS (
    UPDATE job_listings jl
    SET title = :title, role_id = :role_id, description = :description,
        location = :location, employment_type = :employment_type
    WHERE jl.listing_id = :listing_id
      AND jl.recruiter_id = CAST(:user_id AS uuid)
      AND jl.status = 'open'
      AND (NOT EXISTS (SELECT 1 FROM applications a WHERE a.listing_id = jl.listing_id)
           OR {SAME_SKILLS})
    RETURNING jl.listing_id
), removed AS (
    DELETE FROM listing_skills ls
    USING updated
    WHERE ls.listing_id = updated.listing_id
      AND ls.skill_id <> ALL (CAST(string_to_array(:skill_ids, ',') AS bigint[]))
), added AS (
    INSERT INTO listing_skills (listing_id, skill_id)
    SELECT updated.listing_id, skill_id
    FROM updated CROSS JOIN unnest(CAST(string_to_array(:skill_ids, ',') AS bigint[])) AS skill_id
    ON CONFLICT (listing_id, skill_id) DO NOTHING
)
SELECT listing_id FROM updated
"""

LISTING_STATUS = """
SELECT status FROM job_listings
WHERE listing_id = :listing_id AND recruiter_id = CAST(:user_id AS uuid)
"""


def refusal(status_rows):
    if not status_rows:
        return 404, NOT_FOUND
    if status_rows[0]["status"] == "closed":
        return 409, CLOSED
    return 409, SKILLS_LOCKED


@api_handler
def handler(event, user):
    listing_id = path_listing_id(event)
    if listing_id is None:
        return 404, NOT_FOUND

    body = read_json_body(event)
    if body is None:
        return 400, INVALID_BODY
    problem = check(body, NO_SKILLS_TO_SAVE)
    if problem:
        return 400, problem

    if not run_query(ROLE, [long("role_id", body["role_id"])]):
        return 400, INVALID_ROLE

    found = run_query(SKILLS, [text("skill_ids", skill_id_list(body))])
    if len(found) != len(body["skill_ids"]):
        return 400, INVALID_SKILLS

    parameters = [long("listing_id", listing_id), *listing_parameters(user["user_id"], body)]
    if run_query(UPDATE_LISTING, parameters):
        return 200, {"listing_id": listing_id}

    return refusal(run_query(LISTING_STATUS, [long("listing_id", listing_id), text("user_id", user["user_id"])]))
