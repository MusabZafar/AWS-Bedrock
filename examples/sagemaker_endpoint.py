"""Invoke an existing SageMaker model endpoint for text generation.

Deployment is deliberately separate because an always-on endpoint incurs charges.
"""

import argparse
import json
from contextlib import closing

import boto3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint", help="Name of an existing SageMaker endpoint")
    parser.add_argument("prompt")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument(
        "--format",
        choices=("text", "chat"),
        default="text",
        help="Use chat for a vLLM chat endpoint or text for a Hugging Face inputs endpoint",
    )
    args = parser.parse_args()
    if args.format == "chat":
        payload = {
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": 512,
            "stream": False,
        }
    else:
        payload = {"inputs": args.prompt, "parameters": {"max_new_tokens": 128}}
    client = boto3.client("sagemaker-runtime", region_name=args.region)
    response = client.invoke_endpoint(
        EndpointName=args.endpoint,
        ContentType="application/json",
        Accept="application/json",
        Body=json.dumps(payload).encode("utf-8"),
    )
    with closing(response["Body"]) as body:
        print(json.dumps(json.load(body), indent=2))


if __name__ == "__main__":
    main()
