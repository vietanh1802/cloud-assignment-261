"""Verify benchmark results afterward: successful registrations, overbooked seats, and duplicate registrations.

    python verify.py --stack ProjectStage1
    python verify.py --stack ProjectStage3 --settle 60 --k6-summary k6-summary.json --out verify.json

Counts **actual registration records** instead of trusting the `enrolled` counter: in Stage 1, two concurrent
requests can both overwrite `enrolled = 49 + 1`, so the counter still reports 50 while 51 records exist.
"""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from store import add_store_args, make_store


def compute(snapshot):
    """Compute metrics from a snapshot {"courses": [...], "registrations": [...]}."""
    regs = snapshot["registrations"]
    per_course = Counter(r["courseId"] for r in regs)
    pairs = Counter((r["studentId"], r["courseId"]) for r in regs)

    rows = []
    for c in sorted(snapshot["courses"], key=lambda c: c["courseId"]):
        n = per_course.get(c["courseId"], 0)
        rows.append({"courseId": c["courseId"], "capacity": c["capacity"], "enrolled": c["enrolled"],
                     "registrations": n, "over": max(0, n - c["capacity"])})

    result = {
        "courses": len(rows),
        "totalSeats": sum(r["capacity"] for r in rows),
        "registrations": len(regs),  # record count = seats actually occupied
        "successfulStudents": len(pairs),  # distinct (student, course) pairs
        "duplicateRegistrations": len(regs) - len(pairs),
        "overbookedSeats": sum(r["over"] for r in rows),
        "coursesOverCapacity": sum(1 for r in rows if r["over"] > 0),
        "fullCourses": sum(1 for r in rows if r["registrations"] >= r["capacity"]),
        "counterMismatch": sum(abs(r["enrolled"] - r["registrations"]) for r in rows),
        "perCourse": rows,
    }
    result["checks"] = {
        "noOverbooking": result["overbookedSeats"] == 0,
        "noDuplicates": result["duplicateRegistrations"] == 0,
        "countersConsistent": result["counterMismatch"] == 0,
    }
    return result


def cross_check_k6(result, summary_path):
    """Compare the number of students k6 reported as "ok" against records stored in the DB."""
    metrics = json.loads(Path(summary_path).read_text(encoding="utf-8"))["metrics"]
    reported = int(metrics.get("out_registered", {}).get("values", {}).get("count", 0))
    result["k6"] = {"reportedRegistered": reported, "mismatch": reported - result["successfulStudents"]}
    result["checks"]["k6MatchesDb"] = reported == result["successfulStudents"]


def wait_and_snapshot(store, settle, interval=3):
    """Stage 3 may still have messages in the queue: wait until the registration count stabilizes (up to `settle` seconds)."""
    snap = store.snapshot()
    deadline = time.monotonic() + settle
    while time.monotonic() < deadline:
        time.sleep(interval)
        nxt = store.snapshot()
        stable = len(nxt["registrations"]) == len(snap["registrations"])
        drained = nxt["pending"] in (None, 0)
        snap = nxt
        if stable and drained:
            break
    return snap


def report(r):
    ok = lambda b: "OK  " if b else "FAIL"
    lines = [
        f"Courses: {r['courses']} | total seats: {r['totalSeats']} | full courses: {r['fullCourses']}",
        f"Successful registrations (students): {r['successfulStudents']}  (records: {r['registrations']})",
        f"[{ok(r['checks']['noOverbooking'])}] Overbooked seats       : {r['overbookedSeats']} "
        f"(across {r['coursesOverCapacity']} courses)",
        f"[{ok(r['checks']['noDuplicates'])}] Duplicate registrations: {r['duplicateRegistrations']}",
        f"[{ok(r['checks']['countersConsistent'])}] Counter mismatch       : {r['counterMismatch']} "
        "(|enrolled − record count|, summed across all courses)",
    ]
    if "k6" in r:
        lines.append(f"[{ok(r['checks']['k6MatchesDb'])}] k6 reported ok: {r['k6']['reportedRegistered']} "
                     f"(diff vs DB: {r['k6']['mismatch']:+d})")
    lines.append("RESULT: " + ("PASS" if all(r["checks"].values()) else "MISMATCH DETECTED"))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--settle", type=float, default=0, help="max seconds to wait for the queue to drain (Stage 3)")
    p.add_argument("--k6-summary", help="JSON summary file produced by k6 for cross-checking")
    p.add_argument("--out", help="write verification result to a JSON file")
    add_store_args(p)
    args = p.parse_args()

    store = make_store(args)
    result = compute(wait_and_snapshot(store, args.settle))
    if args.k6_summary:
        cross_check_k6(result, args.k6_summary)
    print(f"=== Verify: {store} ===")
    print(report(result))
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
