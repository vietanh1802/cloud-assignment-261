"""CDK app cho phần demo của Khoa: stack SeminarKhoaAlarms.

S07: Lambda mẫu, log group giữ 7 ngày, dashboard.
S23: alarm theo tỉ lệ lỗi + SNS gửi email cho cả ALARM và OK.

Email không nằm trong Git, truyền lúc deploy:
    cdk deploy -c alarmEmail=you@example.com
(hoặc đặt biến môi trường ALARM_EMAIL).
"""

import os
from pathlib import Path

from aws_cdk import App, CfnOutput, Duration, Environment, RemovalPolicy, Stack, Tags
from aws_cdk import aws_cloudwatch as cw
from aws_cdk import aws_cloudwatch_actions as cw_actions
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subs

FUNCTION_NAME = "seminar-khoa-demo"
APP_DIR = Path(__file__).resolve().parent.parent / "app"

# SLO minh họa: >= 99% request thành công trong 5 phút (xem slo.md).
# Alarm dùng chu kỳ 1 phút để phát hiện nhanh, ngưỡng = phần ngân sách lỗi 1%.
ALARM_PERIOD = Duration.minutes(1)
ERROR_RATE_THRESHOLD_PCT = 1


class SeminarKhoaAlarmsStack(Stack):
    def __init__(self, scope, construct_id, *, alarm_email=None, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        log_group = logs.LogGroup(
            self,
            "DemoLogGroup",
            log_group_name=f"/aws/lambda/{FUNCTION_NAME}",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        fn = lambda_.Function(
            self,
            "DemoFunction",
            function_name=FUNCTION_NAME,
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.handler",
            code=lambda_.Code.from_asset(str(APP_DIR)),
            timeout=Duration.seconds(10),
            memory_size=128,
            tracing=lambda_.Tracing.ACTIVE,
            log_group=log_group,
            environment={"ERROR_RATE": "0", "LATENCY_MS": "0"},
        )

        invocations = fn.metric_invocations(statistic="Sum", period=ALARM_PERIOD)
        errors = fn.metric_errors(statistic="Sum", period=ALARM_PERIOD)
        error_rate = cw.MathExpression(
            expression="100 * errors / invocations",
            using_metrics={"errors": errors, "invocations": invocations},
            label="Error rate (%)",
            period=ALARM_PERIOD,
        )

        # --- S23: SNS + alarm ---
        topic = sns.Topic(self, "AlarmTopic", display_name="Seminar Khoa alarms")
        if alarm_email:
            topic.add_subscription(subs.EmailSubscription(alarm_email))

        alarm = cw.Alarm(
            self,
            "ErrorRateAlarm",
            alarm_name=f"{FUNCTION_NAME}-error-rate",
            alarm_description=(
                f"Error rate > {ERROR_RATE_THRESHOLD_PCT}% trong 1 phút. "
                "SLO: >= 99% request thành công trong 5 phút (xem slo.md)."
            ),
            metric=error_rate,
            threshold=ERROR_RATE_THRESHOLD_PCT,
            comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
            evaluation_periods=1,
            datapoints_to_alarm=1,
            treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
        )
        alarm.add_alarm_action(cw_actions.SnsAction(topic))
        alarm.add_ok_action(cw_actions.SnsAction(topic))

        # --- S07: dashboard ---
        dashboard = cw.Dashboard(self, "Dashboard", dashboard_name="SeminarKhoa")
        dashboard.add_widgets(
            cw.GraphWidget(title="Invocations", left=[invocations], width=12),
            cw.GraphWidget(
                title="Errors / error rate",
                left=[errors],
                right=[error_rate],
                right_annotations=[
                    cw.HorizontalAnnotation(
                        value=ERROR_RATE_THRESHOLD_PCT, label="Ngưỡng alarm"
                    )
                ],
                width=12,
            ),
        )
        dashboard.add_widgets(
            cw.GraphWidget(
                title="Duration p50 / p95 / p99 (ms)",
                left=[
                    fn.metric_duration(statistic=p, period=ALARM_PERIOD, label=p)
                    for p in ("p50", "p95", "p99")
                ],
                width=12,
            ),
            cw.GraphWidget(
                title="Throttles / ConcurrentExecutions",
                left=[fn.metric_throttles(statistic="Sum", period=ALARM_PERIOD)],
                right=[
                    fn.metric(
                        "ConcurrentExecutions", statistic="Maximum", period=ALARM_PERIOD
                    )
                ],
                width=12,
            ),
        )
        dashboard.add_widgets(
            cw.AlarmWidget(title="Alarm: error rate", alarm=alarm, width=12),
            cw.AlarmStatusWidget(title="Trạng thái alarm", alarms=[alarm], width=12),
        )

        CfnOutput(self, "FunctionName", value=fn.function_name)
        CfnOutput(self, "LogGroupName", value=log_group.log_group_name)
        CfnOutput(self, "DashboardName", value=dashboard.dashboard_name)
        CfnOutput(self, "AlarmName", value=alarm.alarm_name)
        CfnOutput(self, "TopicArn", value=topic.topic_arn)


app = App()
SeminarKhoaAlarmsStack(
    app,
    "SeminarKhoaAlarms",
    alarm_email=app.node.try_get_context("alarmEmail") or os.environ.get("ALARM_EMAIL"),
    env=Environment(account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region="us-east-1"),
)
Tags.of(app).add("Project", "cloud-261-seminar")
Tags.of(app).add("Owner", "khoa")
app.synth()
