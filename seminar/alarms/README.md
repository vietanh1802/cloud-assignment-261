# Seminar: metrics, dashboard và alarm (Khoa)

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
scripts/               traffic / fault / reset / measure / export_widgets
```

Các file sinh ra khi chạy không được commit (đã có trong `.gitignore`): `outputs.json` (output của `cdk deploy`), `scripts/runs.csv` (kết quả đo), `evidence/` (ảnh dashboard do `export_widgets.py` xuất ra).

## SLO và alarm

SLO dưới đây là số minh họa cho demo, không phải cam kết thật.

| | |
|---|---|
| **SLI** | Tỉ lệ request thành công = `(Invocations − Errors) / Invocations` |
| **SLO** | **≥ 99%** request thành công trong **cửa sổ 5 phút** |
| **Error budget** | 1% số request trong cửa sổ. Ví dụ: 1.000 request → được phép tối đa 10 lỗi |

Một request được tính là lỗi khi Lambda kết thúc bằng exception (metric `Errors` của Lambda). Công tắc `ERROR_RATE=1` làm mọi request raise `InjectedFault`.

| Thuộc tính alarm | Giá trị |
|---|---|
| Metric | Metric math `100 * Errors / Invocations` (tỉ lệ lỗi, %) |
| Chu kỳ (period) | 60 giây |
| Điều kiện | `> 1` (tỉ lệ lỗi vượt 1%), 1 trên 1 datapoint |
| Thiếu dữ liệu | `notBreaching` (không có traffic thì không coi là lỗi) |
| Hành động | SNS topic → email, cho cả trạng thái **ALARM** và **OK** |

Ngưỡng 1% lấy thẳng từ SLO. Alarm đánh giá từng phút (khác cửa sổ SLO 5 phút) để phát hiện nhanh trong demo, nên alarm có thể kêu dù cả cửa sổ 5 phút vẫn đạt SLO: đó là cảnh báo sớm, không có nghĩa SLO đã bị vi phạm. Ở production thường dùng alarm theo *burn rate* trên nhiều cửa sổ.

## Cài đặt

Cần Python 3.12, Node.js (để chạy `npx aws-cdk@2`), AWS CLI đã đăng nhập. `CDKToolkit` đã có sẵn ở us-east-1, không bootstrap lại.

```powershell
cd seminar/alarms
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
python measure.py --runs 3 --slow-seconds 180   # ca chậm + 3 chu kỳ đo TTD/TTR -> runs.csv (không commit)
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
