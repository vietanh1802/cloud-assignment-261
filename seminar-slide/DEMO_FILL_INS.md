# Những chỗ cần điền sau buổi tập demo

Các khung "ADD AFTER DEMO" và gạch cam trên slide là chỗ chờ bằng chứng thật. Mọi số liệu phải lấy từ lần chạy của nhóm. Kịch bản xem trong `DEMO_RUNBOOK.md`.

## Ảnh đặt vào `images/demo/`

Đặt ảnh đúng tên rồi chạy `build.ps1`, khung sẽ tự được thay bằng ảnh.

| Slide | Tên ảnh | Cần chụp |
|---|---|---|
| 29 | `baseline.png` | Application Signals, service payforadoption lúc bình thường: fault thấp, SLO đạt, thấy rõ khoảng thời gian |
| 30 | `alarm.png` | Email alarm từ SNS (hoặc alarm chuyển sang ALARM): tên alarm, thời điểm |
| 31 | `metrics.png` | Fault, latency, request của `POST /api/completeadoption`, kèm RDS `DatabaseConnections`; đánh dấu lúc bật công tắc |
| 32 | `trace.png` | Trace X-Ray của một request thanh toán lỗi: span petsite-net là cha, span payforadoption có lỗi |
| 33 | `logs.png` | Logs Insights lọc theo `trace_id` của trace trên, thấy `errorMode` và `degradation` |
| 34 | `cloudtrail.png` | CloudTrail Event history: `PutParameter`, tên tham số, user, thời điểm |
| 36 | `recovery.png` | Metric sau khi tắt công tắc: fault và latency về lại mức bình thường |

## Macro trong `results.tex`

| Macro | Ý nghĩa và cách lấy |
|---|---|
| `SloGoal`, `SloWindow` | Đã điền sẵn 99 và "1-hour rolling". Sửa nếu cấu hình trên console khác |
| `NormalRequests`, `IncidentRequests`, `RecoveredRequests` | Số request của `POST /api/completeadoption` trong từng pha (Application Signals) |
| `...Faults` | Tỉ lệ fault, đơn vị %. Pha sự cố dự kiến khoảng 70% theo code |
| `...Latency` | p99 latency, đơn vị ms (Application Signals) |
| `...DbConn` | Giá trị đỉnh của RDS `DatabaseConnections` trong từng pha |
| `...Slo` | SLO attainment (%) ở cuối từng pha |
| `InjectTime`, `RollbackTime` | Giờ UTC lúc chạy lệnh `true` / `false` (lấy từ terminal hoặc CloudTrail) |
| `AlarmTime` | Giờ UTC lúc email alarm về |
| `DetectionDelay` | `AlarmTime − InjectTime`, dạng m:ss |
| `RecoveredTime`, `RecoveryDelay` | Lúc fault về lại mức bình thường; `RecoveredTime − RollbackTime` |
| `IncidentTraceId`, `IncidentTraceMs`, `FailingSpan` | Trace đã chọn: ID theo dạng X-Ray, tổng thời gian (ms), tên span lỗi |
| `LogTraceId` | Cùng ID nhưng ở dạng 32 ký tự hex như trong log |
| `DegradationSeen` | Loại degradation thấy trong log của request đó, ví dụ `circuit breaker open` |
| `ChangeActor`, `ChangeEventTime` | User/role và thời điểm trong sự kiện CloudTrail. Có thể che bớt account ID |
| `EstimatedCost`, `RecordedCost` | USD, tính cho toàn bộ thời gian deployment tồn tại |

Escape `%`, `_`, `&` khi điền vào LaTeX (ví dụ `circuit\_breaker`). Không ghi thêm đơn vị vì slide đã có sẵn.

## Lưu ý khi đo

- Các tỉ lệ 20/20/30/30 và con số 70% là xác suất trong code, không phải kết quả đo. Slide 26 và 27 đã ghi rõ điều này.
- Detection delay và recovery delay chỉ là số đo của một lần chạy. Không gọi chúng là MTTD/MTTR trung bình.
- Sự kiện CloudTrail có thể hiện trễ khoảng 5 phút. Metric và alarm cũng trễ vài phút, tùy period đã cấu hình.
