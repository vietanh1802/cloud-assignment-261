# Demo observability của Khoa (S07, S23, S08, S13)

Môi trường riêng của Khoa, không phụ thuộc code hay stack của Nam/Việt Anh.

| | |
|---|---|
| Region | `us-east-1` |
| Stack | `SeminarKhoaAlarms` (tag `Project=cloud-261-seminar`, `Owner=khoa`) |
| Lambda | `seminar-khoa-demo` (Python 3.12, X-Ray active) |
| Log group | `/aws/lambda/seminar-khoa-demo`, giữ **7 ngày** |
| Dashboard | `SeminarKhoa` |
| Alarm | `seminar-khoa-demo-error-rate` → SNS → email (ALARM và OK) |

## Cấu trúc

```
app/handler.py         Lambda mẫu: công tắc ERROR_RATE, LATENCY_MS; log JSON
infra/app.py           CDK app (Lambda, log group, dashboard, alarm, SNS)
infra/slo.md           SLO, ngưỡng alarm và giải thích (S23)
scripts/               traffic / fault / reset / measure (S08)
scripts/runs.csv       kết quả 3 chu kỳ đo
scripts/mttd-results.md  cách tính và kết quả MTTD/MTTR
outputs.json           outputs của cdk deploy (tên tài nguyên)
evidence/              ảnh dashboard, email, alarm history, log đo
presentation/          deck, PDF, rehearsal.md (S13)
```

## Cài đặt

Cần Python 3.12, Node.js (để chạy `npx aws-cdk@2`), AWS CLI đã đăng nhập. `CDKToolkit` đã có sẵn ở us-east-1, không bootstrap lại.

```powershell
cd seminar/khoa
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:AWS_REGION = "us-east-1"; $env:AWS_DEFAULT_REGION = "us-east-1"
```

## Deploy

Email nhận cảnh báo truyền lúc deploy, **không ghi vào Git**:

```powershell
cd infra
npx aws-cdk@2 deploy SeminarKhoaAlarms -c alarmEmail=<email> --outputs-file ../outputs.json
```

Sau khi deploy, mở email *AWS Notification - Subscription Confirmation* và bấm **Confirm subscription**.

## Chạy

Các script đọc tên hàm/alarm từ `outputs.json` (hoặc truyền `--function-name`).

```powershell
cd scripts
python traffic.py --duration 120 --rate 2   # traffic bình thường
python fault.py --error-rate 1              # ca lỗi chắc chắn
python fault.py --latency-ms 1500           # ca chậm
python reset.py                             # về 0 lỗi / 0 ms
python measure.py --runs 3 --slow-seconds 180   # ca chậm + 3 chu kỳ đo TTD/TTR -> runs.csv
```

Log Insights, lọc request lỗi:

```
fields @timestamp, requestId, error_type, message, latency_ms
| filter status = "error"
| sort @timestamp desc
| limit 20
```

## Dọn dẹp

```powershell
cd infra
npx aws-cdk@2 destroy SeminarKhoaAlarms
```

- Log group, alarm, dashboard, SNS topic và subscription bị xóa cùng stack.
- **Giữ** stack `CDKToolkit` (dùng chung).
- Không đụng vào stack của người khác (`SeminarNamLogs`, `SeminarVietAnhTracing`).
