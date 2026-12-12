# AWS Generative AI Examples

Five Python examples for learning Amazon Bedrock and SageMaker AI, from sending a prompt to building a PDF question answering workflow. The Bedrock examples share a small Boto3 adapter, and the test suite runs without AWS credentials.

| Example | What it demonstrates |
| --- | --- |
| `bedrock-demo chat` | Generate text with the Bedrock Converse API |
| `bedrock-demo index` and `bedrock-demo ask` | Embed PDF passages, find similar passages, and show source pages |
| `bedrock-demo image` | Generate a PNG with Stability AI Stable Image Core on Bedrock |
| `cloud_ai_examples.blog.lambda_handler` | Generate a blog draft in Lambda and write it to S3 |
| `examples/sagemaker_endpoint.py` | Send a prompt to an existing SageMaker AI text generation endpoint |

## Start here

From a clone of the repository, create and activate a virtual environment with Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
python -m pytest
```

On macOS and Linux, activate with `source .venv/bin/activate`. The tests use fake AWS clients. They cover PDF extraction and retrieval, Lambda validation and storage errors, and Bedrock response handling without making paid requests.

For live examples, authenticate with your usual AWS profile, SSO session, or IAM role. Set the region and a [Converse compatible model or inference profile](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-supported-models-features.html) that your account can invoke. This example uses the [US Nova 2 Lite inference profile](https://docs.aws.amazon.com/nova/latest/nova2-userguide/using-converse-api.html).

```powershell
$env:AWS_REGION = 'us-east-1'
$env:BEDROCK_TEXT_MODEL_ID = 'us.amazon.nova-2-lite-v1:0'
bedrock-demo chat 'Explain cloud computing in two short sentences.'
```

In Bash, use `export AWS_REGION=us-east-1` and `export BEDROCK_TEXT_MODEL_ID=us.amazon.nova-2-lite-v1:0`. See [.env.example](.env.example) for the full list of settings. The examples read your shell environment and AWS profile configuration.

Grant `bedrock:InvokeModel` for the model or inference profile used by each example. Cross Region profiles may also require access to the underlying model in each destination region. Live inference can incur charges.

## Ask a question about a PDF

```text
bedrock-demo index examples/sample-pdfs
bedrock-demo ask "How often is the Meadow project reviewed?"
```

The sample PDF describes a fictional project with a seven-day review cycle. The CLI displays the retrieved page alongside the model's answer. Indexing uses [Titan Text Embeddings V2](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-titan-text-embeddings-v2.html) by default. The index stores text and embeddings in `indexes/pdfs.json`. Use a private directory for personal documents and rebuild the index when you change the corpus or embedding model. Image-only scans need OCR before they can be indexed.

For a local browser UI, put your PDFs in `data/`, then run:

```text
python -m pip install -e '.[ui]'
python -m streamlit run src/cloud_ai_examples/streamlit_app.py
```

## Generate an image

```text
bedrock-demo --region us-west-2 image "A sunrise over a quiet beach" output/beach.png
```

Choose a new output path and confirm access to [Stable Image Core 1.0](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-stability-ai-stable-image-core-1-0.html) in the selected region.

## Run the blog Lambda

From the repository root, package the `cloud_ai_examples` module for a Python 3.12 Lambda. This handler uses the Boto3 included in the Lambda Python runtime. If you need a pinned SDK version, add it to your deployment package.

```powershell
New-Item -ItemType Directory -Path dist -Force | Out-Null
git archive --format=zip --output=dist/blog-lambda.zip HEAD:src
```

Upload the ZIP, set the handler to `cloud_ai_examples.blog.lambda_handler`, and set `BEDROCK_TEXT_MODEL_ID` plus `BLOG_BUCKET` for an existing bucket. Configure a timeout that allows your model to respond. Grant the role `bedrock:InvokeModel` for the text model and `s3:PutObject` for the bucket's `blog-output/*` prefix. Use [examples/blog-event.json](examples/blog-event.json) in the Lambda console to test. The handler returns the bucket and object key on success, `400` for invalid input, and `502` when generation or storage fails.

## Invoke a SageMaker AI endpoint

```text
python examples/sagemaker_endpoint.py YOUR_ENDPOINT "Explain vector search" --region us-east-1
```

Use an existing endpoint that accepts the Hugging Face text generation payload and grant `sagemaker:InvokeEndpoint` for that endpoint. An endpoint can keep incurring charges until it is deleted.

## Contributing

Run `python -m pytest`, `python -m ruff check .`, and `python -m build` before submitting a change. See [CONTRIBUTING.md](CONTRIBUTING.md) and [RELEASE_NOTES.md](RELEASE_NOTES.md). AWS calls were verified with local test doubles for this release. Live results depend on AWS permissions, region, and model access.

This independent project grew out of hands-on AWS experiments. The release includes a fresh implementation under the [MIT license](LICENSE). Old duplicate exports and deployment notebooks with unclear provenance were excluded. The SageMaker example covers invocation of an existing endpoint.
