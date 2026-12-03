"""Lambda và route của API. CDK và server ở máy cùng đọc file này."""

# tên function -> handler (trong thư mục services/)
FUNCTIONS = {
    "stage1-courses": "common.courses.handler",
    "stage1-register": "stage1.register.handler",
    "stage2-courses": "common.courses.handler",
    "stage2-register": "stage2.register.handler",
    "stage3-courses": "common.courses.handler",
    "stage3-receiver": "stage3.receiver.handler",
    "stage3-status": "stage3.status.handler",
    "stage3-worker": "stage3.worker.handler",
}

# Stage 3 là hệ thống chính nên nằm ở gốc; Stage 1, 2 dưới /stage1, /stage2.
ROUTES = [
    ("GET", "/stage1/courses", "stage1-courses"),
    ("POST", "/stage1/register", "stage1-register"),
    ("GET", "/stage2/courses", "stage2-courses"),
    ("POST", "/stage2/register", "stage2-register"),
    ("GET", "/courses", "stage3-courses"),
    ("POST", "/register", "stage3-receiver"),
    ("GET", "/status/{requestId}", "stage3-status"),
]


def stage_of(function):
    return function.split("-")[0]
