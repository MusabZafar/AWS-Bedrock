# 0.1.1 — model refresh

- Switched the image example to Stable Image Ultra 1.0. The image command defaults to `us-west-2` and accepts an override for compatible models.
- Verified the documented Nova 2 Lite profile and Titan Text Embeddings V2 model against the Bedrock catalog. Existing PDF indexes use the same embedding model.
- Added SageMaker chat requests and documented Qwen3.5-2B as a JumpStart deployment option. Existing Hugging Face `inputs` endpoints still work with `--format text`.

Requests were checked locally with test doubles. The cloud examples require account and region access to their models.

## 0.1.0 — initial consolidated release

- Reorganized the scattered examples into one installable Python project.
- Added a shared Bedrock Converse adapter and configurable model IDs.
- Added local PDF question answering with source and page references.
- Added a sample PDF and a Stable Image Core command for PNG generation.
- Rebuilt the blog Lambda with input validation and S3 error reporting.
- Added an invocation example for an existing SageMaker endpoint.
- Added mocked tests, setup instructions, contribution guidance, and an MIT license.

Verified locally with fake AWS clients. Live inference, S3 writes, and SageMaker endpoint behavior depend on your AWS account and region.
