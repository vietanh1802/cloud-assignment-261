"""Generate SYNTHETIC data in the same result directory format as loadtest/run.py to test the notebook before real benchmarks.

    python make_fake_data.py            # writes to data/fake/

Simple model intended only to give the charts plausible shapes. DO NOT use these numbers in the report.
- Versions 1/2 write directly to DynamoDB: exceeding table capacity causes throttled requests (5xx).
- Version 1 reads then writes: nearly full courses get overbooked; double-clicks produce duplicate records.
- Version 3: FIFO queue, N workers × 40 messages/sec, provisioned table handles up to ~300 messages/sec.
"""

import json
import math
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "loadtest"))
from verify import compute, cross_check_k6  # noqa: E402  (uses the actual verify code)

CLASSES, CAPACITY, DURATION, DOUBLE_CLICK = 20, 50, 10.0, 0.1
POLL_TIMEOUT = 60
RUNS = (
    [(v, None, s, "provisioned") for v in (1, 2) for s in (1000, 5000, 10000)]
    + [(3, n, s, "provisioned") for n in (2, 5, 10) for s in (1000, 5000, 10000)]
    + [(2, None, 5000, "on-demand"), (3, 5, 5000, "on-demand")]
)


def trend(values):
    v = np.asarray(values, dtype=float)
    if v.size == 0:
        return {"count": 0}
    return {"count": int(v.size), "avg": float(v.mean()), "min": float(v.min()), "med": float(np.median(v)),
            "max": float(v.max()), "p(90)": float(np.percentile(v, 90)), "p(95)": float(np.percentile(v, 95)),
            "p(99)": float(np.percentile(v, 99))}


def latencies(rng, size, median_ms, cold, slow_frac=0.0):
    """Lognormal latency + a few Lambda cold starts + a fraction of requests retried by the SDK on throttling."""
    x = rng.lognormal(math.log(median_ms), 0.35, size)
    x[rng.choice(size, size=min(size, cold), replace=False)] += rng.uniform(400, 900, min(size, cold))
    slow = rng.random(size) < slow_frac
    x[slow] += rng.uniform(100, 600, slow.sum())
    return x


def simulate(version, n, students, mode, rng):
    cls = rng.integers(0, CLASSES, students)
    dc = rng.random(students) < DOUBLE_CLICK
    arrive = np.sort(rng.uniform(0, DURATION, students))
    posts = int(students + dc.sum())
    rate = posts / DURATION
    status = np.empty(students, dtype=object)
    regs, enrolled = [], [0] * CLASSES
    cw = {"source": "fake"}
    q = None

    if version in (1, 2):
        capacity = {1: 700, 2: 300}[version] if mode == "provisioned" else 4000
        err_p = min(0.95, max(0.0, 1 - capacity / rate)) + (0.002 if mode == "on-demand" else 0)
        failed = rng.random(students) < err_p ** (1 + dc)  # double-click: fails only if both attempts fail
        extra = rng.poisson(0.5 * (1 - err_p) * rate / 110, CLASSES) if version == 1 else [0] * CLASSES
        records = [0] * CLASSES
        for i in range(students):
            c = int(cls[i])
            if failed[i]:
                status[i] = "ERROR"
            elif records[c] < CAPACITY + extra[c]:
                status[i] = "ok"
                records[c] += 1
                regs.append({"studentId": f"S{i + 1:05d}", "courseId": f"C{c + 1:02d}"})
                if version == 1 and dc[i] and rng.random() < 0.7:  # both double-click attempts get written
                    records[c] += 1
                    regs.append({"studentId": f"S{i + 1:05d}", "courseId": f"C{c + 1:02d}"})
            else:
                status[i] = "full"
        enrolled = [min(r, CAPACITY) for r in records]  # version 1 lost updates: counter stops at capacity
        base = {1: 40, 2: 55}[version]
        accept = latencies(rng, posts, base, cold=int(rate * 0.05) + 5, slow_frac=err_p * 0.6)
        result = accept[:students][status != "ERROR"]
        polls = 0
        w = sum(2 if s == "ok" else 0 for s in status) + 0.5 * posts  # writes + reads
        cw.update({
            "lambda": {"register": {"invocations": posts + 1, "errors": int(round(err_p * posts)), "throttles": 0,
                                    "avgDurationMs": base, "memoryMb": 256}},
            "sqs": None,
            "dynamodb": {"consumedWcu": float(w if version == 1 else 4 * posts * (1 - err_p)),
                         "consumedRcu": float(0.5 * posts if version == 1 else 0.5),
                         "writeThrottleEvents": int(err_p * posts * 3), "readThrottleEvents": 0},
        })
    else:
        mu = n * 40.0
        cap = 300.0 if mode == "provisioned" else math.inf
        eff = min(mu, cap)
        # FIFO queue: 1 message per student (+1 on double-click); result is available when the first message is processed.
        msg_t = np.repeat(arrive, 1 + dc.astype(int))
        msg_owner = np.repeat(np.arange(students), 1 + dc.astype(int))
        done = np.empty(msg_t.size)
        c_prev = 0.0
        for j, t in enumerate(msg_t):
            c_prev = max(c_prev, t) + 1 / eff
            done[j] = c_prev
        first = np.full(students, np.inf)
        for j in range(msg_t.size):
            first[msg_owner[j]] = min(first[msg_owner[j]], done[j])
        seats = [CAPACITY] * CLASSES
        order = np.argsort(first)
        for i in order:
            c = int(cls[i])
            if seats[c] > 0:
                seats[c] -= 1
                enrolled[c] += 1
                status[i] = "ok"
                regs.append({"studentId": f"S{i + 1:05d}", "courseId": f"C{c + 1:02d}"})
            else:
                status[i] = "full"
        wait = first - arrive
        accept = latencies(rng, posts, 25, cold=int(rate * 0.02) + 5)
        seen = wait <= POLL_TIMEOUT
        k6_status = np.where(seen, status, "TIMEOUT")
        result = accept[:students][seen] + np.ceil(wait[seen]) * 1000  # poll /status every second
        polls = int(np.minimum(np.ceil(wait), POLL_TIMEOUT).sum())
        throttles = int((mu - cap) / mu * msg_t.size) if mu > cap else 0
        redeliver = int(rng.binomial(msg_t.size, 0.01))
        processed = msg_t.size + throttles + redeliver
        t_grid = np.arange(0, math.ceil(done.max()) + 3)
        depth = [int((msg_t <= t).sum() - (done <= t).sum()) for t in t_grid]
        q = {"source": "fake", "intervalS": 1.0, "t": t_grid.tolist(), "depth": depth}
        cw.update({
            "lambda": {
                "receiver": {"invocations": posts, "errors": 0, "throttles": 0, "avgDurationMs": 15, "memoryMb": 256},
                "worker": {"invocations": processed, "errors": throttles, "throttles": 0,
                           "avgDurationMs": 1000 / 40, "memoryMb": 256},
                "status": {"invocations": polls, "errors": 0, "throttles": 0, "avgDurationMs": 8, "memoryMb": 256},
            },
            "sqs": {"sent": posts, "received": processed, "deleted": msg_t.size + redeliver,
                    "emptyReceives": int(n * 30), "maxVisible": max(depth), "dlqVisible": 0},
            "dynamodb": {"consumedWcu": float(5 * processed), "consumedRcu": float(0.5 * polls),
                         "writeThrottleEvents": throttles, "readThrottleEvents": 0},
        })
        status = k6_status

    err = int((status == "ERROR").sum())
    http5xx = int(round(posts * (err / students))) if version in (1, 2) else 0
    outcomes = {s: int((status == s).sum()) for s in ("ok", "full", "ERROR", "TIMEOUT")}
    metrics = {
        "http_reqs": {"type": "counter", "values": {"count": posts + polls + 1}},
        "reg_5xx": {"type": "rate", "values": {"rate": http5xx / posts, "passes": http5xx, "fails": posts - http5xx}},
        "reg_accept_ms": {"type": "trend", "values": trend(accept)},
        "reg_result_ms": {"type": "trend", "values": trend(result)},
        "out_registered": {"type": "counter", "values": {"count": outcomes["ok"]}},
        "out_full": {"type": "counter", "values": {"count": outcomes["full"]}},
        "out_error": {"type": "counter", "values": {"count": outcomes["ERROR"]}},
        "out_timeout": {"type": "counter", "values": {"count": outcomes["TIMEOUT"]}},
        "poll_requests": {"type": "counter", "values": {"count": polls}},
    }
    cw["apigw"] = {"count": posts + polls + 1, "5xx": http5xx, "4xx": 0,
                   "latencyP95Ms": float(np.percentile(accept, 95))}
    courses = [{"courseId": f"C{c + 1:02d}", "capacity": CAPACITY, "enrolled": enrolled[c]} for c in range(CLASSES)]
    snapshot = {"courses": courses, "registrations": regs}
    duration_s = DURATION + (float(np.max(np.minimum(wait, POLL_TIMEOUT))) if version == 3 else 1) + 5
    return {"fake": True, "metrics": metrics}, snapshot, cw, q, duration_s


def main():
    out_root = HERE / "data" / "fake"
    shutil.rmtree(out_root, ignore_errors=True)
    rng = np.random.default_rng(261)
    t = datetime(2026, 11, 28, 2, 0, tzinfo=timezone.utc)
    for version, n, students, mode in RUNS:
        k6, snapshot, cw, q, duration_s = simulate(version, n, students, mode, rng)
        name = f"{t:%Y%m%d-%H%M%S}_v{version}" + (f"_n{n}" if n else "") + f"_{students}" + \
               ("_ondemand" if mode == "on-demand" else "")
        d = out_root / name
        d.mkdir(parents=True)
        (d / "k6-summary.json").write_text(json.dumps(k6), encoding="utf-8")
        result = compute(snapshot)
        cross_check_k6(result, d / "k6-summary.json")
        (d / "verify.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        end = t + timedelta(seconds=duration_s)
        meta = {"version": version, "n": n, "students": students, "duration": "10s", "doubleClick": DOUBLE_CLICK,
                "courses": CLASSES, "capacity": CAPACITY, "baseUrl": "fake", "target": "fake", "table": None,
                "capacityMode": mode, "note": "SYNTHETIC DATA (make_fake_data.py)", "startedAt": t.isoformat(),
                "k6EndedAt": end.isoformat(), "endedAt": end.isoformat(), "k6ExitCode": 0}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        cw["window"] = {"start": t.isoformat(), "end": end.isoformat()}
        (d / "cloudwatch.json").write_text(json.dumps(cw, indent=2), encoding="utf-8")
        if q:
            q["t0"] = t.isoformat()
            (d / "queue_depth.json").write_text(json.dumps(q), encoding="utf-8")
        t += timedelta(minutes=10)
    print(f"Generated {len(RUNS)} synthetic runs in {out_root}")


if __name__ == "__main__":
    main()
