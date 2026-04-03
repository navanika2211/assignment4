import boto3
import os
import time
import urllib3

s3 = boto3.client("s3")
http = urllib3.PoolManager()

BUCKET = os.environ["BUCKET_NAME"]
API = os.environ["PLOTTING_API"]

def lambda_handler(event, context):

   
    s3.put_object(Bucket=BUCKET, Key="assignment1.txt", Body="Empty Assignment 1")

    
    time.sleep(90)

   
    s3.put_object(Bucket=BUCKET, Key="assignment2.txt", Body="Empty Assignment 22222222222")


    time.sleep(180)

   
    s3.put_object(Bucket=BUCKET, Key="assignment3.txt", Body="33")

    
    time.sleep(120)

    http.request("GET", API)

    return {"statusCode": 200}