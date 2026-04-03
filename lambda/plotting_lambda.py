import boto3
import os
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
s3 = boto3.client("s3")
bucket = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):
    items = table.scan().get("Items", [])
    if not items:
        return {"statusCode": 200, "body": "No data yet"}

    items.sort(key=lambda x: int(x["timestamp"]))

    t = [int(i["timestamp"]) for i in items]
    s = [int(i["total_size"]) for i in items]

    start = t[0]
    t = [x - start for x in t]

    plt.figure()
    plt.plot(t, s, marker='o')
    plt.xlabel("Time (sec)")
    plt.ylabel("Total Size (bytes)")
    plt.title("S3 Bucket Size Over Time")

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    plt.close() 

    s3.put_object(
        Bucket=bucket,
        Key="plot.png",
        Body=buf.read(),
        ContentType="image/png"
    )

   
    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": "plot.png"},
        ExpiresIn=3600
    )

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": f'{{"plot_url": "{url}"}}'
    }