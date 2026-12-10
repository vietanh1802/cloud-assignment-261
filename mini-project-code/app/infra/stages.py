"""Per-stage stack: dedicated DynamoDB tables and Lambda functions from services/."""

from pathlib import Path

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_lambda_event_sources as sources
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sqs as sqs

from routes import FUNCTIONS

SERVICES = str(Path(__file__).resolve().parents[1] / "services")


class StageStack(Stack):
    def table(self, name, pk, sk=None, provisioned=None, ttl=None):
        # provisioned = (wcu, rcu): fixed capacity without autoscaling, matching benchmark setup.
        return ddb.Table(
            self, name,
            partition_key=ddb.Attribute(name=pk, type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name=sk, type=ddb.AttributeType.STRING) if sk else None,
            billing_mode=ddb.BillingMode.PROVISIONED if provisioned else ddb.BillingMode.PAY_PER_REQUEST,
            write_capacity=provisioned[0] if provisioned else None,
            read_capacity=provisioned[1] if provisioned else None,
            time_to_live_attribute=ttl,
            removal_policy=RemovalPolicy.DESTROY)

    def function(self, name, env, timeout=10, **kwargs):
        fn_name = f"project-{name}"
        log_group = logs.LogGroup(self, f"{name}-logs", log_group_name=f"/aws/lambda/{fn_name}",
                                  retention=logs.RetentionDays.ONE_WEEK, removal_policy=RemovalPolicy.DESTROY)
        fn = lambda_.Function(
            self, name, function_name=fn_name, runtime=lambda_.Runtime.PYTHON_3_12,
            handler=FUNCTIONS[name], memory_size=256, timeout=Duration.seconds(timeout),
            code=lambda_.Code.from_asset(SERVICES, exclude=["__pycache__", "*.pyc"]),
            environment=env, log_group=log_group, **kwargs)
        self.functions[name] = fn
        return fn

    def outputs(self, **values):
        for k, v in values.items():
            CfnOutput(self, k, value=v)
        CfnOutput(self, "FunctionNames", value=",".join(f.function_name for f in self.functions.values()))


class NaiveOrAtomicStack(StageStack):
    """Stage 1 and Stage 2: Lambda writes directly to provisioned tables."""

    def __init__(self, scope, construct_id, *, stage, wcu, rcu, test_key, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.functions = {}
        courses = self.table("Courses", "courseId", provisioned=(wcu, rcu))
        registrations = self.table("Registrations", "studentId", "courseId", provisioned=(wcu, rcu))
        self.tables = {"Courses": courses, "Registrations": registrations}
        env = {"COURSES_TABLE": courses.table_name, "REGISTRATIONS_TABLE": registrations.table_name,
               "TEST_KEY": test_key}

        courses.grant_read_data(self.function(f"{stage}-courses", env))
        register = self.function(f"{stage}-register", env)
        courses.grant_read_write_data(register)
        registrations.grant_read_write_data(register)

        self.outputs(CoursesTable=courses.table_name, RegistrationsTable=registrations.table_name,
                     CapacityMode=f"provisioned ({wcu} WCU / {rcu} RCU)")


class BufferedStack(StageStack):
    """Stage 3: receiver -> SQS -> worker (up to N concurrent) -> transaction. On-demand tables."""

    def __init__(self, scope, construct_id, *, n, test_key, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.functions = {}
        courses = self.table("Courses", "courseId")
        registrations = self.table("Registrations", "studentId", "courseId")
        requests = self.table("Requests", "requestId", ttl="ttl")
        config = self.table("Config", "key")  # key="round": registration round, key="lab-<stage>": simulation results
        self.tables = {"Courses": courses, "Registrations": registrations}
        self.requests, self.config = requests, config

        dlq = sqs.Queue(self, "Dlq", queue_name="project-stage3-dlq", retention_period=Duration.days(4))
        queue = sqs.Queue(
            self, "Queue", queue_name="project-stage3-register",
            visibility_timeout=Duration.seconds(180),  # >= 6 x worker timeout
            dead_letter_queue=sqs.DeadLetterQueue(queue=dlq, max_receive_count=5))
        env = {"COURSES_TABLE": courses.table_name, "REGISTRATIONS_TABLE": registrations.table_name,
               "REQUESTS_TABLE": requests.table_name, "QUEUE_URL": queue.queue_url, "TEST_KEY": test_key,
               "CONFIG_TABLE": config.table_name, "DLQ_URL": dlq.queue_url}
        self.queue, self.dlq = queue, dlq

        courses.grant_read_data(self.function("stage3-courses", env))
        for name in ("stage3-receiver", "stage3-test-register"):  # student route and test route
            receiver = self.function(name, env)
            courses.grant_read_data(receiver)
            requests.grant_read_write_data(receiver)
            queue.grant_send_messages(receiver)
        config.grant_read_data(self.functions["stage3-receiver"])
        config.grant_read_write_data(self.function("stage3-admin-round", env))
        courses.grant_read_write_data(self.function("stage3-admin-courses", env))
        students = self.function("stage3-admin-students", env)
        courses.grant_read_data(students)
        registrations.grant_read_data(students)
        failed = self.function("stage3-admin-failed", env, timeout=30)  # inspect DLQ and redrive to main queue
        dlq.grant_consume_messages(failed)
        queue.grant_send_messages(failed)
        make_failed = self.function("stage3-test-failed", env)
        requests.grant_read_write_data(make_failed)
        dlq.grant_send_messages(make_failed)
        requests.grant_read_data(self.function("stage3-status", env))
        monitor = self.function("stage3-admin-monitor", env)
        for t in (courses, registrations, requests):
            t.grant_read_data(monitor)
        for q in (queue, dlq):
            q.grant(monitor, "sqs:GetQueueAttributes")
        mine = self.function("stage3-my-registrations", env)
        cancel = self.function("stage3-cancel", env)
        for t in (courses, registrations):
            t.grant_read_data(mine)
            t.grant_read_write_data(cancel)
        worker = self.function("stage3-worker", env, timeout=30)
        for t in (courses, registrations, requests):
            t.grant_read_write_data(worker)
        # N: maximum concurrent workers. Batch of 10 messages; only failed items are redelivered.
        worker.add_event_source(sources.SqsEventSource(
            queue, batch_size=10, max_concurrency=n, report_batch_item_failures=True))

        self.outputs(CoursesTable=courses.table_name, RegistrationsTable=registrations.table_name,
                     RequestsTable=requests.table_name, ConfigTable=config.table_name, QueueUrl=queue.queue_url, QueueName=queue.queue_name,
                     DlqName=dlq.queue_name, WorkerConcurrency=str(n))
