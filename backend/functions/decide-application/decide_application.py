import json
import os

import boto3
from botocore.config import Config
from kerjaready_shared.api_handler import api_handler
from kerjaready_shared.applications import DECISIONS, NOT_FOUND, SUBMITTED, path_application_id
from kerjaready_shared.data_api import run_query
from kerjaready_shared.decision_reasons import NOTE_MAX, OTHER, REJECTION_REASONS
from kerjaready_shared.listing_validation import INVALID_MATCH, long, null, text
from kerjaready_shared.request_body import read_json_body

NO_DECISION = {"message": "Choose accept or reject."}
NO_REASON = {"message": "Choose a reason for rejecting."}
NO_OTHER_NOTE = {"message": "Add a note when the reason is Other."}
LONG_NOTE = {"message": f"Shorten the note to {NOTE_MAX} characters or fewer."}
ALREADY_DECIDED = {"message": "This application already has a decision."}
REJECTED = "rejected"

DECIDE = f"""
UPDATE applications a
SET status = :decision, decision_reason = :reason, decided_at = now()
FROM job_listings jl
WHERE a.application_id = :application_id
  AND a.status = '{SUBMITTED}'
  AND jl.listing_id = a.listing_id
  AND jl.recruiter_id = CAST(:user_id AS uuid)
RETURNING a.status, to_char(a.decided_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS decided_at
"""

OWN_APPLICATION = """
SELECT a.status
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
WHERE a.application_id = :application_id AND jl.recruiter_id = CAST(:user_id AS uuid)
"""

_sqs = None


def _client():
    global _sqs
    if _sqs is None:
        _sqs = boto3.client(
            "sqs",
            config=Config(connect_timeout=2, read_timeout=3, retries={"max_attempts": 2, "mode": "standard"}),
        )
    return _sqs


def queue_decision_email(application_id):
    try:
        _client().send_message(
            QueueUrl=os.environ["DECISION_EMAIL_QUEUE_URL"],
            MessageBody=json.dumps({"application_id": application_id}),
        )
    except Exception as error:
        print(json.dumps({
            "decision_email": "not_queued",
            "application_id": application_id,
            "error_type": type(error).__name__,
        }))


def is_reason_id(value):
    return type(value) is int and 0 <= value < len(REJECTION_REASONS)


def saved_reason(decision, reason_id, note):
    if decision != REJECTED:
        return note or None
    if reason_id == OTHER:
        return note
    preset = f"{REJECTION_REASONS[reason_id]}."
    return f"{preset}\n\n{note}" if note else preset


def check(body):
    decision = body.get("decision")
    if not isinstance(decision, str) or decision not in DECISIONS:
        return NO_DECISION
    rejecting = decision == REJECTED
    reason_id = body.get("reason_id")
    if rejecting and not is_reason_id(reason_id):
        return NO_REASON
    note = body.get("note")
    if note is not None and not isinstance(note, str):
        return INVALID_MATCH
    note = (note or "").strip()
    if len(note) > NOTE_MAX:
        return LONG_NOTE
    if rejecting and reason_id == OTHER and not note:
        return NO_OTHER_NOTE
    return None


@api_handler
def handler(event, user):
    application_id = path_application_id(event)
    if application_id is None:
        return 404, NOT_FOUND

    body = read_json_body(event) or {}
    error = check(body)
    if error:
        return 400, error

    decision = body["decision"]
    reason = saved_reason(decision, body.get("reason_id"), (body.get("note") or "").strip())
    parameters = [long("application_id", application_id), text("user_id", user["user_id"])]
    reason_parameter = null("reason") if reason is None else text("reason", reason)
    rows = run_query(DECIDE, parameters + [text("decision", decision), reason_parameter])
    if rows:
        queue_decision_email(application_id)
        return 200, {"status": rows[0]["status"], "decided_at": rows[0]["decided_at"]}

    if run_query(OWN_APPLICATION, parameters):
        return 409, ALREADY_DECIDED
    return 404, NOT_FOUND
