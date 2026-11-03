import os
import sys
import uuid
from types import SimpleNamespace

os.environ.setdefault("TABLE_NAME", "demo-local")
os.environ.setdefault("AWS_ENDPOINT_URL_DYNAMODB", "http://localhost:8000")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "local")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "local")

import boto3
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

provider = TracerProvider(resource=Resource.create({"service.name": "demo"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)

ddb = boto3.client("dynamodb")
name = os.environ["TABLE_NAME"]
if name not in ddb.list_tables()["TableNames"]:
    ddb.create_table(
        TableName=name,
        KeySchema=[{"AttributeName": "itemId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "itemId", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import handler

for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5):
    try:
        handler.handler({"itemId": "demo-001"}, SimpleNamespace(aws_request_id=str(uuid.uuid4())))
    except Exception:
        pass

provider.shutdown()
