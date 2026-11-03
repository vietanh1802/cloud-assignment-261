"""Đưa Lambda demo về trạng thái bình thường: ERROR_RATE=0, LATENCY_MS=0.

    python reset.py
"""

import argparse

from common import load_outputs, set_switches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--function-name", default=None)
    args = parser.parse_args()

    name = args.function_name or load_outputs()["FunctionName"]
    env = set_switches(name, error_rate=0, latency_ms=0)
    print(f"{name}: ERROR_RATE={env['ERROR_RATE']} LATENCY_MS={env['LATENCY_MS']}")


if __name__ == "__main__":
    main()
