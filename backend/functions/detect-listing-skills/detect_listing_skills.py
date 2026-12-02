import json

from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_options import description_error
from kerjaready_shared.listing_skills import detect_skills
from kerjaready_shared.request_body import read_json_body

NO_DESCRIPTION = {"message": "Enter a job description."}

SKILL_IDS = """
SELECT skill_id, name
FROM skills
WHERE name IN (SELECT jsonb_array_elements_text(CAST(:names AS jsonb)))
"""


@api_handler
def handler(event, user):
    body = read_json_body(event)
    if body is None or not isinstance(body.get("description"), str):
        return 400, NO_DESCRIPTION

    description = body["description"].strip()
    error = description_error(description)
    if error:
        return 400, {"message": error}

    found = detect_skills(description)
    if not found:
        return 200, {"skills": []}

    rows = run_query(SKILL_IDS, [{"name": "names", "value": {"stringValue": json.dumps(list(found))}}])
    ids = {row["name"]: row["skill_id"] for row in rows}
    missing = [name for name in found if name not in ids]
    if missing:
        print(json.dumps({"skills_not_in_table": missing}))

    skills = [{"skill_id": ids[name], "name": name, "line": line} for name, line in found.items() if name in ids]
    return 200, {"skills": skills}
