"""Invoke an existing SageMaker Hugging Face text-generation endpoint.

Deployment is deliberately separate because an always-on endpoint incurs charges.
"""

import argparse
import json

import boto3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint", help="Name of an existing SageMaker endpoint")
    parser.add_argument("prompt")
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args()
    client = boto3.client("sagemaker-runtime", region_name=args.region)
    response = client.invoke_endpoint(
        EndpointName=args.endpoint,
        ContentType="application/json",
        Body=json.dumps({"inputs": args.prompt, "parameters": {"max_new_tokens": 128}}),
    )
    print(json.loads(response["Body"].read()))


if __name__ == "__main__":
    main()
