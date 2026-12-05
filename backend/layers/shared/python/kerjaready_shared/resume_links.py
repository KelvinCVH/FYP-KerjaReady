import os

import boto3
from botocore.config import Config

_s3 = None


def _client():
    """Regional endpoint, so the link points at the bucket's own region."""
    global _s3
    if _s3 is None:
        region = os.environ["AWS_REGION"]
        _s3 = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=f"https://s3.{region}.amazonaws.com",
            config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
        )
    return _s3


def view_url(s3_key, expires_in):
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": os.environ["RESUME_BUCKET_NAME"], "Key": s3_key},
        ExpiresIn=expires_in,
    )
