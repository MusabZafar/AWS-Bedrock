import boto3
import json
from botocore.config import Config
from botocore.exceptions import ClientError

# Configure adaptive retries to handle temporary rate limits
retry_config = Config(
    retries={
        "max_attempts": 10,
        "mode": "adaptive",
    }
)

# Initialize Bedrock Runtime client (ensure region matches your Bedrock access)
bedrock = boto3.client(
    service_name="bedrock-runtime",
    region_name="us-east-1",
    config=retry_config
)

# Use a cross-region inference profile ID ('us.' prefix) for higher token limits
model_id = "us.meta.llama3-3-70b-instruct-v1:0"

# Format prompt using Llama 3 instruct template
prompt = "Explain cloud computing in two short sentences."
formatted_prompt = f"""<|begin_of_text|><|start_header_id|>user<|end_header_id|>
{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""

# Keep max_gen_len reasonable so you don't exceed your per-minute token quota
payload = {
    "prompt": formatted_prompt,
    "max_gen_len": 256,
    "temperature": 0.5,
    "top_p": 0.9,
}

try:
    response = bedrock.invoke_model(
        modelId=model_id,
        body=json.dumps(payload),
        accept="application/json",
        contentType="application/json",
    )

    response_body = json.loads(response["body"].read())
    print(response_body["generation"])

except ClientError as e:
    print(f"AWS Error: {e.response['Error']['Code']} - {e.response['Error']['Message']}")
