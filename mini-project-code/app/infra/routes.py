"""API Lambdas and routes. Shared by both CDK and the local server."""

# function name -> handler (under services/)
FUNCTIONS = {
    "stage1-courses": "common.courses.handler",
    "stage1-register": "stage1.register.handler",
    "stage2-courses": "common.courses.handler",
    "stage2-register": "stage2.register.handler",
    "stage3-courses": "common.courses.handler",
    "stage3-receiver": "stage3.receiver.handler",
    "stage3-test-register": "stage3.receiver.test_handler",
    "stage3-admin-round": "stage3.admin_round.handler",
    "stage3-admin-monitor": "stage3.admin_monitor.handler",
    "stage3-admin-courses": "stage3.admin_courses.handler",
    "stage3-admin-students": "stage3.admin_courses.students",
    "stage3-admin-failed": "stage3.admin_failed.handler",
    "stage3-test-failed": "stage3.admin_failed.test_handler",
    "stage3-status": "stage3.status.handler",
    "stage3-worker": "stage3.worker.handler",
    "stage3-my-registrations": "stage3.me.handler",
    "stage3-cancel": "stage3.me.cancel",
    "lab": "lab.handler.handler",
    "lab-reset": "lab.handler.reset_handler",
    "lab-simulate": "lab.simulate.handler",
    "lab-student": "lab.student.handler",
}

# Student routes (Stage 3, main system) at root, requiring a Cognito token.
# Test routes /test/<stage>/... for k6 and simulation: studentId in body, POST requires secret key (x-test-key header).
ROUTES = [
    ("GET", "/courses", "stage3-courses"),
    ("POST", "/register", "stage3-receiver"),
    ("GET", "/status/{requestId}", "stage3-status"),
    ("GET", "/me/registrations", "stage3-my-registrations"),
    ("DELETE", "/me/registrations/{courseId}", "stage3-cancel"),
    ("GET", "/test/stage1/courses", "stage1-courses"),
    ("POST", "/test/stage1/register", "stage1-register"),
    ("GET", "/test/stage2/courses", "stage2-courses"),
    ("POST", "/test/stage2/register", "stage2-register"),
    ("GET", "/test/stage3/courses", "stage3-courses"),
    ("POST", "/test/stage3/register", "stage3-test-register"),
    ("GET", "/test/stage3/status/{requestId}", "stage3-status"),
    # Demo Lab: admin-only (checked in handler), inspects and resets data across all three stages
    ("GET", "/lab/state", "lab"),
    ("POST", "/lab/reset", "lab"),
    ("GET", "/lab/compare", "lab"),
    ("POST", "/lab/simulate", "lab-simulate"),
    # Admin: requires a token in the admin group (checked in handler)
    ("GET", "/admin/round", "stage3-admin-round"),
    ("PUT", "/admin/round", "stage3-admin-round"),
    ("GET", "/admin/monitor", "stage3-admin-monitor"),
    ("GET", "/admin/courses", "stage3-admin-courses"),
    ("POST", "/admin/courses", "stage3-admin-courses"),
    ("PATCH", "/admin/courses", "stage3-admin-courses"),
    ("GET", "/admin/courses/{courseId}/students", "stage3-admin-students"),
    ("GET", "/admin/failed", "stage3-admin-failed"),
    ("POST", "/admin/failed/redrive", "stage3-admin-failed"),
    ("POST", "/test/stage3/failed", "stage3-test-failed"),
]


def needs_login(path):
    """All routes require a Cognito token (JWT authorizer), except /test/... routes (checked via secret key in handler)."""
    return not path.startswith("/test/")


def stage_of(function):
    return function.split("-")[0]
