import json
import boto3
import os
from dotenv import load_dotenv

load_dotenv()
client = boto3.client("bedrock-agentcore")
runtime_arn = os.getenv("AGENTCORE_RUNTIME_ARN")
session_id = ""

print(f"Ready to invoke agent. Enter your question. Type 'exit' to exit.")

while True:
    prompt = input("Your Question: ")
    if prompt == "exit":
        break
    if not prompt:
        continue

    payload = json.dumps({"prompt": prompt})
    params = {
        "agentRuntimeArn": runtime_arn,
        "payload": payload,
        "contentType": "application/json"
    }
    if session_id:
        params["runtimeSessionId"] = session_id

    print(f"> invoking...")
    try:
        response = client.invoke_agent_runtime(**params)

        body = json.loads(response["response"].read().decode())
        session_id = response.get('runtimeSessionId')
        print(f"Agent Response: {body['response']}")
    except Exception as e:
        print(f"Error: {e}")

