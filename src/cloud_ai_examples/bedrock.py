"""Small Bedrock adapter shared by the examples."""

import base64
import json
import os
from contextlib import closing

import boto3
from botocore.config import Config

TITAN_EMBEDDING_MODEL = "amazon.titan-embed-text-v2:0"
DEFAULT_IMAGE_MODEL = "stability.stable-image-ultra-v1:1"
DEFAULT_IMAGE_REGION = "us-west-2"


def runtime_client(region: str | None = None):
    """Use the standard AWS credential chain; no credentials are stored here."""
    session = boto3.Session(region_name=region or os.getenv("AWS_REGION"))
    return session.client(
        "bedrock-runtime",
        region_name=session.region_name or "us-east-1",
        config=Config(read_timeout=120, retries={"mode": "adaptive", "max_attempts": 5}),
    )


def generate_text(client, model_id: str, prompt: str, max_tokens: int = 512) -> str:
    if not model_id.strip() or not prompt.strip():
        raise ValueError("A model ID and nonempty prompt are required")
    response = client.converse(
        modelId=model_id,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": max_tokens, "temperature": 0.5},
    )
    blocks = response["output"]["message"]["content"]
    answer = "\n".join(block["text"] for block in blocks if "text" in block).strip()
    if not answer:
        raise RuntimeError("The model returned no text")
    return answer


def embed_text(client, model_id: str, text: str) -> list[float]:
    if not text.strip():
        raise ValueError("Cannot embed empty text")
    data = invoke_json(client, model_id, {"inputText": text})
    embedding = data.get("embedding")
    if not embedding:
        raise RuntimeError("The embedding model returned an empty vector")
    return embedding


def generate_image(client, prompt: str, *, model_id: str = DEFAULT_IMAGE_MODEL) -> bytes:
    """Return PNG bytes from a model that uses the Stable Image text-to-image API."""
    if not prompt.strip():
        raise ValueError("Enter an image prompt")
    data = invoke_json(client, model_id, {"prompt": prompt, "output_format": "png"})
    images = data.get("images")
    if not images or any(data.get("finish_reasons") or []):
        raise RuntimeError("The image model did not return a usable image")
    image = base64.b64decode(images[0], validate=True)
    if not image.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("The image model did not return PNG data")
    return image


def invoke_json(client, model_id: str, payload: dict) -> dict:
    response = client.invoke_model(
        modelId=model_id,
        body=json.dumps(payload),
        contentType="application/json",
        accept="application/json",
    )
    with closing(response["body"]) as body:
        return json.load(body)
