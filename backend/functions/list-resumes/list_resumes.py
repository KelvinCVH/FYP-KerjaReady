# List uploaded resume assessments from newest to oldest.

from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.data_api import run_query
from kerjaready_shared.resume_status import REPORTED_STATUS_SQL, UPLOADING

LIMIT = 50
# Return UTC timestamps in ISO 8601 for consistent browser parsing.
ISO_UTC = """to_char({} AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')"""


@api_handler
def handler(event, user):
    rows = run_query(
        f"SELECT resume_id, file_name, {ISO_UTC.format('uploaded_at')} AS uploaded_at, "
        f"{REPORTED_STATUS_SQL} AS status, failure_reason "
        "FROM resumes "
        f"WHERE candidate_id = CAST(:user_id AS uuid) AND status <> '{UPLOADING}' "
        f"ORDER BY resume_id DESC LIMIT {LIMIT}",
        [{"name": "user_id", "value": {"stringValue": user["user_id"]}}],
    )
    return 200, {
        "resumes": [
            {
                "resume_id": row["resume_id"],
                "file_name": row["file_name"],
                "uploaded_at": row["uploaded_at"],
                "status": row["status"],
                "failure_reason": row.get("failure_reason"),
            }
            for row in rows
        ]
    }