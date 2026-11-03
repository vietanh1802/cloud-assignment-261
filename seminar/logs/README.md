# Seminar — phần logs (Nam)

Lambda `demo` ghi log JSON vào CloudWatch Logs, có 3 saved query Logs Insights, metric filter và alarm. Cùng handler chạy được ở local và gửi trace sang Jaeger.

Cần: AWS CLI, uv, Node.js, Docker. Chạy trong Git Bash.

## Deploy

```bash
export AWS_PROFILE=cloud261
uv sync
npx aws-cdk deploy
```

Stack `SeminarNamLogs`, region `us-east-1`.

## Demo

```bash
./hit.sh 10        # None = thành công
./set.sh 1 0       # ERROR_RATE=1
./hit.sh 3         # Unhandled = lỗi
./set.sh 0 1500    # LATENCY_MS=1500
./hit.sh 5
./set.sh 0 0
```

Trên console: CloudWatch → Logs Insights → Saved queries → `demo/*`. Alarm `demo-errors`.

## Test

```bash
uv run pytest
```

## Local + Jaeger

```bash
docker compose -f local/docker-compose.yml up -d
uv run python local/run_local.py 5
LATENCY_MS=1500 uv run python local/run_local.py 2
```

Mở http://localhost:16686, service `demo`.

So handler local với bản trên Lambda:

```bash
sha256sum app/handler.py
curl -s "$(aws lambda get-function --function-name demo --query Code.Location --output text)" -o deployed.zip
unzip -p deployed.zip handler.py | sha256sum
```

## Xoá

```bash
npx aws-cdk destroy
docker compose -f local/docker-compose.yml down
```
