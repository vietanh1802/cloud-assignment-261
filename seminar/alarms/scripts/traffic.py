"""Bắn traffic vào Lambda demo.

    python traffic.py --duration 120 --rate 2
"""

import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from common import client, load_outputs

PAYLOAD = json.dumps({"itemId": "demo-001"}).encode()


class Traffic:
    """Gọi Lambda đồng bộ với tốc độ cố định; dùng được cả ở chế độ chạy ngầm."""

    def __init__(self, function_name, rate=2.0):
        self.function_name = function_name
        self.rate = rate
        self.ok = 0
        self.errors = 0
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._lambda = client("lambda")
        self._thread = None

    def _invoke(self):
        try:
            resp = self._lambda.invoke(FunctionName=self.function_name, Payload=PAYLOAD)
            failed = "FunctionError" in resp
        except Exception:
            failed = True
        with self._lock:
            if failed:
                self.errors += 1
            else:
                self.ok += 1

    def _loop(self):
        # Đủ luồng để request chậm (1,5 giây) không làm giảm tốc độ gửi.
        with ThreadPoolExecutor(max_workers=max(4, int(self.rate * 3))) as pool:
            while not self._stop.is_set():
                pool.submit(self._invoke)
                self._stop.wait(1 / self.rate)

    def start(self):
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--function-name", default=None)
    parser.add_argument("--duration", type=float, default=60, help="giây")
    parser.add_argument("--rate", type=float, default=2, help="request/giây")
    args = parser.parse_args()

    name = args.function_name or load_outputs()["FunctionName"]
    traffic = Traffic(name, args.rate).start()
    time.sleep(args.duration)
    traffic.stop()
    print(f"{name}: ok={traffic.ok} error={traffic.errors}")


if __name__ == "__main__":
    main()
