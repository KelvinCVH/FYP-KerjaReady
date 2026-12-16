import json
import os
import time
import boto3
from botocore.exceptions import ClientError

# Keep Aurora resume retries under API Gateway's 30-second timeout.
ATTEMPTS = 5
WAIT_SECONDS = 4

_rds_data = None

class DatabaseStarting(Exception):
    pass

def _client():
    global _rds_data
    if _rds_data is None:
        _rds_data = boto3.client("rds-data")
    return _rds_data

def run_query(sql, parameters=None):
    for attempt in range (1, ATTEMPTS+1):
        try:
            response = _client().execute_statement(
                resourceArn=os.environ["CLUSTER_ARN"],
                secretArn=os.environ["SECRET_ARN"],
                database=os.environ["DATABASE_NAME"],
                sql=sql,
                parameters=parameters or [],
                formatRecordsAs="JSON",
            )
            return json.loads(response.get("formattedRecords") or "[]")

        except ClientError as error:
            if error.response["Error"]["Code"] != "DatabaseResumingException":
                raise
            if attempt == ATTEMPTS:
                raise DatabaseStarting() from error
            time.sleep(WAIT_SECONDS)
