# AWS Generative AI Examples

Learn how to use AI models on AWS with five small Python examples. Start by sending a prompt, then try answering a question about a PDF or generating an image. The local tests run without an AWS account.

[Start locally](#start-locally) · [Try it on AWS](#try-it-on-aws) · [Latest release](https://github.com/MusabZafar/AWS-Bedrock/releases/latest)

## Pick an example

| I want to… | Start here |
| --- | --- |
| Send a prompt and get a text response | [Generate text with Amazon Bedrock](#1-generate-text) |
| Ask a question about a document and see the matching pages | [Try the sample PDF](#2-ask-a-question-about-a-pdf) |
| Turn a description into a PNG | [Generate an image](#3-generate-an-image) |
| Generate a blog draft in Lambda and save it to S3 | [Set up the blog workflow](docs/aws-setup.md#run-the-blog-lambda) |
| Call a model I already host on SageMaker AI | [Use an existing endpoint](docs/aws-setup.md#call-a-sagemaker-ai-endpoint) |

## Start locally

You need Git and Python 3.10 or newer. Clone the repository and open it in your terminal.

```text
git clone https://github.com/MusabZafar/AWS-Bedrock.git
cd AWS-Bedrock
python -m venv .venv
```

Activate the virtual environment for your shell.

| Shell | Command |
| --- | --- |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| macOS or Linux | `source .venv/bin/activate` |

Install the project and try the command line help or run the tests.

```text
python -m pip install -e ".[dev]"
bedrock-demo --help
python -m pytest
```

The tests use simulated AWS services, so they need no credentials and make no paid requests.

## Try it on AWS

Sign in with an AWS profile or role that can invoke Amazon Bedrock models. The examples below use Amazon Nova 2 Lite for text and Titan Text Embeddings V2 to search PDFs. See the [AWS setup guide](docs/aws-setup.md) for model IDs, permissions, and region choices. Live model calls can incur charges.

### 1. Generate text

Set the region and text model in the same terminal you used for setup.

**Windows PowerShell**

```powershell
$env:AWS_REGION = 'us-east-1'
$env:BEDROCK_TEXT_MODEL_ID = 'us.amazon.nova-2-lite-v1:0'
```

**macOS or Linux**

```bash
export AWS_REGION=us-east-1
export BEDROCK_TEXT_MODEL_ID=us.amazon.nova-2-lite-v1:0
```

Send your first prompt.

```text
bedrock-demo chat "Explain cloud computing in two sentences."
```

### 2. Ask a question about a PDF

Keep the same terminal settings. Index the [sample PDF](examples/sample-pdfs/project-notes.pdf), then ask a question.

```text
bedrock-demo index examples/sample-pdfs
bedrock-demo ask "How often is the Meadow project reviewed?"
```

The sample is a four-page brief for a fictional project. The command shows the pages it retrieved so you can check each answer.

| Try asking | Expected answer |
| --- | --- |
| How often is the Meadow project reviewed? | Every seven days (page 1) |
| Who approves changes to the pilot scope? | Jordan Lee (page 2) |
| When does the pilot open? | 3 February 2027 (page 3) |
| What must pass before the pilot expands? | Access and content checks (page 4) |

To try your own documents or open the browser interface, see [PDF setup](docs/aws-setup.md#use-your-own-pdfs).

### 3. Generate an image

```text
bedrock-demo image "A sunrise over a quiet beach" output/beach.png
```

This creates a PNG with Stable Image Ultra in `us-west-2`. Use a new output filename for each run.

## Contribute

Found a confusing step or have an example to share? [Open an issue](https://github.com/MusabZafar/AWS-Bedrock/issues) or read the [contribution guide](CONTRIBUTING.md). See the [release notes](RELEASE_NOTES.md) for changes.

An independent learning project, released under the [MIT license](LICENSE).
