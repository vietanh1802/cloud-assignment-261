"""Demo Lab: Lambdas that inspect and reset data across all three stages (each stage's tables remain in its own stack)."""

import json

from aws_cdk import aws_iam as iam
from aws_cdk import custom_resources as cr

from stages import StageStack


class LabStack(StageStack):
    def __init__(self, scope, construct_id, *, stages, test_key, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.functions = {}
        s3 = stages["stage3"]
        tables = {f"{stage}_{name}": t for stage, st in stages.items() for name, t in st.tables.items()}
        tables.update(stage3_Requests=s3.requests)
        env = {f"{k.upper()}_TABLE": t.table_name for k, t in tables.items()}  # STAGE1_COURSES_TABLE, ...
        env.update(STAGE3_QUEUE_URL=s3.queue.queue_url, STAGE3_DLQ_URL=s3.dlq.queue_url, LAB_TABLE=s3.config.table_name)

        # Background reset: deleting thousands of items on a 25 WCU table exceeds the 30 s HTTP API timeout
        reset = self.function("lab-reset", env, timeout=900)
        lab = self.function("lab", {**env, "RESET_FUNCTION": reset.function_name}, timeout=30)
        reset.grant_invoke(lab)
        for fn in (lab, reset):
            for t in [*tables.values(), s3.config]:
                t.grant_read_write_data(fn)
            s3.queue.grant_purge(fn)
            s3.dlq.grant_consume_messages(fn)
            for q in (s3.queue, s3.dlq):
                q.grant(fn, "sqs:GetQueueAttributes")

        # First deploy: seed 20 classes x 50 seats for all three stages (invoke lab-reset asynchronously)
        for stage in stages:
            seed = cr.AwsCustomResource(
                self, f"Seed-{stage}", install_latest_aws_sdk=False,
                on_create=cr.AwsSdkCall(
                    service="Lambda", action="invoke",
                    parameters={"FunctionName": reset.function_name, "InvocationType": "Event",
                                "Payload": json.dumps({"stage": stage})},
                    physical_resource_id=cr.PhysicalResourceId.of(f"seed-{stage}")),
                policy=cr.AwsCustomResourcePolicy.from_statements([iam.PolicyStatement(
                    actions=["lambda:InvokeFunction"], resources=[reset.function_arn])]))
            seed.node.add_dependency(reset)  # run after lab-reset has table write permissions

        # Simulation: 20 virtual-student Lambdas calling test routes via HTTP API (API URL taken from the runtime request)
        student = self.function("lab-student", {"LAB_TABLE": s3.config.table_name, "TEST_KEY": test_key}, timeout=60,
                                reserved_concurrent_executions=20, retry_attempts=0)
        simulate = self.function("lab-simulate", {"LAB_TABLE": s3.config.table_name,
                                                  "STUDENT_FUNCTION": student.function_name})
        for fn in (student, simulate):
            s3.config.grant_read_write_data(fn)
        student.grant_invoke(simulate)
        self.outputs()
