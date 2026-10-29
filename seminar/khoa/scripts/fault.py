"""Bật công tắc lỗi/chậm trên Lambda demo.

    python fault.py --error-rate 1          # lỗi chắc chắn
    python fault.py --latency-ms 1500       # chậm
"""

import argparse

from common import load_outputs, set_switches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--function-name", default=None)
    parser.add_argument("--error-rate", type=float, default=None)
    parser.add_argument("--latency-ms", type=int, default=None)
    args = parser.parse_args()
    if args.error_rate is None and args.latency_ms is None:
        parser.error("cần --error-rate hoặc --latency-ms")

    name = args.function_name or load_outputs()["FunctionName"]
    env = set_switches(name, args.error_rate, args.latency_ms)
    print(f"{name}: ERROR_RATE={env['ERROR_RATE']} LATENCY_MS={env['LATENCY_MS']}")


if __name__ == "__main__":
    main()
