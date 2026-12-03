from kerjaready_shared.data_api import run_query
from kerjaready_shared.resume_status import DONE

LATEST_ASSESSED_RESUME = f"""
SELECT r.resume_id, r.file_name,
       to_char(rr.rated_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS assessed_at
FROM resumes r
JOIN resume_ratings rr ON rr.resume_id = r.resume_id
WHERE r.candidate_id = CAST(:user_id AS uuid) AND r.status = '{DONE}'
ORDER BY r.resume_id DESC
LIMIT 1
"""


def latest_assessed_resume(user_id):
    rows = run_query(LATEST_ASSESSED_RESUME, [{"name": "user_id", "value": {"stringValue": user_id}}])
    if not rows:
        return None
    row = rows[0]
    return {"resume_id": row["resume_id"], "file_name": row["file_name"], "assessed_at": row["assessed_at"]}


def resume_summary(resume):
    if resume is None:
        return None
    return {"file_name": resume["file_name"], "assessed_at": resume["assessed_at"]}


def match_percent(evidenced_count, required_count):
    if required_count <= 0:
        return 0
    return (evidenced_count * 200 + required_count) // (required_count * 2)


def match_score(evidenced_count, required_count):
    return {
        "percent": match_percent(evidenced_count, required_count),
        "evidenced_count": evidenced_count,
        "required_count": required_count,
    }
