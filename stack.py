from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_s3 as s3,
    aws_lambda as _lambda,
    aws_sns as sns,
    aws_sns_subscriptions as subs,
    aws_sqs as sqs,
    aws_s3_notifications as s3n,
    aws_lambda_event_sources as lambda_event_sources,
    aws_dynamodb as dynamodb,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_logs as logs,
    aws_apigateway as apigw,
    aws_iam as iam
)
from constructs import Construct


class Assignment4Stack(Stack):

    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)

        bucket = s3.Bucket(
            self, "TestBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        table = dynamodb.Table(
            self, "SizeHistory",
            partition_key=dynamodb.Attribute(
                name="bucket_name",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.NUMBER
            ),
            removal_policy=RemovalPolicy.DESTROY
        )

       
        topic = sns.Topic(self, "Topic")

        size_queue = sqs.Queue(self, "SizeQueue")
        log_queue = sqs.Queue(self, "LogQueue")

        topic.add_subscription(subs.SqsSubscription(size_queue))
        topic.add_subscription(subs.SqsSubscription(log_queue))

        bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.SnsDestination(topic)
        )

        bucket.add_event_notification(
            s3.EventType.OBJECT_REMOVED,
            s3n.SnsDestination(topic)
        )

       
        size_lambda = _lambda.Function(
            self, "SizeLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="size_lambda.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": bucket.bucket_name
            }
        )

        size_lambda.add_event_source(
            lambda_event_sources.SqsEventSource(size_queue)
        )

        bucket.grant_read(size_lambda)
        table.grant_write_data(size_lambda)

        
        size_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["cloudwatch:PutMetricData"],
                resources=["*"]
            )
        )

        
        logging_lambda = _lambda.Function(
            self, "LoggingLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="logging_lambda.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            environment={
                "BUCKET_NAME": bucket.bucket_name 
            }
        )

        logging_lambda.add_event_source(
            lambda_event_sources.SqsEventSource(log_queue)
        )

        metric_filter = logs.MetricFilter(
            self, "MetricFilter",
            log_group=logging_lambda.log_group,
            metric_namespace="Assignment4App",
            metric_name="SizeDelta",
            filter_pattern=logs.FilterPattern.exists("$.size_delta"),
            metric_value="$.size_delta"
        )

        cleaner_lambda = _lambda.Function(
            self, "CleanerLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="cleaner_lambda.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            environment={"BUCKET_NAME": bucket.bucket_name}
        )

        bucket.grant_read_write(cleaner_lambda)

        metric = cloudwatch.Metric(
            namespace="Assignment4App",
            metric_name="TotalObjectSize",
            period=Duration.seconds(60), 
        )

        alarm = cloudwatch.Alarm(
            self, "Alarm",
            metric=metric,
            threshold=20,
            evaluation_periods=1,
            datapoints_to_alarm=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING
        )

        alarm.add_alarm_action(
            cw_actions.LambdaAction(cleaner_lambda)
        )

        matplotlib_layer = _lambda.LayerVersion.from_layer_version_arn(
            self, "MatplotlibLayer",
            layer_version_arn="arn:aws:lambda:us-east-1:268539558573:layer:matplotlib-numpy-layer:4"
        )

        plotting_lambda = _lambda.Function(
            self, "PlottingLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="plotting_lambda.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            timeout=Duration.seconds(30),
            layers=[matplotlib_layer],  
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": bucket.bucket_name
            }
        )

        table.grant_read_data(plotting_lambda)
        bucket.grant_put(plotting_lambda)

       
        bucket.grant_read(plotting_lambda)  

        api = apigw.LambdaRestApi(self, "PlotAPI", handler=plotting_lambda)

      
        driver_lambda = _lambda.Function(
            self, "DriverLambda",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="driver_lambda.lambda_handler",
            code=_lambda.Code.from_asset("lambda"),
            timeout=Duration.seconds(540),
            environment={
                "BUCKET_NAME": bucket.bucket_name,
                "PLOTTING_API": api.url
            }
        )

        bucket.grant_write(driver_lambda)