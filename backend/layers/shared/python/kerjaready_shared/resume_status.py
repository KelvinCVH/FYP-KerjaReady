from kerjaready_shared.data_api import run_query

UPLOADING = "uploading"
UPLOADED = "uploaded"
READING = "reading"
RATING = "rating"
DONE = "done"
FAILED = "failed"
TIMED_OUT = "timed_out"

RUNNING = (UPLOADING, UPLOADED, READING, RATING)

# Keep this above the process-resume timeout so a stalled run has already stopped.
STALE_AFTER_SECONDS = 120

# Only the "error" failure reason can be retried with the same file.
NOT_PDF = "not_pdf"
NO_TEXT = "no_text"
ERROR = "error"

_RUNNING_SQL = ", ".join(f"'{status}'" for status in RUNNING)

# Use the database clock to detect stalled runs.
STALE_SQL = (
    f"(status IN ({_RUNNING_SQL}) "
    f"AND status_updated_at < NOW() - make_interval(secs => {STALE_AFTER_SECONDS}))"
)

RETRYABLE_SQL = f"((status = '{FAILED}' AND failure_reason = '{ERROR}') OR {STALE_SQL})"

# Report stalled runs as timed out and map uploading to uploaded.
REPORTED_STATUS_SQL = (
    f"CASE WHEN {STALE_SQL} THEN '{TIMED_OUT}' "
    f"WHEN status = '{UPLOADING}' THEN '{UPLOADED}' "
    "ELSE status END"
)


def set_status(resume_id, status, failure_reason=None):
    # Reset the timeout clock whenever the status changes.
    run_query(
        "UPDATE resumes SET status = :status, failure_reason = :failure_reason, status_updated_at = NOW() "
        "WHERE resume_id = :resume_id",
        [
            {"name": "status", "value": {"stringValue": status}},
            {
                "name": "failure_reason",
                "value": {"isNull": True} if failure_reason is None else {"stringValue": failure_reason},
            },
            {"name": "resume_id", "value": {"longValue": resume_id}},
        ],
    )
