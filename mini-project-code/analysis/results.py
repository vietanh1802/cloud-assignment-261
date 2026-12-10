"""Load benchmark results (each run is a directory produced by loadtest/run.py) into a pandas DataFrame, and compute costs.

A result directory contains:
    meta.json          run parameters and start/end timestamps                (run.py)
    k6-summary.json    client-side metrics                                    (k6)
    verify.json        data-side metrics: overbooking, duplicates, ...        (verify.py)
    queue_depth.json   version 3: queue depth per second                      (run.py)            - optional
    cloudwatch.json    Lambda, API Gateway, SQS, DynamoDB over the run window (fetch_cloudwatch.py) - optional
"""

import json
import math
from pathlib import Path

import pandas as pd

# List prices for us-east-1 (USD), EXCLUDING free tier. Verify against the AWS pricing page before submitting the report.
PRICES = {
    "apigw_http_per_million": 1.00,  # HTTP API
    "apigw_rest_per_million": 3.50,  # REST API
    "lambda_per_million": 0.20,
    "lambda_gb_second": 0.0000166667,  # x86
    "sqs_per_million": 0.40,  # standard queue
    "ddb_wru_per_million": 0.625,  # on-demand
    "ddb_rru_per_million": 0.125,
    "ddb_wcu_hour": 0.00065,  # provisioned
    "ddb_rcu_hour": 0.00013,
}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _m(summary, metric, stat):
    """Read a single value from k6-summary.json; k6 omits metrics with no samples -> 0."""
    m = summary["metrics"].get(metric)
    return float(m["values"].get(stat, 0)) if m else 0.0


def label(version, n):
    return f"Version {version}" + (f" (N={int(n)})" if version == 3 and n and not math.isnan(n) else "")


def load_run(d):
    meta, k6, ver = _read(d / "meta.json"), _read(d / "k6-summary.json"), _read(d / "verify.json")
    if not (meta and k6 and ver):
        return None
    cw = _read(d / "cloudwatch.json") or {}
    posts = _m(k6, "reg_5xx", "passes") + _m(k6, "reg_5xx", "fails")
    dropped = _m(k6, "dropped_iterations", "count")
    row = {
        "run": d.name,
        "version": meta["version"],
        "n": meta.get("n"),
        "students": meta["students"],
        "capacityMode": meta.get("capacityMode") or "provisioned",
        "wcu": meta.get("wcu"),
        "rcu": meta.get("rcu"),
        "target": meta.get("target"),
        "startedAt": pd.Timestamp(meta["startedAt"]),
        "endedAt": pd.Timestamp(meta["endedAt"]),
        # client-side (k6)
        "posts": int(posts),
        "httpReqs": int(_m(k6, "http_reqs", "count")),
        "polls": int(_m(k6, "poll_requests", "count")),
        "err5xxPct": 100 * _m(k6, "reg_5xx", "rate"),
        "acceptP50": _m(k6, "reg_accept_ms", "med"),
        "acceptP95": _m(k6, "reg_accept_ms", "p(95)"),
        "resultP50": _m(k6, "reg_result_ms", "med"),
        "resultP95": _m(k6, "reg_result_ms", "p(95)"),
        "resultMax": _m(k6, "reg_result_ms", "max"),
        "outRegistered": int(_m(k6, "out_registered", "count")),
        "outFull": int(_m(k6, "out_full", "count")),
        "outError": int(_m(k6, "out_error", "count")),
        "outTimeout": int(_m(k6, "out_timeout", "count")),
        "dropped": int(dropped),
        # data-side (verify)
        "successful": ver["successfulStudents"],
        "overbooked": ver["overbookedSeats"],
        "duplicates": ver["duplicateRegistrations"],
        "counterMismatch": ver["counterMismatch"],
        "k6Mismatch": ver.get("k6", {}).get("mismatch"),
        "noOverbookNoDup": ver["checks"]["noOverbooking"] and ver["checks"]["noDuplicates"],
        # valid run: k6 completed without running out of VUs
        "valid": dropped == 0 and meta.get("k6ExitCode", 0) == 0,
        "hasCloudWatch": bool(cw),
    }
    ddb, sqs, apigw = cw.get("dynamodb") or {}, cw.get("sqs") or {}, cw.get("apigw") or {}
    row.update({
        "ddbThrottles": ddb.get("writeThrottleEvents", 0) + ddb.get("readThrottleEvents", 0) if ddb else None,
        "sqsMaxVisible": sqs.get("maxVisible") if sqs else None,
        "dlqMessages": sqs.get("dlqVisible") if sqs else None,
        "lambdaThrottles": sum(f.get("throttles", 0) for f in (cw.get("lambda") or {}).values()) if cw else None,
        "apigw5xx": apigw.get("5xx") if apigw else None,
    })
    row["label"] = label(row["version"], row["n"])
    return row


def load_runs(root):
    """Load all runs in `root` (each subdirectory is one run), sorted by version, N, and student count."""
    rows = [r for d in sorted(Path(root).iterdir()) if d.is_dir() and (r := load_run(d))]
    if not rows:
        raise FileNotFoundError(f"No runs found in {root}")
    df = pd.DataFrame(rows)
    df["n"] = df["n"].astype("float")
    return df.sort_values(["version", "n", "students", "capacityMode", "startedAt"]).reset_index(drop=True)


def load_queue_depth(root, run):
    q = _read(Path(root) / run / "queue_depth.json")
    return pd.DataFrame({"t": q["t"], "depth": q["depth"]}) if q else None


def cost(root, row, api_type="http", provisioned_wcu=100, provisioned_rcu=100, prices=PRICES):
    """Per-service cost of one run (USD), from k6 + CloudWatch data. Missing CloudWatch metrics yield NaN.

    - API Gateway: all requests sent by k6 (POST /register, GET /status, GET /courses).
    - Lambda: invocation count + GB-seconds (average duration × memory) for each function.
    - SQS: Sent + Received + Deleted + EmptyReceives (upper bound: each API call handles up to 10 messages).
    - DynamoDB: on-demand tables billed by consumed WCU/RCU; provisioned tables billed by capacity × run duration
      (billed hourly regardless of traffic).
    Excludes the EC2 instance running k6 (load generator, not part of the system).
    """
    cw = _read(Path(root) / row["run"] / "cloudwatch.json") or {}
    nan = float("nan")
    out = {"API Gateway": row["httpReqs"] / 1e6 * prices[f"apigw_{api_type}_per_million"]}

    lam = cw.get("lambda")
    if lam:
        inv = sum(f["invocations"] for f in lam.values())
        gbs = sum(f["invocations"] * f["avgDurationMs"] / 1000 * f["memoryMb"] / 1024 for f in lam.values())
        out["Lambda"] = inv / 1e6 * prices["lambda_per_million"] + gbs * prices["lambda_gb_second"]
    else:
        out["Lambda"] = nan

    sqs = cw.get("sqs")
    if sqs:
        reqs = sum(sqs.get(k, 0) for k in ("sent", "received", "deleted", "emptyReceives"))
        out["SQS"] = reqs / 1e6 * prices["sqs_per_million"]
    else:
        out["SQS"] = 0.0 if cw and row["version"] != 3 else nan

    ddb = cw.get("dynamodb")
    window = cw.get("window")
    hours = ((pd.Timestamp(window["end"]) - pd.Timestamp(window["start"])) if window
             else (row["endedAt"] - row["startedAt"])).total_seconds() / 3600
    on_demand_cost = lambda t: (t["consumedWcu"] / 1e6 * prices["ddb_wru_per_million"]
                                + t["consumedRcu"] / 1e6 * prices["ddb_rru_per_million"])
    provisioned_cost = lambda wcu, rcu: hours * (wcu * prices["ddb_wcu_hour"] + rcu * prices["ddb_rcu_hour"])
    if not ddb:
        out["DynamoDB"] = nan
    elif "tables" in ddb:  # real data: each table is billed by its own mode (Requests is always on-demand)
        out["DynamoDB"] = sum(on_demand_cost(t) if t["onDemand"] else provisioned_cost(t["wcu"], t["rcu"])
                              for t in ddb["tables"].values())
    elif row["capacityMode"] == "on-demand":
        out["DynamoDB"] = on_demand_cost(ddb)
    else:
        out["DynamoDB"] = 2 * provisioned_cost(provisioned_wcu, provisioned_rcu)  # 2 provisioned tables
    return out


def cost_per_10k(root, df, **kwargs):
    """Cost table normalized to 10,000 registrations (10,000 POST /register requests)."""
    rows = []
    for _, r in df.iterrows():
        c = cost(root, r, **kwargs)
        scale = 10_000 / r["posts"] if r["posts"] else float("nan")
        rows.append({"run": r["run"], "label": r["label"], "students": r["students"],
                     "capacityMode": r["capacityMode"], **{k: v * scale for k, v in c.items()}})
    out = pd.DataFrame(rows)
    out["Total"] = out[["API Gateway", "Lambda", "SQS", "DynamoDB"]].sum(axis=1, min_count=4)
    return out
