import json
import boto3
import os

s3 = boto3.client("s3")
BUCKET = os.environ.get("BUCKET_NAME", "")

def lambda_handler(event, context):
    for record in event["Records"]:
        body = json.loads(record["body"])
        msg = json.loads(body["Message"])
        s3_event = msg["Records"][0]

        event_name = s3_event["eventName"]
        key = s3_event["s3"]["object"]["key"]
        size = s3_event["s3"]["object"].get("size", 0)

        if "ObjectRemoved" in event_name:
        
            size_delta = -size  
        else:
            size_delta = size

        print(json.dumps({
            "object_name": key,
            "size_delta": size_delta,
            "event": event_name
        }))