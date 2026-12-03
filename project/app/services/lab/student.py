"""Lambda sinh viên ảo: gửi phần sinh viên của mình vào POST /test/<stage>/register trong khoảng 10 giây
kể từ mốc `start` chung.

Sinh viên thứ i (i = part, part + parts, ...) có MSSV <run><i>, đăng ký lớp C01..C<courses>. Chia thành
10 đợt, mỗi giây một đợt bấm cùng lúc; khoảng 10% bấm đúp (cùng requestId gửi 2 lần cùng lúc).
Mỗi sinh viên lấy kết quả tốt nhất trong các lần bấm. Cuối cùng cộng vào bản ghi mô phỏng:
Stage 1/2: Rejected (full, duplicate) và Failed (5xx, throttle, timeout);
Stage 3: chỉ Failed khi receiver không nhận (Rejected đã có trong bảng Requests).
"""

import json
import os
import random
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from lab.data import add_run

SECONDS = 10
TEST_KEY = os.environ.get("TEST_KEY", "")
BEST = ["ok", "processing", "duplicate", "full", "failed"]


def send(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", "x-test-key": TEST_KEY})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read()).get("status", "failed")
    except (urllib.error.URLError, OSError, ValueError):  # HTTPError (5xx, 429, 4xx) là URLError
        return "failed"


def handler(event, context):
    url = f"{event['url']}/test/{event['stage']}/register"
    mine = range(event["part"], event["students"], event["parts"])
    rng = random.Random(f"{event['run']}-{event['part']}")
    waves = [[] for _ in range(SECONDS)]
    for j, i in enumerate(mine):
        body = {"requestId": str(uuid.uuid4()), "studentId": f"{event['run']}{i:05d}",
                "courseId": f"C{(i // event['parts']) % event['courses'] + 1:02d}"}
        waves[j * SECONDS // len(mine)].append((body, 2 if rng.random() < 0.1 else 1))

    clicks = []  # mỗi sinh viên: các lần bấm
    begin = event["start"]  # mọi Lambda cùng mốc giờ mở đăng ký
    with ThreadPoolExecutor(50) as pool:
        for k, wave in enumerate(waves):
            time.sleep(max(0, begin + k - time.time()))
            clicks += [[pool.submit(send, url, body) for _ in range(n)] for body, n in wave]
        outcomes = [min((f.result() for f in fs), key=BEST.index) for fs in clicks]

    counts = {"failed": outcomes.count("failed")}
    if event["stage"] != "stage3":
        counts["rejected"] = outcomes.count("full") + outcomes.count("duplicate")
    add_run(event["stage"], **counts)
    return {"sent": len(outcomes), **counts}
