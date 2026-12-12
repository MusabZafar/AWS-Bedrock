# AWS setup guide

This guide covers the settings for live calls. To install the project or run its tests without AWS, start with the [README](../README.md#start-locally).

## Bedrock models and permissions

Authenticate with your usual AWS profile, SSO session, or IAM role. Give that identity `bedrock:InvokeModel` for each model it uses. If you use a cross-region inference profile, your permissions may also need to cover the underlying model in each destination region.

| What it does | Model ID or profile | Region in the example |
| --- | --- | --- |
| Generates text, PDF answers, and blog drafts | [Amazon Nova 2 Lite](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-lite.html) · `us.amazon.nova-2-lite-v1:0` | `us-east-1` |
| Turns PDF passages and questions into vectors so they can be compared | [Titan Text Embeddings V2](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-titan-text-embeddings-v2.html) · `amazon.titan-embed-text-v2:0` | `us-east-1` |
| Turns a text prompt into an image | [Stable Image Ultra 1.0](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-stability-ai-stable-image-ultra-1-0.html) · `stability.stable-image-ultra-v1:1` | `us-west-2` |

Set shell variables using the names in [.env.example](../.env.example). The project reads your shell environment and AWS profile. Copying the example file alone does not apply the settings. For a different text model, set `BEDROCK_TEXT_MODEL_ID` to a Converse model or inference profile available in your region.

The image command uses `us-west-2` by default even when the rest of the examples use `us-east-1`. If you used release 0.1.0, update your IAM permissions for the Ultra model ID. To use a model with the same [Stable Image request format](https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-diffusion-stable-ultra-text-image-request-response.html), set `BEDROCK_IMAGE_MODEL_ID` or pass `--image-model` after `image`. To choose the AWS region, place `--region` before `image`.

## Use your own PDFs

Put text based PDFs in a `data` folder at the repository root. Run `bedrock-demo index data` and then `bedrock-demo ask "Your question"`. The project extracts text from each page, embeds short passages, and sends relevant passages to the text model to help answer your question.

- Run the index command again when the PDFs or the embedding model change.
- Keep `indexes/pdfs.json` private. It contains extracted text as well as vectors.
- Scanned PDFs need a text layer before indexing. Use optical character recognition (OCR) first.

For the local browser interface, keep your PDFs in `data`, then run:

```text
python -m pip install -e ".[ui]"
python -m streamlit run src/cloud_ai_examples/streamlit_app.py
```

Select **Index PDFs**, enter a question, then select **Ask**.

## Run the blog Lambda

The function generates a draft from a topic and saves it to an S3 bucket you already have.

1. Download the Lambda ZIP from the [latest release](https://github.com/MusabZafar/AWS-Bedrock/releases/latest).
2. Create a Python 3.12 Lambda in a region where your text model is available. Upload the ZIP and set the handler to `cloud_ai_examples.blog.lambda_handler`.
3. Set `BEDROCK_TEXT_MODEL_ID` and `BLOG_BUCKET` in the function's environment. Set a timeout that gives Bedrock time to respond.
4. Give the function's role `bedrock:InvokeModel` for the text model and `s3:PutObject` for the bucket's `blog-output/*` prefix.
5. In the Lambda console, test with [examples/blog-event.json](../examples/blog-event.json). A successful response includes the S3 bucket and object key. Invalid input returns `400`. Model or storage failures return `502`.

To build a ZIP from your current Git commit, create the `dist` folder and run:

```text
git archive --format=zip --output=dist/blog-lambda.zip HEAD:src
```

## Call a SageMaker AI endpoint

This example assumes you already have an endpoint and permission to use `sagemaker:InvokeEndpoint`. For a new deployment, [SageMaker JumpStart](https://docs.aws.amazon.com/sagemaker/latest/dg/jumpstart-foundation-models-latest.html) lists Qwen3.5-2B as `huggingface-vlm-qwen3-5-2b`.

Replace `YOUR_ENDPOINT` with the SageMaker endpoint name. Set `--region` to the region where it is deployed.

```text
python examples/sagemaker_endpoint.py YOUR_ENDPOINT "Explain vector search" --region us-east-1 --format chat
```

Use `--format chat` when the endpoint's example request has a `messages` field. Use `--format text` when it has an `inputs` field. A running endpoint can incur charges until it is deleted.
