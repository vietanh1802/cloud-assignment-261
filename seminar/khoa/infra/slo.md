# SLO và alarm của demo Khoa (S23)

Stack `SeminarKhoaAlarms` (us-east-1), hàm `seminar-khoa-demo`, alarm `seminar-khoa-demo-error-rate`.

## SLO (số minh họa, không phải cam kết thật)

| | |
|---|---|
| **SLI** | Tỉ lệ request thành công = `(Invocations − Errors) / Invocations` |
| **SLO** | **≥ 99%** request thành công trong **cửa sổ 5 phút** |
| **Error budget** | 1% số request trong cửa sổ. Ví dụ: 1.000 request → được phép tối đa 10 lỗi |

Một request được tính là lỗi khi Lambda kết thúc bằng exception (metric `Errors` của Lambda). Trong demo, công tắc `ERROR_RATE=1` làm mọi request raise `InjectedFault`.

## Cấu hình alarm

| Thuộc tính | Giá trị |
|---|---|
| Metric | Metric math `100 * Errors / Invocations` (tỉ lệ lỗi, %) |
| Chu kỳ (period) | 60 giây |
| Điều kiện | `> 1` (tỉ lệ lỗi vượt 1%), 1 trên 1 datapoint |
| Thiếu dữ liệu | `notBreaching` (không có traffic thì không coi là lỗi) |
| Hành động | SNS topic → email, cho cả trạng thái **ALARM** và **OK** |

Ngưỡng 1% lấy thẳng từ SLO: SLO cho phép tối đa 1% lỗi, nên mỗi phút tỉ lệ lỗi vượt 1% là đang tiêu ngân sách lỗi nhanh hơn mức SLO cho phép.

## Vì sao cửa sổ alarm (1 phút) khác cửa sổ SLO (5 phút)

Hai thứ này **không giống nhau**:

- **SLO** là mục tiêu đánh giá trên 5 phút: trong 5 phút, tổng số lỗi không quá 1% tổng request.
- **Alarm** đánh giá từng phút một. Chọn 1 phút để phát hiện nhanh trong demo: nếu chờ đủ 5 phút mới kết luận thì thời gian phát hiện (TTD) sẽ lên tới 5 phút trở lên, quá dài cho một buổi thuyết trình.

Hệ quả:
- Alarm có thể kêu dù cả cửa sổ 5 phút vẫn đạt SLO (ví dụ chỉ 1 phút có 2% lỗi, 4 phút còn lại 0%). Đây là cảnh báo **sớm**, không có nghĩa là SLO đã bị vi phạm.
- Ở production, cách làm phổ biến hơn là alarm theo *burn rate* (tốc độ tiêu ngân sách lỗi) trên nhiều cửa sổ, ví dụ cửa sổ ngắn để bắt sự cố nặng và cửa sổ dài để bắt lỗi rỉ rả. Demo chỉ dùng một cửa sổ để dễ quan sát.

## Kiểm chứng

- Email ALARM/OK và alarm history: thư mục [`../evidence/`](../evidence/).
- Thời gian phát hiện/khôi phục đo được: [`../scripts/mttd-results.md`](../scripts/mttd-results.md).

## Phân biệt số liệu

- **Số minh họa:** 99%, 5 phút, 1.000 request → 10 lỗi. Đây là ví dụ chung của nhóm.
- **Số đo thật:** chỉ những số trong `runs.csv`, `mttd-results.md` và ảnh trong `evidence/`.
