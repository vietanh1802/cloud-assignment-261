import json
import os
import random
import time
from datetime import datetime, timezone

import boto3
from opentelemetry import trace

tracer = trace.get_tracer("demo")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def handler(event, context):
    start = time.perf_counter()
    item_id = event.get("itemId", "demo-001")
    status, error_type, message = "ok", "", f"saved {item_id}"

    with tracer.start_as_current_span("handler") as span:
        ctx = span.get_span_context()
        trace_id = format(ctx.trace_id, "032x") if ctx.is_valid else ""
        try:
            with tracer.start_as_current_span("slow_step"):
                time.sleep(int(os.environ.get("LATENCY_MS", "0")) / 1000)
            if random.random() < float(os.environ.get("ERROR_RATE", "0")):
                raise RuntimeError("injected failure")
            with tracer.start_as_current_span("dynamodb.put_item"):
                table.put_item(Item={"itemId": item_id, "requestId": context.aws_request_id})
            with tracer.start_as_current_span("dynamodb.get_item"):
                table.get_item(Key={"itemId": item_id})
        except Exception as e:
            status, error_type, message = "error", type(e).__name__, str(e)
            raise
        finally:
            print(json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "requestId": context.aws_request_id,
                "traceId": trace_id,
                "status": status,
                "latency_ms": round((time.perf_counter() - start) * 1000),
                "error_type": error_type,
                "message": message,
            }))

    return {"itemId": item_id, "requestId": context.aws_request_id}
