"""Fetch CloudWatch metrics for each run's time window and write cloudwatch.json into the result directory.

    python fetch_cloudwatch.py "../loadtest/results/*"              # resource names read from the stack recorded in meta.json
    python fetch_cloudwatch.py "../loadtest/results/*_v3_*" --stack ProjectV3

Resources (Lambda, HTTP API, SQS, DynamoDB tables) are read from stack outputs (CONTRACT.md), so this must be run
**before destroying the stacks**, and at least 3–5 minutes after the test (due to CloudWatch metric delay).

Time window = from the minute k6 started to the minute the run ended (CloudWatch metrics have 1-minute granularity).
To prevent metrics from overlapping across runs, invoke run.py with --cooldown and --gap (e.g., 70 seconds) between runs.
"""

import argparse
import glob
import json
from datetime import datetime, timedelta
from pathlib import Path

import boto3

PERIOD = 60


def minute_floor(t):
    return t.replace(second=0, microsecond=0)


class Fetcher:
    def __init__(self, region):
        self.cw = boto3.client("cloudwatch", region_name=region)
        self.lam = boto3.client("lambda", region_name=region)
        self.ddb = boto3.client("dynamodb", region_name=region)
        self.cfn = boto3.client("cloudformation", region_name=region)
        self._outputs, self._memory, self._tables = {}, {}, {}

    def outputs(self, stack):
        if stack not in self._outputs:
            out = self.cfn.describe_stacks(StackName=stack)["Stacks"][0].get("Outputs", [])
            self._outputs[stack] = {o["OutputKey"]: o["OutputValue"] for o in out}
        return self._outputs[stack]

    def total(self, namespace, metric, dims, stat, start, end):
        """Aggregate 1-minute datapoints over the time window: Sum -> sum, Maximum/pXX -> max, others -> average."""
        resp = self.cw.get_metric_data(
            MetricDataQueries=[{"Id": "m", "MetricStat": {
                "Metric": {"Namespace": namespace, "MetricName": metric,
                           "Dimensions": [{"Name": k, "Value": v} for k, v in dims.items()]},
                "Period": PERIOD, "Stat": stat}}],
            StartTime=start, EndTime=end)
        values = resp["MetricDataResults"][0]["Values"]
        if not values:
            return 0
        if stat == "Sum":
            return sum(values)
        if stat == "Maximum" or stat.startswith("p"):
            return max(values)
        return sum(values) / len(values)

    def lambda_fn(self, name, start, end):
        dims = {"FunctionName": name}
        if name not in self._memory:
            self._memory[name] = self.lam.get_function_configuration(FunctionName=name)["MemorySize"]
        return {
            "invocations": self.total("AWS/Lambda", "Invocations", dims, "Sum", start, end),
            "errors": self.total("AWS/Lambda", "Errors", dims, "Sum", start, end),
            "throttles": self.total("AWS/Lambda", "Throttles", dims, "Sum", start, end),
            "avgDurationMs": self.total("AWS/Lambda", "Duration", dims, "Average", start, end),
            "maxConcurrency": self.total("AWS/Lambda", "ConcurrentExecutions", dims, "Maximum", start, end),
            "memoryMb": self._memory[name],
        }

    def apigw(self, api_id, start, end):
        ns, dims = "AWS/ApiGateway", {"ApiId": api_id}  # HTTP API
        return {
            "count": self.total(ns, "Count", dims, "Sum", start, end),
            "5xx": self.total(ns, "5xx", dims, "Sum", start, end),
            "4xx": self.total(ns, "4xx", dims, "Sum", start, end),
            "latencyP95Ms": self.total(ns, "Latency", dims, "p95", start, end),
        }

    def sqs(self, queue, dlq, start, end):
        ns, dims = "AWS/SQS", {"QueueName": queue}
        out = {k: self.total(ns, m, dims, "Sum", start, end) for k, m in [
            ("sent", "NumberOfMessagesSent"), ("received", "NumberOfMessagesReceived"),
            ("deleted", "NumberOfMessagesDeleted"), ("emptyReceives", "NumberOfEmptyReceives")]}
        out["maxVisible"] = self.total(ns, "ApproximateNumberOfMessagesVisible", dims, "Maximum", start, end)
        out["dlqVisible"] = (self.total(ns, "ApproximateNumberOfMessagesVisible", {"QueueName": dlq},
                                        "Maximum", start, end) if dlq else 0)
        return out

    def table(self, name, start, end):
        if name not in self._tables:
            t = self.ddb.describe_table(TableName=name)["Table"]
            mode = t.get("BillingModeSummary", {}).get("BillingMode", "PROVISIONED")
            tp = t.get("ProvisionedThroughput", {})
            self._tables[name] = {"onDemand": mode == "PAY_PER_REQUEST",
                                  "wcu": tp.get("WriteCapacityUnits", 0), "rcu": tp.get("ReadCapacityUnits", 0)}
        ns, dims = "AWS/DynamoDB", {"TableName": name}
        return {**dict(self._tables[name]), **{k: self.total(ns, m, dims, "Sum", start, end) for k, m in [
            ("consumedWcu", "ConsumedWriteCapacityUnits"), ("consumedRcu", "ConsumedReadCapacityUnits"),
            ("writeThrottleEvents", "WriteThrottleEvents"), ("readThrottleEvents", "ReadThrottleEvents")]}}


def fetch_run(f, d, stack):
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    stack = stack or meta.get("stack")
    if not stack:
        raise SystemExit(f"{d.name}: meta.json does not contain 'stack', pass --stack")
    out = f.outputs(stack)
    start = minute_floor(datetime.fromisoformat(meta.get("k6StartedAt") or meta["startedAt"]))
    end = minute_floor(datetime.fromisoformat(meta["endedAt"])) + timedelta(minutes=1)

    tables = {role: f.table(out[key], start, end) for role, key in
              [("courses", "CoursesTable"), ("registrations", "RegistrationsTable"), ("requests", "RequestsTable")]
              if key in out}
    # Use capacity mode at test time (meta.json), not fetch time: the table may have been switched to on-demand afterward.
    for role, t in tables.items():
        if role == "requests":
            t.update(onDemand=True, wcu=0, rcu=0)
        elif meta.get("capacityMode"):
            t.update(onDemand=meta["capacityMode"] == "on-demand", wcu=meta.get("wcu") or 0, rcu=meta.get("rcu") or 0)
    totals = {k: sum(t[k] for t in tables.values())
              for k in ("consumedWcu", "consumedRcu", "writeThrottleEvents", "readThrottleEvents")}
    # Versions 1–2 share tables: only include Lambda functions belonging to the tested version (+ GET /courses).
    names = out.get("FunctionNames", "").split(",")
    names = [n for n in names if f"-v{meta['version']}-" in n or "courses" in n] if stack == "ProjectV12" else names
    return {
        "source": "cloudwatch", "stack": stack,
        "window": {"start": start.isoformat(), "end": end.isoformat()},
        "lambda": {n: f.lambda_fn(n, start, end) for n in names if n},
        "apigw": f.apigw(out["ApiId"], start, end) if "ApiId" in out else None,
        "sqs": f.sqs(out["QueueName"], out.get("DlqName"), start, end) if "QueueName" in out else None,
        "dynamodb": {**totals, "tables": tables},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="+", help="result directories (glob patterns accepted)")
    p.add_argument("--stack", help="default: stack recorded in each run's meta.json")
    p.add_argument("--region", default="us-east-1")
    p.add_argument("--force", action="store_true", help="overwrite existing cloudwatch.json")
    args = p.parse_args()

    f = Fetcher(args.region)
    dirs = [Path(d) for pattern in args.runs for d in sorted(glob.glob(pattern)) if (Path(d) / "meta.json").exists()]
    for d in dirs:
        out = d / "cloudwatch.json"
        if out.exists() and not args.force:
            print(f"skipping {d.name} (cloudwatch.json already exists, use --force to overwrite)")
            continue
        data = fetch_run(f, d, args.stack)
        out.write_text(json.dumps(data, indent=2), encoding="utf-8")
        ddb = data["dynamodb"]
        print(f"{d.name}: WCU {ddb['consumedWcu']:.0f}, throttles {ddb['writeThrottleEvents']:.0f}, "
              f"Lambda {sum(l['invocations'] for l in data['lambda'].values()):.0f} invocations")


if __name__ == "__main__":
    main()
