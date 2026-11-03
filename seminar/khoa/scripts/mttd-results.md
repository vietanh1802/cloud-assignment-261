# Kết quả đo thời gian phát hiện và khôi phục (S08)

Đo ngày 29/10/2026 trên stack `SeminarKhoaAlarms` (us-east-1), hàm `seminar-khoa-demo`, alarm `seminar-khoa-demo-error-rate`.
Script: [`measure.py`](measure.py) · dữ liệu thô: [`runs.csv`](runs.csv) · log chạy: [`../evidence/measure.log`](../evidence/measure.log) · alarm history: [`../evidence/alarm-history.json`](../evidence/alarm-history.json).

## Cách đo

- Traffic chạy liên tục **2 request/giây** suốt quá trình đo (tổng 2.092 request phía client; CloudWatch ghi nhận 2.077 Invocations trong khung 14:00–15:00 UTC).
- Mỗi chu kỳ: bình thường 90 giây → `ERROR_RATE=1` → chờ ALARM → `ERROR_RATE=0` → chờ OK.
- Công tắc được đổi bằng `update_function_configuration`, chỉ sửa `ERROR_RATE`, giữ nguyên biến khác, và chờ waiter `function_updated_v2` xong.

## Định nghĩa mốc (chốt trước khi tính trung bình)

| Mốc | Định nghĩa |
|---|---|
| `t_fault` | Lúc cập nhật cấu hình `ERROR_RATE=1` **đã hoàn tất** (waiter xong), tức là từ đây mọi request mới đều lỗi |
| `t_alarm` | Lúc alarm chuyển **OK → ALARM**, lấy từ alarm history (StateUpdate) |
| `t_reset` | Lúc cập nhật cấu hình `ERROR_RATE=0` đã hoàn tất |
| `t_ok` | Lúc alarm chuyển **ALARM → OK**, lấy từ alarm history |
| **TTD** | `t_alarm − t_fault` |
| **TTR** | `t_ok − t_reset` |

Thời điểm poll (`t_alarm_polled`, `t_ok_polled` trong CSV) chỉ dùng để đối chiếu: luôn trễ hơn history 1–5 giây do chu kỳ poll 5 giây.

Email SNS mang đúng thời điểm của history (ví dụ chu kỳ 2: email ALARM 14:21:26 UTC, email OK 14:23:26 UTC; ảnh trong `evidence/`).

## Kết quả (số đo thật)

| Lần | t_fault (UTC) | t_alarm (UTC) | TTD (giây) | t_reset (UTC) | t_ok (UTC) | TTR (giây) |
|---|---|---|---|---|---|---|
| 1 | 14:15:54 | 14:16:26 | 32 | 14:16:32 | 14:18:26 | 114 |
| 2 | 14:20:12 | 14:21:26 | 74 | 14:21:37 | 14:23:26 | 109 |
| 3 | 14:25:16 | 14:26:26 | 70 | 14:26:30 | 14:28:26 | 116 |
| **Trung bình** | | | **MTTD ≈ 58,7** | | | **MTTR ≈ 113,0** |

Cách tính: trung bình cộng 3 lần. MTTD = (32 + 74 + 70) / 3 = 58,7 giây; MTTR = (114 + 109 + 116) / 3 = 113,0 giây.

## Độ trễ do cơ chế quan sát

Cả MTTD và MTTR ở đây là độ trễ **của hệ thống giám sát**, chưa tính thời gian con người đọc email và xử lý.

1. **Datapoint 1 phút.** Metric Lambda được gom theo phút tròn (14:20:00–14:20:59). Lỗi xảy ra giữa phút nào thì phải chờ hết phút đó mới có datapoint.
2. **Alarm đánh giá theo chu kỳ cố định.** History cho thấy alarm này luôn đánh giá ở giây **:26** mỗi phút, và lần đánh giá ở hh:mm:26 dùng datapoint của phút trước (email chu kỳ 2: đánh giá 14:21:26 dùng datapoint 14:20:00 = 76%).
3. **Hệ quả cho TTD:** TTD ≈ (thời gian còn lại của phút đang lỗi) + ~26 giây, nên dao động khoảng **26–86 giây** tùy thời điểm gây lỗi rơi vào đâu trong phút. Đó là lý do lần 1 (gây lỗi lúc :54, chỉ còn 6 giây là hết phút) chỉ mất 32 giây, còn lần 2 và 3 (gây lỗi lúc :12 và :16) mất hơn 70 giây. Lần 1 vẫn kêu vì 6 giây lỗi ≈ 10% request của phút đó, vượt ngưỡng 1%.
4. **Hệ quả cho TTR:** phút chứa thời điểm reset vẫn còn request lỗi (từ đầu phút đến lúc reset), nên vẫn vượt ngưỡng; alarm phải chờ thêm **một phút sạch hoàn toàn** rồi mới về OK. Vì vậy TTR ≈ phần còn lại của phút + 60 giây + ~26 giây, khoảng **86–146 giây**; đo được 109–116 giây.
5. **Email SNS** đến gần như tức thì sau khi đổi trạng thái (thời điểm trong email trùng với history).

## Giới hạn

- Chỉ 3 lần đo, với một tốc độ traffic (2 req/s) và một cấu hình alarm (1 phút, 1/1 datapoint). Muốn TTD ngắn hơn phải dùng metric độ phân giải cao (10 giây) hoặc metric filter trên log, đổi lại tốn phí hơn.
- Đây là số đo thật của môi trường demo, không phải SLO cam kết. SLO minh họa xem [`../infra/slo.md`](../infra/slo.md).
