"""Read/write DynamoDB tables for a stage, used by seed.py and verify.py.

    reset(courses, capacity)  delete all registrations (and Stage 3 Requests), reset courses C01..Cnn
    snapshot()                {"courses": [...], "registrations": [...], "pending": None}
"""

import os
from decimal import Decimal

import boto3


def stack_outputs(stack, region):
    """Outputs of a CloudFormation stack as a {name: value} dict."""
    cfn = boto3.client("cloudformation", region_name=region)
    outputs = cfn.describe_stacks(StackName=stack)["Stacks"][0].get("Outputs", [])
    return {o["OutputKey"]: o["OutputValue"] for o in outputs}


class DynamoStore:
    def __init__(self, courses_table, registrations_table, requests_table=None, region="us-east-1"):
        ddb = boto3.resource("dynamodb", region_name=region)
        self.courses = ddb.Table(courses_table)
        self.registrations = ddb.Table(registrations_table)
        self.requests = ddb.Table(requests_table) if requests_table else None

    def __str__(self):
        return f"DynamoDB {self.courses.name}, {self.registrations.name}"

    @staticmethod
    def _scan(table, **kwargs):
        while True:
            page = table.scan(**kwargs)
            yield from page["Items"]
            if "LastEvaluatedKey" not in page:
                return
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def _clear(self, table):
        keys = [k["AttributeName"] for k in table.key_schema]
        names = {f"#k{i}": k for i, k in enumerate(keys)}
        with table.batch_writer() as batch:
            for item in self._scan(table, ProjectionExpression=", ".join(names), ExpressionAttributeNames=names):
                batch.delete_item(Key={k: item[k] for k in keys})

    def reset(self, courses, capacity):
        self._clear(self.registrations)
        if self.requests:
            self._clear(self.requests)
        for i in range(1, courses + 1):  # update in place to preserve course name, instructor, and schedule
            self.courses.update_item(Key={"courseId": f"C{i:02d}"},
                                     UpdateExpression="SET #cap = :c, enrolled = :z",
                                     ExpressionAttributeNames={"#cap": "capacity"},
                                     ExpressionAttributeValues={":c": capacity, ":z": 0})

    def snapshot(self):
        num = lambda v: int(v) if isinstance(v, Decimal) else v
        courses = [{"courseId": c["courseId"], "capacity": num(c["capacity"]), "enrolled": num(c["enrolled"])}
                   for c in self._scan(self.courses, ConsistentRead=True)]
        regs = [{"studentId": r["studentId"], "courseId": r["courseId"], "requestId": r.get("requestId")}
                for r in self._scan(self.registrations, ConsistentRead=True)]
        return {"courses": courses, "registrations": regs, "pending": None}


def add_store_args(parser):
    g = parser.add_argument_group("DynamoDB tables")
    g.add_argument("--stack", help="read table names from stack outputs (ProjectStage1, ProjectStage2, ProjectStage3)")
    g.add_argument("--courses-table")
    g.add_argument("--registrations-table")
    g.add_argument("--requests-table", help="Stage 3: also clear the Requests table when seeding")
    g.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"))


def make_store(args):
    if args.stack:
        out = stack_outputs(args.stack, args.region)
        args.courses_table = args.courses_table or out["CoursesTable"]
        args.registrations_table = args.registrations_table or out["RegistrationsTable"]
        args.requests_table = args.requests_table or out.get("RequestsTable")
    if not (args.courses_table and args.registrations_table):
        raise SystemExit("requires --stack or --courses-table + --registrations-table")
    return DynamoStore(args.courses_table, args.registrations_table, args.requests_table, args.region)
