import boto3
import os

s3 = boto3.client("s3")
bucket = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):
    objs = s3.list_objects_v2(Bucket=bucket).get("Contents", [])

    if not objs:
        return

    largest = max(objs, key=lambda x: x["Size"])
    s3.delete_object(Bucket=bucket, Key=largest["Key"])