"""Virtual-student Lambda: sends its slice of students to POST /test/<stage>/register over 10 seconds
starting at the shared `start` timestamp.

Student i (i = part, part + parts, ...) uses ID <run><i> and registers for classes C01..C<courses>. Split into
10 waves, one per second firing simultaneously; ~10% double-click (same requestId sent twice concurrently).
Each student keeps the best outcome across clicks. Finally, counts are added to the simulation record:
Stage 1/2: Rejected (full, duplicate) and Failed (5xx, throttle, timeout);
Stage 3: Failed only when the receiver rejects/fails (Rejected is already tracked in the Requests table).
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
    except (urllib.error.URLError, OSError, ValueError):  # HTTPError (5xx, 429, 4xx) is a subclass of URLError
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

    clicks = []  # per student: list of click futures
    begin = event["start"]  # shared registration opening timestamp across all Lambdas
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
