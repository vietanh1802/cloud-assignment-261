from pathlib import Path

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_cloudwatch as cw
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct


class SeminarNamLogs(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)

        table = ddb.Table(
            self, "Items",
            partition_key=ddb.Attribute(name="itemId", type=ddb.AttributeType.STRING),
            billing_mode=ddb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )

        log_group = logs.LogGroup(
            self, "Logs",
            log_group_name="/aws/lambda/demo",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        otel = lambda_.LayerVersion(
            self, "OtelApi",
            code=lambda_.Code.from_asset("build/layer"),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
        )

        fn = lambda_.Function(
            self, "Demo",
            function_name="demo",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",
            code=lambda_.Code.from_asset("app"),
            layers=[otel],
            timeout=Duration.seconds(10),
            log_group=log_group,
            environment={"TABLE_NAME": table.table_name, "ERROR_RATE": "0", "LATENCY_MS": "0"},
        )
        table.grant_read_write_data(fn)

        for f in sorted(Path("queries").glob("*.txt")):
            logs.CfnQueryDefinition(
                self, f.stem,
                name=f"demo/{f.stem}",
                query_string=f.read_text(encoding="utf-8"),
                log_group_names=[log_group.log_group_name],
            )

        errors = logs.MetricFilter(
            self, "ErrorFilter",
            log_group=log_group,
            filter_pattern=logs.FilterPattern.string_value("$.status", "=", "error"),
            metric_namespace="Demo",
            metric_name="Errors",
            metric_value="1",
        )
        cw.Alarm(
            self, "ErrorAlarm",
            alarm_name="demo-errors",
            metric=errors.metric(statistic="Sum", period=Duration.minutes(1)),
            threshold=1,
            evaluation_periods=1,
            treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
        )

        CfnOutput(self, "FunctionName", value=fn.function_name)
        CfnOutput(self, "LogGroup", value=log_group.log_group_name)
