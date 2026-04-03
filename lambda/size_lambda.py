import boto3
import os
import time

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
cloudwatch = boto3.client("cloudwatch")

TABLE = os.environ["TABLE_NAME"]
BUCKET = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):
    table = dynamodb.Table(TABLE)

    total = 0
    response = s3.list_objects_v2(Bucket=BUCKET)

    if "Contents" in response:
        for obj in response["Contents"]:
            if obj["Key"] != "plot.png":
                total += obj["Size"]

    
    table.put_item(
        Item={
            "bucket_name": BUCKET,
            "timestamp": int(time.time()),
            "total_size": total
        }
    )

    
    cloudwatch.put_metric_data(
        Namespace="Assignment4App",
        MetricData=[{
            "MetricName": "TotalObjectSize",
            "Value": total,
            "Unit": "Bytes"
        }]
    )