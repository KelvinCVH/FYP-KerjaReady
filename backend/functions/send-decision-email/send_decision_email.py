import json
import os

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from kerjaready_shared.applications import DECISIONS
from kerjaready_shared.data_api import run_query
from kerjaready_shared.listing_validation import is_id, long

from decision_email import build_email

DECISION = """
SELECT a.status, a.decision_reason,
       to_char(a.applied_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS applied_at,
       to_char(a.decided_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS decided_at,
       a.decision_emailed_at IS NOT NULL AS emailed,
       jl.title, jl.location, recruiter.company_name, candidate.email
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
JOIN users recruiter ON recruiter.user_id = jl.recruiter_id
JOIN users candidate ON candidate.user_id = a.candidate_id
WHERE a.application_id = :application_id
"""

MARK_EMAILED = """
UPDATE applications SET decision_emailed_at = now()
WHERE application_id = :application_id AND decision_emailed_at IS NULL
"""

CHARSET = "UTF-8"

_ses = None


def _client():
    global _ses
    if _ses is None:
        _ses = boto3.client(
            "sesv2",
            config=Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 3, "mode": "standard"}),
        )
    return _ses


def log(outcome, application_id, **details):
    print(json.dumps({"decision_email": outcome, "application_id": application_id, **details}))


def error_details(error):
    details = {"error_type": type(error).__name__}
    if isinstance(error, ClientError):
        details["error_code"] = error.response.get("Error", {}).get("Code")
    return details


def message_application_id(record):
    body = json.loads(record["body"])
    application_id = body.get("application_id") if isinstance(body, dict) else None
    if not is_id(application_id):
        raise ValueError("Not a decision email message")
    return application_id


def part(value):
    return {"Data": value, "Charset": CHARSET}


def send(application_id):
    rows = run_query(DECISION, [long("application_id", application_id)])
    if not rows:
        log("not_found", application_id)
        return
    row = rows[0]
    if row["emailed"]:
        log("already_emailed", application_id)
        return
    if row["status"] not in DECISIONS:
        log("no_decision", application_id)
        return

    email = build_email(row, os.environ["SITE_URL"])
    response = _client().send_email(
        FromEmailAddress=os.environ["EMAIL_FROM"],
        Destination={"ToAddresses": [row["email"]]},
        Content={
            "Simple": {
                "Subject": part(email["subject"]),
                "Body": {"Html": part(email["html"]), "Text": part(email["text"])},
            }
        },
        ConfigurationSetName=os.environ["EMAIL_CONFIGURATION_SET"],
    )
    message_id = response.get("MessageId")
    log("sent", application_id, message_id=message_id)
    try:
        run_query(MARK_EMAILED, [long("application_id", application_id)])
    except Exception as error:
        log("not_marked", application_id, message_id=message_id, **error_details(error))


def handler(event, context):
    failures = []
    for record in event.get("Records") or []:
        application_id = None
        try:
            application_id = message_application_id(record)
            send(application_id)
        except Exception as error:
            log("failed", application_id, **error_details(error))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
