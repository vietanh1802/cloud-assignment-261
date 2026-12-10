"""Reset data to the initial state before each benchmark run: N courses × M seats, zero registrations.

    python seed.py --stack ProjectStage1                   # 20 courses × 50 seats, table names read from stack outputs
"""

import argparse

from store import add_store_args, make_store


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--courses", type=int, default=20)
    p.add_argument("--capacity", type=int, default=50)
    add_store_args(p)
    args = p.parse_args()

    store = make_store(args)
    store.reset(args.courses, args.capacity)
    print(f"Reset {store}: {args.courses} courses × {args.capacity} seats = "
          f"{args.courses * args.capacity} seats, 0 registrations")


if __name__ == "__main__":
    main()
