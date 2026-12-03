import re

from kerjaready_shared.listing_options import EMPLOYMENT_TYPES, LOCATIONS, TITLE_MAX, description_error

INVALID_BODY = {"message": "Check the listing details and try again."}
NO_TITLE = {"message": "Enter a job title."}
LONG_TITLE = {"message": f"Shorten the job title to {TITLE_MAX} characters or fewer."}
INVALID_ROLE = {"message": "Choose the role this job belongs to."}
INVALID_LOCATION = {"message": "Choose a location from the list."}
INVALID_EMPLOYMENT_TYPE = {"message": "Choose an employment type from the list."}
NO_SKILLS_TO_PUBLISH = {"message": "Add at least one skill before you publish this listing."}
NO_SKILLS_TO_SAVE = {"message": "Add at least one skill before you save this listing."}
INVALID_SKILLS = {"message": "Choose skills from the KerjaReady skill list."}
NOT_FOUND = {"message": "We couldn't find this listing."}
NO_LONGER_AVAILABLE = {"message": "This listing is no longer available."}
INVALID_ROLE_FILTER = {"message": "Choose a role from the list."}
INVALID_MATCH = {"message": "Check the request and try again."}

ROLE = "SELECT role_id FROM roles WHERE role_id = :role_id"
SKILLS = "SELECT skill_id FROM skills WHERE skill_id = ANY(CAST(string_to_array(:skill_ids, ',') AS bigint[]))"

BIGINT_MAX = 2**63 - 1
ID_TEXT = re.compile(r"[1-9][0-9]{0,17}")


def is_id(value):
    return type(value) is int and 0 < value <= BIGINT_MAX


def text(name, value):
    return {"name": name, "value": {"stringValue": value}}


def long(name, value):
    return {"name": name, "value": {"longValue": value}}


def null(name):
    return {"name": name, "value": {"isNull": True}}


def parse_id(value):
    if not isinstance(value, str) or not ID_TEXT.fullmatch(value):
        return None
    return int(value)


def path_listing_id(event):
    return parse_id((event.get("pathParameters") or {}).get("listing_id"))


def read_match(query):
    if "match" not in query:
        return False
    return True if query["match"] == "true" else None


def check(body, no_skills):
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
        return no_skills
    if not all(is_id(skill_id) for skill_id in skill_ids) or len(set(skill_ids)) != len(skill_ids):
        return INVALID_SKILLS
    return None


def skill_id_list(body):
    return ",".join(str(skill_id) for skill_id in body["skill_ids"])


def listing_parameters(user_id, body):
    return [
        text("user_id", user_id),
        long("role_id", body["role_id"]),
        text("title", body["title"].strip()),
        text("description", body["description"].strip()),
        text("location", body["location"]),
        text("employment_type", body["employment_type"]),
        text("skill_ids", skill_id_list(body)),
    ]
