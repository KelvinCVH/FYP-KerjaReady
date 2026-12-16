from kerjaready_shared.data_api import run_query

ROADMAP = "roadmap"
RUNNING = "running"
DONE = "done"
FAILED = "failed"

# Keep this above the guidance agent's five-minute timeout before reporting failure.
STALE_AFTER_SECONDS = 360

STALE_RUN_SQL = (
    f"(status = '{RUNNING}' AND created_at < NOW() - make_interval(secs => {STALE_AFTER_SECONDS}))"
)
REPORTED_RUN_STATUS_SQL = f"CASE WHEN {STALE_RUN_SQL} THEN '{FAILED}' ELSE status END"

# Format timestamps as UTC for consistent browser parsing.
ISO_UTC = """to_char({} AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')"""

# Use the latest completed assessment while a newer assessment is running.
CONTEXT = f"""
SELECT u.target_role_id AS role_id, ro.title,
       (SELECT count(*) FROM job_postings jp WHERE jp.role_id = u.target_role_id) AS posting_count,
       latest.resume_id, latest.file_name, {ISO_UTC.format('latest.rated_at')} AS assessed_at
FROM users u
LEFT JOIN roles ro ON ro.role_id = u.target_role_id
LEFT JOIN LATERAL (
    SELECT r.resume_id, r.file_name, rr.rated_at
    FROM resumes r
    JOIN resume_ratings rr ON rr.resume_id = r.resume_id
    WHERE r.candidate_id = u.user_id AND r.status = 'done'
    ORDER BY r.resume_id DESC
    LIMIT 1
) latest ON true
WHERE u.user_id = CAST(:user_id AS uuid)
"""

LATEST_RUN = f"""
SELECT run_id, {REPORTED_RUN_STATUS_SQL} AS status,
       {ISO_UTC.format('created_at')} AS created_at, {ISO_UTC.format('finished_at')} AS finished_at,
       CAST(output AS text) AS output
FROM agent_runs
WHERE resume_id = :resume_id AND role_id = :role_id AND output_type = '{ROADMAP}'
ORDER BY created_at DESC, run_id DESC
LIMIT 1
"""


def user_parameter(user_id):
    return {"name": "user_id", "value": {"stringValue": user_id}}


def resume_and_role_parameters(resume, role):
    return [
        {"name": "resume_id", "value": {"longValue": resume["resume_id"]}},
        {"name": "role_id", "value": {"longValue": role["role_id"]}},
    ]


def context(user_id):
    rows = run_query(CONTEXT, [user_parameter(user_id)])
    row = rows[0] if rows else {}
    resume = None
    if row.get("resume_id") is not None:
        resume = {"resume_id": row["resume_id"], "file_name": row["file_name"], "assessed_at": row["assessed_at"]}
    role = None
    if row.get("role_id") is not None:
        role = {"role_id": row["role_id"], "title": row["title"], "posting_count": row["posting_count"]}
    return resume, role


def latest_run(resume, role):
    rows = run_query(LATEST_RUN, resume_and_role_parameters(resume, role))
    return rows[0] if rows else None


def run_summary(row):
    return {
        "run_id": row["run_id"],
        "status": row["status"],
        "created_at": row["created_at"],
        "finished_at": row.get("finished_at"),
    }