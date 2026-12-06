"""Write the applicant insight (KR-110) for every application that has no insight run yet.

Applications made before KR-110 was deployed have none. Each one goes through kerjaready-run-guidance-agent
({"application_id": <id>, "output_type": "insight"}), one at a time, so Bedrock is not flooded. Only run ids and
statuses are printed, never the insight.

Usage (from the repo root):
    python scripts/write_missing_insights.py --dry-run
    python scripts/write_missing_insights.py
"""

import argparse
import json
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

FUNCTION_NAME = "kerjaready-run-guidance-agent"
REGION = "ap-southeast-5"
DATABASE_WAITS = 6
LAMBDA_CONFIG = Config(read_timeout=310, retries={"total_max_attempts": 1})
WITHOUT_INSIGHT = """
SELECT a.application_id
FROM applications a
WHERE NOT EXISTS (
    SELECT 1 FROM agent_runs ar WHERE ar.application_id = a.application_id AND ar.output_type = 'insight'
)
ORDER BY a.application_id
"""


def applications_without_insight(session, environment):
    rds_data = session.client("rds-data")
    for attempt in range(1, DATABASE_WAITS + 1):
        try:
            response = rds_data.execute_statement(
                resourceArn=environment["CLUSTER_ARN"],
                secretArn=environment["SECRET_ARN"],
                database=environment["DATABASE_NAME"],
                sql=WITHOUT_INSIGHT,
                formatRecordsAs="JSON",
            )
            return [row["application_id"] for row in json.loads(response.get("formattedRecords") or "[]")]
        except ClientError as error:
            if error.response["Error"]["Code"] != "DatabaseResumingException" or attempt == DATABASE_WAITS:
                raise
            print("Aurora is starting, waiting 10 s")
            time.sleep(10)


def main():
    parser = argparse.ArgumentParser(description="Write the insight for applications that have none.")
    parser.add_argument("--profile", default="kerjaready")
    parser.add_argument("--dry-run", action="store_true", help="List the applications without writing anything")
    args = parser.parse_args()

    session = boto3.Session(profile_name=args.profile, region_name=REGION)
    lambda_client = session.client("lambda", config=LAMBDA_CONFIG)
    environment = lambda_client.get_function_configuration(FunctionName=FUNCTION_NAME)["Environment"]["Variables"]

    application_ids = applications_without_insight(session, environment)
    print(f"{len(application_ids)} applications without an insight")
    if args.dry_run:
        for application_id in application_ids:
            print(f"application {application_id}")
        return

    failed = 0
    for application_id in application_ids:
        response = lambda_client.invoke(
            FunctionName=FUNCTION_NAME,
            Payload=json.dumps({"application_id": application_id, "output_type": "insight"}),
        )
        result = json.loads(response["Payload"].read() or b"null")
        result = result if isinstance(result, dict) else {}
        if response.get("FunctionError") or result.get("status") != "done":
            failed += 1
            print(f"application {application_id}: failed, run {result.get('run_id')}, "
                  f"{result.get('errorType') or result.get('error')}")
        else:
            print(f"application {application_id}: run {result['run_id']} done")
    print(f"Finished: {len(application_ids) - failed} written, {failed} failed")


if __name__ == "__main__":
    main()
