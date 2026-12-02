from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query


@api_handler
def handler(event, user):
    skills = run_query("SELECT skill_id, name FROM skills ORDER BY name")
    return 200, {"skills": skills}
