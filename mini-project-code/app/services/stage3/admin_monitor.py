"""Admin: GET /admin/monitor, Stage 3 registration round metrics (auto-refreshed by the Monitor page).

Estimated time = queue length / processing rate over the last ~10 s (change in completed Request count
between polls; samples are kept in container memory).
"""

import os
import time

from common.api import FORBIDDEN, is_admin, response
from common.aws import COURSES, DLQ_URL, QUEUE_URL, REGISTRATIONS, REQUESTS
from common.metrics import course_stats, queue_length, request_totals

WINDOW = 10
REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
DASHBOARD_URL = (f"https://{REGION}.console.aws.amazon.com/cloudwatch/home?region={REGION}"
                 f"#dashboards/dashboard/{os.environ.get('DASHBOARD_NAME', 'project-261')}")
_samples = []  # (timestamp, completed Request count)


def processing_rate(done):
    now = time.time()
    _samples.append((now, done))
    _samples[:] = [x for x in _samples if now - x[0] <= WINDOW]
    t0, d0 = _samples[0]
    return max(0.0, (done - d0) / (now - t0)) if now - t0 >= 1 else None


def handler(event, context):
    if not is_admin(event):
        return FORBIDDEN
    stats = course_stats(COURSES, REGISTRATIONS)
    totals = request_totals(REQUESTS)
    queue = queue_length(QUEUE_URL)
    rate = processing_rate(totals["ok"] + totals["full"] + totals["duplicate"] + totals["failed"])
    eta = 0 if queue == 0 else round(queue / rate, 1) if rate else None
    return response(200, {
        **stats, "rejected": totals["full"] + totals["duplicate"],
        "failed": totals["failed"] + queue_length(DLQ_URL),  # DLQ: failed > 5 times, not yet redriven
        "queue": queue, "rate": rate and round(rate, 1), "eta": eta, "dashboardUrl": DASHBOARD_URL})
