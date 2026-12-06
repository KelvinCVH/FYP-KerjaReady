import json
import os

import boto3
from kerjaready_shared.data_api import run_query
from kerjaready_shared.roadmap_runs import DONE, FAILED, ISO_UTC, REPORTED_RUN_STATUS_SQL, RUNNING, STALE_RUN_SQL

INSIGHT = "insight"
NONE = "none"

CREATE_RUN = f"""
INSERT INTO agent_runs (candidate_id, resume_id, role_id, application_id, output_type)
SELECT a.candidate_id, a.resume_id, jl.role_id, a.application_id, '{INSIGHT}'
FROM applications a
JOIN job_listings jl ON jl.listing_id = a.listing_id
WHERE a.application_id = :application_id
ON CONFLICT DO NOTHING
RETURNING run_id
"""

CLOSE_STALE = f"""
UPDATE agent_runs
SET status = '{FAILED}', error = 'Stopped before it finished', finished_at = NOW()
WHERE application_id = :application_id AND output_type = '{INSIGHT}' AND {STALE_RUN_SQL}
"""

FAIL_START = f"""
UPDATE agent_runs
SET status = '{FAILED}', error = 'The agent could not be started', finished_at = NOW()
WHERE run_id = :run_id
"""

LATEST_INSIGHT = f"""LEFT JOIN LATERAL (
    SELECT {REPORTED_RUN_STATUS_SQL} AS status, model_id, prompt_version,
           {ISO_UTC.format('finished_at')} AS written_at, CAST(output AS text) AS output
    FROM agent_runs
    WHERE agent_runs.application_id = a.application_id AND output_type = '{INSIGHT}'
    ORDER BY created_at DESC, run_id DESC
    LIMIT 1
) ins ON true"""

INSIGHT_COLUMNS = """ins.status AS insight_status, ins.model_id AS insight_model_id,
       ins.prompt_version AS insight_prompt_version, ins.written_at AS insight_written_at,
       ins.output AS insight_output"""

_lambda = None


def _client():
    global _lambda
    if _lambda is None:
        _lambda = boto3.client("lambda")
    return _lambda


def _id(name, value):
    return [{"name": name, "value": {"longValue": value}}]


def _names(value):
    return isinstance(value, list) and all(isinstance(name, str) for name in value)


def _sentence(item):
    sentence = {key: item[key] for key in ("text", "evidenced_skills", "not_evidenced_skills")}
    if not isinstance(sentence["text"], str) or not (
        _names(sentence["evidenced_skills"]) and _names(sentence["not_evidenced_skills"])
    ):
        raise ValueError("Not an insight sentence")
    return sentence


def _sentences(output):
    try:
        sentences = json.loads(output)["sentences"]
        return [_sentence(item) for item in sentences] if isinstance(sentences, list) and sentences else None
    except (TypeError, ValueError, KeyError):
        return None


def reported_status(row):
    status = row.get("insight_status")
    if status is None:
        return NONE
    if status == DONE and _sentences(row.get("insight_output")) is None:
        return FAILED
    return status if status in (RUNNING, DONE) else FAILED


def insight(row):
    status = reported_status(row)
    if status != DONE:
        return {"status": status}
    return {
        "status": DONE,
        "sentences": _sentences(row["insight_output"]),
        "model_id": row.get("insight_model_id"),
        "prompt_version": row.get("insight_prompt_version"),
        "written_at": row.get("insight_written_at"),
    }


def close_stale(application_id):
    run_query(CLOSE_STALE, _id("application_id", application_id))


def invoke(run_id):
    _client().invoke(
        FunctionName=os.environ["GUIDANCE_FUNCTION_NAME"],
        InvocationType="Event",
        Payload=json.dumps({"run_id": run_id, "output_type": INSIGHT}).encode("utf-8"),
    )


def start(application_id):
    created = run_query(CREATE_RUN, _id("application_id", application_id))
    if not created:
        return None
    run_id = created[0]["run_id"]
    try:
        invoke(run_id)
    except Exception:
        run_query(FAIL_START, _id("run_id", run_id))
        raise
    return run_id


def start_quietly(application_id):
    try:
        start(application_id)
    except Exception as error:
        print(json.dumps({"insight_run": "not_started", "application_id": application_id,
                          "error_type": type(error).__name__}))
