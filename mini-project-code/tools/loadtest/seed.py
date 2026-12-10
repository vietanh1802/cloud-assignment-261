"""Đưa dữ liệu về trạng thái đầu trước mỗi lần đo: N lớp × M chỗ, không có đăng ký nào.

    python seed.py --stack ProjectStage1                   # 20 lớp × 50 chỗ, tên bảng lấy từ output stack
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
    print(f"Đã reset {store}: {args.courses} lớp × {args.capacity} chỗ = "
          f"{args.courses * args.capacity} chỗ, 0 đăng ký")


if __name__ == "__main__":
    main()
