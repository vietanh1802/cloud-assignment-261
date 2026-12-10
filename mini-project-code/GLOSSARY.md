# Glossary

Thuật ngữ dùng chung trong code, web, README, report và slide.

## Ba thiết kế

| Thuật ngữ | Nghĩa |
|---|---|
| **Stage 1 – Naive** | Lambda đọc số chỗ rồi ghi, hai thao tác rời. Chạy song song thì lộ Overbooking. Code: `app/services/stage1/` |
| **Stage 2 – Atomic** | Lambda ghi thẳng vào DynamoDB bằng transaction có điều kiện. Burst dồn vào bảng provisioned không co giãn kịp, sinh viên nhận Failed. Code: `app/services/stage2/` |
| **Stage 3 – Buffered** | Thiết kế chính. Receiver nhận yêu cầu → SQS → worker (tối đa N) → transaction có điều kiện. Không Overbooking, không Failed; cái giá là chờ kết quả. Code: `app/services/stage3/` |
| **N** | Số worker Stage 3 chạy đồng thời tối đa (`max_concurrency` của SQS event source). Tham số CDK `-c n=`, mặc định 5 |

## Kết quả một yêu cầu đăng ký

| Thuật ngữ | Nghĩa | Trong API |
|---|---|---|
| **Accepted** | Stage 3 đã nhận yêu cầu, đưa vào hàng đợi, chưa có kết quả | `202`, `status: processing` |
| **Registered** | Đăng ký thành công, có bản ghi `Registration` | `status: ok` |
| **Rejected** | Bị từ chối đúng luật: lớp đầy hoặc đã đăng ký lớp đó trước đó | `status: full` / `duplicate` |
| **Failed** | Hệ thống không xử lý được yêu cầu (throttle, lỗi). Khác Rejected: Failed là lỗi của hệ thống | `5xx` (Stage 1, 2), `status: failed` (Stage 3) |
| **Overbooking** | Số chỗ vượt sĩ số: Σ max(0, số bản ghi `Registration` − capacity) mỗi lớp. Đếm bản ghi thật, không tin bộ đếm `enrolled` | |

## Thời gian

| Thuật ngữ | Nghĩa |
|---|---|
| **Accept latency** | Từ lúc gửi `POST /register` tới lúc nhận response (Stage 3: response `202`) |
| **Time to result** | Từ lúc bấm đăng ký tới lúc biết kết quả cuối (Registered hoặc Rejected). Stage 1, 2 bằng Accept latency; Stage 3 gồm cả thời gian nằm trong hàng đợi |

## Khác

| Thuật ngữ | Nghĩa |
|---|---|
| **Burst** | Rất nhiều yêu cầu đến trong vài giây, như lúc mở đợt đăng ký |
| **Đợt đăng ký (round)** | Khoảng thời gian admin mở cho sinh viên đăng ký (`Config.round`: `open` / `closed`) |
