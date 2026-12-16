# Save completion by candidate and skill so it persists across roadmap runs.

import re

from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.roadmap_runs import user_parameter

INVALID_SKILL = {"message": "Choose a skill from your roadmap."}
NO_SKILL = {"message": "We couldn't find this skill."}
NOT_ALLOWED = {"message": "Use PUT to mark a skill done or DELETE to undo it."}

# Require ASCII digits because isdigit() also accepts characters int() rejects.
SKILL_ID = re.compile(r"[1-9][0-9]{0,17}")

SKILL = "SELECT skill_id FROM skills WHERE skill_id = :skill_id"
MARK = """
INSERT INTO done_skills (candidate_id, skill_id) VALUES (CAST(:user_id AS uuid), :skill_id)
ON CONFLICT DO NOTHING
"""
UNMARK = """
DELETE FROM done_skills WHERE candidate_id = CAST(:user_id AS uuid) AND skill_id = :skill_id
"""
WRITES = {"PUT": (MARK, True), "DELETE": (UNMARK, False)}


@api_handler
def handler(event, user):
    method = event.get("routeKey", "").split(" ", 1)[0]
    if method not in WRITES:
        return 405, NOT_ALLOWED

    value = (event.get("pathParameters") or {}).get("skill_id") or ""
    if not SKILL_ID.fullmatch(value):
        return 400, INVALID_SKILL
    skill_id = int(value)
    skill_parameter = {"name": "skill_id", "value": {"longValue": skill_id}}

    if not run_query(SKILL, [skill_parameter]):
        return 404, NO_SKILL

    sql, done = WRITES[method]
    run_query(sql, [user_parameter(user["user_id"]), skill_parameter])
    return 200, {"skill_id": skill_id, "done": done}
