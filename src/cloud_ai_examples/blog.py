"""Bedrock blog generation and an API Gateway compatible Lambda handler."""

import json
import os
from datetime import datetime, timezone
from uuid import uuid4

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from .bedrock import generate_text, runtime_client


def create_blog(client, model_id: str, topic: str) -> str:
    prompt = f"Write an accurate, approachable blog post of about 200 words about: {topic}"
    return generate_text(client, model_id, prompt)


def lambda_handler(event, context, *, bedrock_client=None, s3_client=None):
    """Save a generated post to S3; clients can be injected for local tests."""
    try:
        if not isinstance(event, dict):
            raise TypeError("Expected a JSON object")
        body = event.get("body", event)
        request = json.loads(body) if isinstance(body, str) else body
        if not isinstance(request, dict):
            raise TypeError("Expected a JSON object")
        topic = request.get("blog_topic")
        if not isinstance(topic, str):
            raise TypeError("blog_topic must be a string")
        topic = topic.strip()
        if not 1 <= len(topic) <= 200:
            raise ValueError("blog_topic must contain 1 to 200 characters")
    except (TypeError, ValueError) as exc:
        return {"statusCode": 400, "body": json.dumps({"error": str(exc)})}

    model_id = os.getenv("BEDROCK_TEXT_MODEL_ID", "").strip()
    bucket = os.getenv("BLOG_BUCKET", "").strip()
    if not model_id or not bucket:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Server configuration is incomplete"}),
        }
    try:
        blog = create_blog(bedrock_client or runtime_client(), model_id, topic)
        key = f"blog-output/{datetime.now(timezone.utc):%Y/%m/%d}/{uuid4().hex}.txt"
        (s3_client or boto3.client("s3")).put_object(
            Bucket=bucket,
            Key=key,
            Body=blog.encode("utf-8"),
            ContentType="text/plain; charset=utf-8",
        )
    except (BotoCoreError, ClientError, RuntimeError, KeyError):
        return {"statusCode": 502, "body": json.dumps({"error": "Generation or storage failed"})}
    return {"statusCode": 200, "body": json.dumps({"bucket": bucket, "key": key})}
