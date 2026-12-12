# 0.1.0 — initial consolidated release

- Reorganized the scattered examples into one installable Python project.
- Added a shared Bedrock Converse adapter and configurable model IDs.
- Added local PDF question answering with source and page references.
- Added a sample PDF and a Stable Image Core command for PNG generation.
- Rebuilt the blog Lambda with input validation and S3 error reporting.
- Added an invocation example for an existing SageMaker endpoint.
- Added mocked tests, setup instructions, contribution guidance, and an MIT license.

Verified locally with fake AWS clients. Live inference, S3 writes, and SageMaker endpoint behavior depend on your AWS account and region.
