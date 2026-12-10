"""CloudWatch dashboard: Lambda concurrency, queue length, DynamoDB throttles, and errors."""

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_cloudwatch as cw

NAME = "project-261"  # services/stage3/admin_monitor.py builds the dashboard link using this name
MINUTE = Duration.minutes(1)


class DashboardStack(Stack):
    def __init__(self, scope, construct_id, *, stages, functions, api, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        hot = ["stage1-register", "stage2-register", "stage3-receiver", "stage3-test-register", "stage3-worker", "lab-student"]
        stage3 = stages[-1]

        def graph(title, metrics):
            return cw.GraphWidget(title=title, left=metrics, width=12, height=6, period=MINUTE)

        concurrency = [functions[f].metric("ConcurrentExecutions", statistic="Maximum", label=f) for f in hot]
        concurrency.append(cw.Metric(namespace="AWS/Lambda", metric_name="ConcurrentExecutions",
                                     statistic="Maximum", label="whole account"))
        queue = [stage3.queue.metric_approximate_number_of_messages_visible(label="waiting", statistic="Maximum"),
                 stage3.queue.metric_approximate_number_of_messages_not_visible(label="in flight", statistic="Maximum"),
                 stage3.dlq.metric_approximate_number_of_messages_visible(label="DLQ", statistic="Maximum")]
        throttle = []  # throttled read + write events per table (metric IDs in a widget must be unique)
        for i, s in enumerate(stages, 1):
            for name, t in s.tables.items():
                k = f"{i}{name[0].lower()}"
                throttle.append(cw.MathExpression(
                    expression=f"r{k} + w{k}", label=f"Stage {i} {name}", period=MINUTE, using_metrics={
                        f"r{k}": t.metric("ReadThrottleEvents", statistic="Sum"),
                        f"w{k}": t.metric("WriteThrottleEvents", statistic="Sum")}))
        errors = [functions[f].metric_errors(label=f) for f in hot]
        errors.append(api.metric_server_error(label="API 5xx"))

        cw.Dashboard(self, "Dashboard", dashboard_name=NAME, widgets=[
            [graph("Lambda concurrency", concurrency), graph("Stage 3 queue length", queue)],
            [graph("DynamoDB throttle", throttle), graph("Errors", errors)]])
        CfnOutput(self, "DashboardUrl", value=f"https://{self.region}.console.aws.amazon.com/cloudwatch/home"
                                              f"?region={self.region}#dashboards/dashboard/{NAME}")
