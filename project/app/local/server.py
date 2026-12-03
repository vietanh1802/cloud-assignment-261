"""Server ở máy: chạy chính các handler Lambda trong services/, DynamoDB và SQS giả lập bằng moto.

    python local/server.py                  # API http://127.0.0.1:8000, web http://127.0.0.1:8001
    python local/server.py --n 5 --port 8000 --web-port 8001

Route lấy từ infra/routes.py như trên AWS. Mỗi function được import riêng với biến môi trường của stage
mình (giống mỗi Lambda một container). Worker Stage 3 chạy N luồng, lấy message khi hàng đợi có.
Token: JWT không ký, server chỉ đọc claims rồi đưa vào requestContext như JWT authorizer;
route cần đăng nhập mà không có token thì trả 401 như API Gateway.
Biến môi trường ROUND_CACHE_SECONDS (mặc định 5): thời gian receiver cache cờ đợt đăng ký.
"""

import argparse
import base64
import functools
import importlib
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP / "services"), str(APP / "infra")]

os.environ.update(AWS_DEFAULT_REGION="us-east-1", AWS_ACCESS_KEY_ID="local", AWS_SECRET_ACCESS_KEY="local")
os.environ.pop("AWS_PROFILE", None)
os.environ.pop("AWS_ENDPOINT_URL", None)

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402
from moto.core.botocore_stubber import BotocoreStubber  # noqa: E402

from routes import FUNCTIONS, ROUTES, needs_login, stage_of  # noqa: E402

PACKAGES = ("common", "stage1", "stage2", "stage3", "lab")

# moto không an toàn khi nhiều luồng cùng gọi (mất message SQS, lỗi "changed size during iteration"):
# cho mọi lời gọi AWS chạy lần lượt, như một dịch vụ ngoài trả lời từng request.
_moto_lock = threading.RLock()
_process_request = BotocoreStubber.process_request


def _serial_process_request(self, request):
    with _moto_lock:
        return _process_request(self, request)


BotocoreStubber.process_request = _serial_process_request


def create_resources():
    ddb, sqs = boto3.client("dynamodb"), boto3.client("sqs")

    def table(name, *keys):
        ddb.create_table(
            TableName=name, BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k in keys],
            KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in zip(keys, ("HASH", "RANGE"))])
        return name

    envs = {}
    for stage in ("stage1", "stage2", "stage3"):
        envs[stage] = {"COURSES_TABLE": table(f"{stage}-courses", "courseId"),
                       "REGISTRATIONS_TABLE": table(f"{stage}-registrations", "studentId", "courseId")}
    dlq = sqs.create_queue(QueueName="stage3-dlq")["QueueUrl"]
    dlq_arn = sqs.get_queue_attributes(QueueUrl=dlq, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    queue = sqs.create_queue(QueueName="stage3-register", Attributes={
        "VisibilityTimeout": "180",
        "RedrivePolicy": json.dumps({"deadLetterTargetArn": dlq_arn, "maxReceiveCount": "5"})})["QueueUrl"]
    envs["stage3"].update(REQUESTS_TABLE=table("stage3-requests", "requestId"), QUEUE_URL=queue,
                          CONFIG_TABLE=table("stage3-config", "key"))
    # Demo Lab đọc bảng của cả ba stage: STAGE1_COURSES_TABLE, ..., STAGE3_QUEUE_URL
    envs["lab"] = {f"{s.upper()}_{k}": v for s, e in envs.items() for k, v in e.items()}
    envs["lab"].update(STAGE3_DLQ_URL=dlq, LAB_TABLE=envs["stage3"]["CONFIG_TABLE"])
    for env in envs.values():
        env["TEST_KEY"] = os.environ.get("TEST_KEY", "local")
    return envs


def load(handler, env):
    """Import handler như một Lambda riêng: module của services/ được nạp lại với env của stage."""
    def forget():
        for name in [m for m in sys.modules if m.split(".")[0] in PACKAGES]:
            del sys.modules[name]

    saved = dict(os.environ)
    forget()
    os.environ.update(env)
    module, fn = handler.rsplit(".", 1)
    f = getattr(importlib.import_module(module), fn)
    forget()
    os.environ.clear()
    os.environ.update(saved)
    return f


def run_worker(fn, queue_url):
    sqs = boto3.client("sqs")
    while True:
        # Không long poll: lời gọi giữ khoá của moto suốt thời gian chờ.
        msgs = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=0,
                                   AttributeNames=["All"]).get("Messages", [])
        if not msgs:
            time.sleep(0.1)
            continue
        records = [{"messageId": m["MessageId"], "receiptHandle": m["ReceiptHandle"], "body": m["Body"],
                    "attributes": m.get("Attributes", {})} for m in msgs]
        try:
            failed = {f["itemIdentifier"] for f in fn({"Records": records}, None)["batchItemFailures"]}
        except Exception as e:
            print("worker lỗi:", repr(e), flush=True)
            continue
        for m in msgs:
            if m["MessageId"] not in failed:
                sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=m["ReceiptHandle"])


def compile_routes(functions):
    table = []
    for method, path, name in ROUTES:
        pattern = "^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", path) + "$"
        table.append((method, re.compile(pattern), path, functions[name]))
    return table


def claims_from(auth):
    try:
        payload = auth.split()[1].split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        return None


def make_api(routes):
    class Api(BaseHTTPRequestHandler):
        def cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "content-type,authorization,x-test-key")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,PATCH,DELETE,OPTIONS")

        def do_OPTIONS(self):
            self.send_response(204)
            self.cors()
            self.end_headers()

        def handle_api(self):
            url = urlsplit(self.path)
            for method, pattern, path, fn in routes:
                m = pattern.match(url.path)
                if m and method == self.command:
                    break
            else:
                return self.reply(404, {"Content-Type": "application/json"}, '{"message":"Not Found"}')
            length = int(self.headers.get("Content-Length") or 0)
            headers = {k.lower(): v for k, v in self.headers.items()}
            event = {
                "version": "2.0", "routeKey": f"{method} {path}", "rawPath": url.path,
                "rawQueryString": url.query, "headers": headers,
                "queryStringParameters": dict(parse_qsl(url.query)) or None,
                "pathParameters": m.groupdict() or None,
                "body": self.rfile.read(length).decode() if length else None, "isBase64Encoded": False,
                "requestContext": {"http": {"method": method, "path": url.path}},
            }
            claims = claims_from(headers.get("authorization", ""))
            if needs_login(path):
                if not claims:
                    return self.reply(401, {"Content-Type": "application/json"}, '{"message":"Unauthorized"}')
                event["requestContext"]["authorizer"] = {"jwt": {"claims": claims}}
            try:
                res = fn(event, None)
            except Exception as e:
                print("handler lỗi:", repr(e), flush=True)
                return self.reply(500, {"Content-Type": "application/json"}, '{"message":"Internal Server Error"}')
            self.reply(res.get("statusCode", 200), res.get("headers", {}), res.get("body", ""))

        def reply(self, code, headers, body):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            for k, v in headers.items():
                self.send_header(k, v)
            self.cors()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_api

        def log_message(self, *args):
            pass

    return Api


def make_web(api_url):
    class Web(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] == "/config.js":
                data = f'window.API_URL = "{api_url}";\n'.encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                return self.wfile.write(data)
            super().do_GET()

        def log_message(self, *args):
            pass

    return functools.partial(Web, directory=str(APP / "web"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--web-port", type=int, default=8001)
    p.add_argument("--n", type=int, default=5, help="số worker Stage 3 chạy đồng thời")
    args = p.parse_args()

    mock_aws().start()
    envs = create_resources()
    for stage in ("stage1", "stage2", "stage3"):
        load("common.seed.reset", envs[stage])()
    functions = {name: load(handler, envs[stage_of(name)]) for name, handler in FUNCTIONS.items()}
    for _ in range(args.n):
        threading.Thread(target=run_worker, args=(functions["stage3-worker"], envs["stage3"]["QUEUE_URL"]),
                         daemon=True).start()

    ThreadingHTTPServer.request_queue_size = 128  # burst nhiều kết nối cùng lúc (mặc định 5 thì bị từ chối)
    api = ThreadingHTTPServer(("127.0.0.1", args.port), make_api(compile_routes(functions)))
    web = ThreadingHTTPServer(("127.0.0.1", args.web_port), make_web(f"http://127.0.0.1:{args.port}"))
    threading.Thread(target=web.serve_forever, daemon=True).start()
    print(f"API http://127.0.0.1:{args.port}  web http://127.0.0.1:{args.web_port}  N={args.n}", flush=True)
    try:
        api.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
