import base64
import io
import json
import runpy
import sys
from pathlib import Path

import boto3
import pytest
from botocore.exceptions import ClientError

from cloud_ai_examples import cli
from cloud_ai_examples.bedrock import embed_text, generate_image, generate_text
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
    topics = ("review", "scope", "milestones", "risks")

    class TopicBedrock(FakeBedrock):
        def invoke_model(self, **kwargs):
            text = json.loads(kwargs["body"])["inputText"].lower()
            if "overview and review schedule" in text:
                topic = "review"
            elif "team and responsibilities" in text:
                topic = "scope"
            elif "pilot milestones" in text:
                topic = "milestones"
            elif "risks and launch decision" in text:
                topic = "risks"
            else:
                topic = "scope" if "scope" in text else "review"
            embedding = [float(candidate == topic) for candidate in topics]
            return {"body": io.BytesIO(json.dumps({"embedding": embedding}).encode())}

    client = TopicBedrock()
    assert build_index(client, pdf_dir, index_path, "embed") == 4
    records = load_index(index_path, "embed")
    for question, page, evidence in (
        ("How often is Meadow reviewed?", 1, "seven-day review cycle"),
        ("Who approves changes to the pilot scope?", 2, "Jordan Lee"),
    ):
        _, sources = answer_question(client, records, question, "text", "embed", top_k=1)
        assert sources == [f"project-notes.pdf page {page}"]
        assert evidence in client.prompt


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
            assert kwargs["modelId"] == "stability.stable-image-ultra-v1:1"
            assert json.loads(kwargs["body"]) == {"prompt": "A mountain", "output_format": "png"}
            return {
                "body": io.BytesIO(b'{"finish_reasons": ["Filter reason: prompt"], "images": []}')
            }

    with pytest.raises(RuntimeError, match="usable image"):
        generate_image(ImageBedrock(), "A mountain")


def test_image_cli_uses_ultra_region_even_with_text_region(monkeypatch, tmp_path):
    png_signature = b"\x89PNG\r\n\x1a\n"
    output = tmp_path / "image.png"

    class ImageBedrock:
        def invoke_model(self, **kwargs):
            assert kwargs["modelId"] == "stability.stable-image-ultra-v1:1"
            images = [base64.b64encode(png_signature).decode("ascii")]
            return {"body": io.BytesIO(json.dumps({"images": images}).encode())}

    def image_client(region):
        assert region == "us-west-2"
        return ImageBedrock()

    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.delenv("BEDROCK_IMAGE_MODEL_ID", raising=False)
    monkeypatch.setattr(cli, "runtime_client", image_client)
    monkeypatch.setattr(sys, "argv", ["bedrock-demo", "image", "A mountain", str(output)])
    cli.main()
    assert output.read_bytes() == png_signature


@pytest.mark.parametrize("request_format", ["text", "chat"])
def test_sagemaker_cli_uses_endpoint_request_format(monkeypatch, request_format):
    script = Path(__file__).resolve().parents[1] / "examples" / "sagemaker_endpoint.py"
    args = [str(script), "example-endpoint", "What is vector search?"]
    if request_format == "chat":
        args.extend(["--format", "chat"])
    monkeypatch.setattr(sys, "argv", args)

    class FakeSageMaker:
        def invoke_endpoint(self, **kwargs):
            assert kwargs["EndpointName"] == "example-endpoint"
            request = json.loads(kwargs["Body"])
            if request_format == "chat":
                assert request["messages"] == [{"role": "user", "content": args[2]}]
                assert request["stream"] is False
            else:
                assert request["inputs"] == args[2]
            return {"Body": io.BytesIO(b"{}")}

    monkeypatch.setattr(boto3, "client", lambda *_args, **_kwargs: FakeSageMaker())
    runpy.run_path(str(script), run_name="__main__")
