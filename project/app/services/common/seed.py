"""Đưa dữ liệu của một stage về trạng thái đầu: 20 lớp C01–C20 × 50 chỗ, không có đăng ký."""

from common.aws import COURSES, REGISTRATIONS, REQUESTS, ddb

SUBJECTS = [
    "Điện toán đám mây", "Hệ điều hành", "Mạng máy tính", "Cơ sở dữ liệu", "Công nghệ phần mềm",
    "Cấu trúc dữ liệu và giải thuật", "Kiến trúc máy tính", "Trí tuệ nhân tạo", "Học máy", "An toàn thông tin",
    "Lập trình web", "Phân tích thiết kế giải thuật", "Hệ thống phân tán", "Xử lý ảnh", "Lập trình nâng cao",
    "Toán rời rạc", "Xác suất thống kê", "Nguyên lý ngôn ngữ lập trình", "Kiểm thử phần mềm", "Đồ hoạ máy tính",
]
INSTRUCTORS = ["Nguyễn Văn An", "Trần Thị Bình", "Lê Hoàng Cường", "Phạm Minh Dũng", "Võ Thị Hà"]
DAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6"]


def course_items(capacity=50):
    for i, name in enumerate(SUBJECTS):
        yield {"courseId": {"S": f"C{i + 1:02d}"}, "name": {"S": name},
               "instructor": {"S": INSTRUCTORS[i % 5]},
               "schedule": {"S": f"{DAYS[i % 5]}, tiết {1 + 3 * (i // 5 % 4)}-{3 + 3 * (i // 5 % 4)}"},
               "capacity": {"N": str(capacity)}, "enrolled": {"N": "0"}}


def clear(table, keys):
    kwargs = {"TableName": table, "ProjectionExpression": ", ".join(keys)}
    while True:
        page = ddb.scan(**kwargs)
        for it in page["Items"]:
            ddb.delete_item(TableName=table, Key={k: it[k] for k in keys})
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def reset(capacity=50, courses=COURSES, registrations=REGISTRATIONS, requests=REQUESTS):
    clear(registrations, ["studentId", "courseId"])
    if requests:
        clear(requests, ["requestId"])
    clear(courses, ["courseId"])  # cả lớp admin thêm, về đúng 20 lớp
    for item in course_items(capacity):
        ddb.put_item(TableName=courses, Item=item)
