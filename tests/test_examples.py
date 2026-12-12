import io
import json
from pathlib import Path

import pytest
from botocore.exceptions import ClientError

from cloud_ai_examples.bedrock import (
    STABLE_IMAGE_CORE_MODEL,
    embed_text,
    generate_image,
    generate_text,
)
from cloud_ai_examples.blog import lambda_handler
from cloud_ai_examples.rag import answer_question, build_index, load_index, similarity, split_text


class FakeBedrock:
    def __init__(self):
        self.prompt = ""

    def converse(self, **kwargs):
        self.prompt = kwargs["messages"][0]["content"][0]["text"]
        return {"output": {"message": {"content": [{"text": "Example answer"}]}}}

    def invoke_model(self, **kwargs):
        text = json.loads(kwargs["body"])["inputText"]
        return {"body": io.BytesIO(json.dumps({"embedding": [float(len(text)), 1.0]}).encode())}


class FakeS3:
    def __init__(self):
        self.object = None

    def put_object(self, **kwargs):
        self.object = kwargs


def test_bedrock_adapter():
    client = FakeBedrock()
    assert generate_text(client, "model", "hello") == "Example answer"
    assert embed_text(client, "embed", "hello") == [5.0, 1.0]
    with pytest.raises(ValueError):
        generate_text(client, "", "hello")


def test_retrieval_and_model_mismatch(tmp_path):
    client = FakeBedrock()
    records = [
        {
            "source": "guide.pdf",
            "page": 2,
            "text": "Cloud computing definition",
            "embedding": [4.0, 1.0],
        }
    ]
    answer, sources = answer_question(client, records, "What is cloud?", "model", "embed")
    assert answer == "Example answer"
    assert sources == ["guide.pdf page 2"]
    assert "guide.pdf page 2" in client.prompt
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"embedding_model_id": "embed", "records": records}))
    with pytest.raises(ValueError, match="rebuild"):
        load_index(index, "another-embed")
    assert similarity([1, 0], [0, 1]) == 0
    assert split_text("abcdefgh", 5, 2) == ["abcde", "defgh"]


def test_lambda_success_and_validation(monkeypatch):
    monkeypatch.setenv("BEDROCK_TEXT_MODEL_ID", "model")
    monkeypatch.setenv("BLOG_BUCKET", "test-bucket")
    s3 = FakeS3()
    result = lambda_handler(
        {"body": json.dumps({"blog_topic": "AWS"})},
        None,
        bedrock_client=FakeBedrock(),
        s3_client=s3,
    )
    assert result["statusCode"] == 200
    assert s3.object["Bucket"] == "test-bucket"
    assert s3.object["Body"] == b"Example answer"
    assert lambda_handler({"body": "{}"}, None)["statusCode"] == 400


def test_sample_pdf_indexes_and_retrieves_page(tmp_path):
    pdf_dir = Path(__file__).resolve().parents[1] / "examples" / "sample-pdfs"
    index_path = tmp_path / "index.json"
    client = FakeBedrock()
    assert build_index(client, pdf_dir, index_path, "embed") == 1
    records = load_index(index_path, "embed")
    _, sources = answer_question(client, records, "How often is Meadow reviewed?", "text", "embed")
    assert sources == ["project-notes.pdf page 1"]
    assert "seven-day review cycle" in client.prompt


def test_s3_failure_is_not_reported_as_success(monkeypatch):
    monkeypatch.setenv("BEDROCK_TEXT_MODEL_ID", "model")
    monkeypatch.setenv("BLOG_BUCKET", "test-bucket")

    class DeniedS3:
        def put_object(self, **kwargs):
            raise ClientError({"Error": {"Code": "AccessDenied"}}, "PutObject")

    result = lambda_handler(
        {"blog_topic": "AWS"}, None, bedrock_client=FakeBedrock(), s3_client=DeniedS3()
    )
    assert result["statusCode"] == 502


def test_image_request_and_filtered_response():
    class ImageBedrock:
        def invoke_model(self, **kwargs):
            assert kwargs["modelId"] == STABLE_IMAGE_CORE_MODEL
            assert json.loads(kwargs["body"]) == {"prompt": "A mountain", "output_format": "png"}
            return {
                "body": io.BytesIO(b'{"finish_reasons": ["Filter reason: prompt"], "images": []}')
            }

    with pytest.raises(RuntimeError, match="usable image"):
        generate_image(ImageBedrock(), "A mountain")
