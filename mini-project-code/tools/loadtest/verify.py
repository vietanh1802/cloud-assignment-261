"""Kiểm tra kết quả sau khi đo: số đăng ký thành công, số chỗ vượt sĩ số, số đăng ký trùng.

    python verify.py --stack ProjectStage1
    python verify.py --stack ProjectStage3 --settle 60 --k6-summary k6-summary.json --out verify.json

Đếm theo **bản ghi đăng ký thật**, không tin bộ đếm `enrolled`: ở Stage 1, hai request
cùng ghi đè `enrolled = 49 + 1` nên bộ đếm vẫn báo 50, nhưng có 51 bản ghi.
"""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from store import add_store_args, make_store


def compute(snapshot):
    """Tính các chỉ số từ snapshot {"courses": [...], "registrations": [...]}."""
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
        "registrations": len(regs),  # số bản ghi = số chỗ đã bị chiếm
        "successfulStudents": len(pairs),  # số cặp (sinh viên, lớp) khác nhau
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
    """So số sinh viên k6 được báo "ok" với số có bản ghi trong DB."""
    metrics = json.loads(Path(summary_path).read_text(encoding="utf-8"))["metrics"]
    reported = int(metrics.get("out_registered", {}).get("values", {}).get("count", 0))
    result["k6"] = {"reportedRegistered": reported, "mismatch": reported - result["successfulStudents"]}
    result["checks"]["k6MatchesDb"] = reported == result["successfulStudents"]


def wait_and_snapshot(store, settle, interval=3):
    """Stage 3 có thể còn message trong hàng đợi: chờ tới khi số đăng ký ngừng đổi (tối đa `settle` giây)."""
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
    ok = lambda b: "OK " if b else "SAI"
    lines = [
        f"Lớp: {r['courses']} | tổng chỗ: {r['totalSeats']} | lớp đã đầy: {r['fullCourses']}",
        f"Đăng ký thành công (sinh viên): {r['successfulStudents']}  (bản ghi: {r['registrations']})",
        f"[{ok(r['checks']['noOverbooking'])}] Chỗ vượt sĩ số : {r['overbookedSeats']} "
        f"(ở {r['coursesOverCapacity']} lớp)",
        f"[{ok(r['checks']['noDuplicates'])}] Đăng ký trùng  : {r['duplicateRegistrations']}",
        f"[{ok(r['checks']['countersConsistent'])}] Lệch bộ đếm    : {r['counterMismatch']} "
        "(|enrolled − số bản ghi|, cộng mọi lớp)",
    ]
    if "k6" in r:
        lines.append(f"[{ok(r['checks']['k6MatchesDb'])}] k6 báo ok: {r['k6']['reportedRegistered']} "
                     f"(lệch so với DB: {r['k6']['mismatch']:+d})")
    lines.append("KẾT LUẬN: " + ("ĐÚNG" if all(r["checks"].values()) else "CÓ SAI LỆCH"))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--settle", type=float, default=0, help="chờ tối đa bao nhiêu giây cho hàng đợi xử lý xong (Stage 3)")
    p.add_argument("--k6-summary", help="file JSON do k6 ghi ra, để đối chiếu")
    p.add_argument("--out", help="ghi kết quả ra file JSON")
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
