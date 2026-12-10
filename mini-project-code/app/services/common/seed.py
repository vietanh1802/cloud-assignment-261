"""Reset a stage's data to its initial state: 20 classes C01-C20 x 50 seats, zero registrations."""

import time

from botocore.exceptions import ClientError

from common.aws import COURSES, REGISTRATIONS, REQUESTS, ddb

SUBJECTS = [
    "Cloud Computing", "Operating Systems", "Computer Networks", "Databases", "Software Engineering",
    "Data Structures and Algorithms", "Computer Architecture", "Artificial Intelligence", "Machine Learning",
    "Information Security", "Web Programming", "Algorithm Design and Analysis", "Distributed Systems",
    "Image Processing", "Advanced Programming", "Discrete Mathematics", "Probability and Statistics",
    "Programming Languages", "Software Testing", "Computer Graphics",
]
INSTRUCTORS = ["Dr. An Nguyen", "Dr. Binh Tran", "Dr. Cuong Le", "Dr. Dung Pham", "Dr. Ha Vo"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def course_items(capacity=50):
    for i, name in enumerate(SUBJECTS):
        yield {"courseId": {"S": f"C{i + 1:02d}"}, "name": {"S": name},
               "instructor": {"S": INSTRUCTORS[i % 5]},
               "schedule": {"S": f"{DAYS[i % 5]}, periods {1 + 3 * (i // 5 % 4)}-{3 + 3 * (i // 5 % 4)}"},
               "capacity": {"N": str(capacity)}, "enrolled": {"N": "0"}}


def patient(call, **kwargs):
    """Provisioned tables (Stage 1, 2) throttle on bulk deletes: sleep and retry until succeeding."""
    while True:
        try:
            return call(**kwargs)
        except ClientError as e:
            if e.response["Error"]["Code"] not in ("ProvisionedThroughputExceededException", "ThrottlingException"):
                raise
            time.sleep(1)


def clear(table, keys):
    kwargs = {"TableName": table, "ProjectionExpression": ", ".join(keys), "Limit": 500}
    while True:
        page = patient(ddb.scan, **kwargs)
        items = [{"DeleteRequest": {"Key": {k: it[k] for k in keys}}} for it in page["Items"]]
        for i in range(0, len(items), 25):
            batch = items[i:i + 25]
            while batch:
                r = patient(ddb.batch_write_item, RequestItems={table: batch})
                batch = r.get("UnprocessedItems", {}).get(table, [])
                if batch:
                    time.sleep(1)
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def reset(capacity=50, courses=COURSES, registrations=REGISTRATIONS, requests=REQUESTS):
    clear(registrations, ["studentId", "courseId"])
    if requests:
        clear(requests, ["requestId"])
    clear(courses, ["courseId"])  # also removes admin-added classes, restoring exactly 20 classes
    for item in course_items(capacity):
        ddb.put_item(TableName=courses, Item=item)
