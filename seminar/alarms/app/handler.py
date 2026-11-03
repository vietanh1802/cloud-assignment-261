"""Lambda mẫu cho demo seminar của Khoa (S07).

Hai công tắc qua biến môi trường:
- ERROR_RATE: xác suất request lỗi, từ 0 đến 1 (1 = lỗi chắc chắn).
- LATENCY_MS: độ trễ nhân tạo, tính bằng mili giây.

Request lỗi sẽ raise exception để metric Errors của Lambda tăng
(chỉ trả về status=error thì Lambda vẫn tính là thành công).
"""

import json
import os
import random
import time
from datetime import datetime, timezone


class InjectedFault(Exception):
    """Lỗi cố ý do công tắc ERROR_RATE gây ra."""


def _log(**fields):
    print(json.dumps(fields, ensure_ascii=False))


def handler(event, context):
    started = time.perf_counter()
    error_rate = float(os.environ.get("ERROR_RATE", "0"))
    latency_ms = int(os.environ.get("LATENCY_MS", "0"))
    item_id = (event or {}).get("itemId", "demo-001")

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "requestId": context.aws_request_id,
        "traceId": os.environ.get("_X_AMZN_TRACE_ID", ""),
        "itemId": item_id,
    }

    if latency_ms > 0:
        time.sleep(latency_ms / 1000)

    if random.random() < error_rate:
        _log(
            **record,
            status="error",
            latency_ms=round((time.perf_counter() - started) * 1000),
            error_type="InjectedFault",
            message=f"Injected fault (ERROR_RATE={error_rate})",
        )
        raise InjectedFault(f"Injected fault for {item_id}")

    _log(
        **record,
        status="ok",
        latency_ms=round((time.perf_counter() - started) * 1000),
        error_type="",
        message="processed",
    )
    return {"itemId": item_id, "status": "ok"}
