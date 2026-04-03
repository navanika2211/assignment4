#!/usr/bin/env python3
import aws_cdk as cdk
from stack import Assignment4Stack

app = cdk.App()

Assignment4Stack(app, "Assignment4Stack")

app.synth()