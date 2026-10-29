"""Đo thời gian phát hiện (TTD) và khôi phục (TTR) trên demo của Khoa (S08).

Mỗi chu kỳ: bình thường -> lỗi (ERROR_RATE=1) -> reset -> bình thường.
Traffic chạy ngầm suốt quá trình đo, vì không có request thì không có metric.

Mốc tính:
    t_fault : lúc cập nhật cấu hình ERROR_RATE=1 đã hoàn tất (waiter xong)
    t_alarm : lúc alarm chuyển sang ALARM (theo alarm history)
    t_reset : lúc cập nhật cấu hình ERROR_RATE=0 đã hoàn tất
    t_ok    : lúc alarm chuyển về OK (theo alarm history)
    TTD = t_alarm - t_fault,  TTR = t_ok - t_reset

    python measure.py --runs 3 --slow-seconds 180
"""

import argparse
import csv
import json
import time
from datetime import timezone
from pathlib import Path

from common import client, load_outputs, now, set_switches
from traffic import Traffic

CSV_FILE = Path(__file__).resolve().parent / "runs.csv"
FIELDS = [
    "run", "t_fault", "t_alarm", "t_reset", "t_ok",
    "ttd_s", "ttr_s", "t_alarm_polled", "t_ok_polled", "source",
]


def log(msg):
    print(f"[{now():%H:%M:%S}Z] {msg}", flush=True)


def alarm_state(cw, alarm_name):
    return cw.describe_alarms(AlarmNames=[alarm_name])["MetricAlarms"][0]["StateValue"]


def wait_for_state(cw, alarm_name, target, poll=5, timeout=900):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if alarm_state(cw, alarm_name) == target:
            return now()
        time.sleep(poll)
    raise TimeoutError(f"{alarm_name} không chuyển sang {target} sau {timeout} giây")


def history_time(cw, alarm_name, target, since):
    """Thời điểm đổi trạng thái chính xác, lấy từ alarm history (StateUpdate)."""
    items = cw.describe_alarm_history(
        AlarmName=alarm_name, HistoryItemType="StateUpdate", StartDate=since,
        ScanBy="TimestampAscending",
    )["AlarmHistoryItems"]
    for item in items:
        data = json.loads(item["HistoryData"])
        if data.get("newState", {}).get("stateValue") == target and item["Timestamp"] >= since:
            return item["Timestamp"].astimezone(timezone.utc)
    return None


def run_cycle(cw, function_name, alarm_name, run, baseline):
    log(f"run {run}: chạy bình thường {baseline} giây")
    time.sleep(baseline)

    set_switches(function_name, error_rate=1)
    t_fault = now()
    log(f"run {run}: đã bật lỗi (t_fault), chờ ALARM")
    t_alarm_polled = wait_for_state(cw, alarm_name, "ALARM")
    log(f"run {run}: ALARM")

    set_switches(function_name, error_rate=0)
    t_reset = now()
    log(f"run {run}: đã reset (t_reset), chờ OK")
    t_ok_polled = wait_for_state(cw, alarm_name, "OK")
    log(f"run {run}: OK")

    # History có thể ghi chậm vài giây so với lúc poll thấy trạng thái mới.
    time.sleep(10)
    t_alarm = history_time(cw, alarm_name, "ALARM", t_fault)
    t_ok = history_time(cw, alarm_name, "OK", t_reset)
    source = "history" if t_alarm and t_ok else "poll"
    t_alarm = t_alarm or t_alarm_polled
    t_ok = t_ok or t_ok_polled

    row = {
        "run": run,
        "t_fault": t_fault.isoformat(timespec="seconds"),
        "t_alarm": t_alarm.isoformat(timespec="seconds"),
        "t_reset": t_reset.isoformat(timespec="seconds"),
        "t_ok": t_ok.isoformat(timespec="seconds"),
        "ttd_s": round((t_alarm - t_fault).total_seconds()),
        "ttr_s": round((t_ok - t_reset).total_seconds()),
        "t_alarm_polled": t_alarm_polled.isoformat(timespec="seconds"),
        "t_ok_polled": t_ok_polled.isoformat(timespec="seconds"),
        "source": source,
    }
    log(f"run {run}: TTD={row['ttd_s']}s TTR={row['ttr_s']}s ({source})")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--rate", type=float, default=2, help="request/giây")
    parser.add_argument("--baseline", type=int, default=90, help="giây chạy bình thường trước mỗi lần gây lỗi")
    parser.add_argument("--slow-seconds", type=int, default=0,
                        help="nếu > 0: chạy ca chậm LATENCY_MS=1500 trước khi đo (cho dashboard S07)")
    args = parser.parse_args()

    outputs = load_outputs()
    function_name, alarm_name = outputs["FunctionName"], outputs["AlarmName"]
    cw = client("cloudwatch")

    set_switches(function_name, error_rate=0, latency_ms=0)
    traffic = Traffic(function_name, args.rate).start()
    log(f"traffic {args.rate} req/s vào {function_name}")
    try:
        if args.slow_seconds:
            set_switches(function_name, latency_ms=1500)
            log(f"ca chậm LATENCY_MS=1500 trong {args.slow_seconds} giây")
            time.sleep(args.slow_seconds)
            set_switches(function_name, latency_ms=0)
            log("hết ca chậm")

        log("chờ alarm ở trạng thái OK trước khi đo")
        wait_for_state(cw, alarm_name, "OK")

        with CSV_FILE.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for run in range(1, args.runs + 1):
                writer.writerow(run_cycle(cw, function_name, alarm_name, run, args.baseline))
                f.flush()
    finally:
        set_switches(function_name, error_rate=0, latency_ms=0)
        traffic.stop()
        log(f"xong: ok={traffic.ok} error={traffic.errors}; đã reset công tắc")


if __name__ == "__main__":
    main()
