# Kịch bản video mini-project (#117)

Tổng thời lượng dự kiến: khoảng 11 phút 30 giây (yêu cầu 10–12 phút). Số slide theo `slides/` (17 slide). Cột "Lời nói" hiện mới ghi ý chính; người viết #117 viết thành câu nói hoàn chỉnh, đọc trôi trong đúng thời lượng.

## Chuẩn bị trước khi quay

- Deploy theo `project/README.md` (nhánh `final-mini-project`), mất khoảng 15 phút. Quay xong thì `cdk destroy --all`.
- Demo Lab: bấm Reset cả 3 stage, chờ về 20 × 50.
- Mở sẵn các tab: tab ẩn danh đăng nhập `sv001`; tab đăng nhập `admin` (trang Đợt đăng ký, Theo dõi, Demo Lab); CloudWatch dashboard `project-261`.
- Che account ID nếu nó hiện trên màn hình (URL Cognito, góc phải console AWS).

## Kịch bản

| # | Đoạn | Thời lượng | Trên màn hình | Lời nói (ý chính) |
|---|---|---|---|---|
| 1 | Mở đầu | 0:15 | Slide 1 | Giới thiệu nhóm và đề tài. |
| 2 | Bài toán | 0:35 | Slide 2 | Mở đăng ký: 10.000 lượt trong 10 giây. Hai sự cố: sập và sai sĩ số. |
| 3 | Ba vấn đề | 0:35 | Slide 3 | Muốn co giãn được phải giải 3 vấn đề. Ba stage, mỗi stage sửa lỗi của stage trước. |
| 4 | Vấn đề 1 | 0:30 | Slide 4 | Serverless tự thêm, bớt tài nguyên. Nhưng tầng phía sau có thể không co giãn kịp. |
| 5 | Stage 1 hỏng | 0:40 | Slide 5 | Đọc rồi ghi: hai request cùng thấy còn chỗ → 51/50. |
| 6 | Khắc phục | 0:35 | Slide 6 | Một transaction có điều kiện: kiểm và ghi trong một bước; bấm đúp vẫn một đăng ký. |
| 7 | Stage 2 hỏng | 0:40 | Slide 7 | Đúng nhưng ghi thẳng: bảng bị throttle → Lambda chậm → Lambda bị throttle → lỗi. |
| 8 | Khắc phục | 0:40 | Slide 8 | Hàng đợi SQS giữ burst, N worker ghi vừa sức bảng; sinh viên nhận 202 ngay. |
| 9 | Kiến trúc cuối | 0:30 | Slide 9 | Đi nhanh qua sơ đồ; một lệnh deploy, một lệnh destroy. |
| 10 | Demo: sinh viên | 0:50 | Web, tab `sv001` | Đăng nhập, xem lớp, lọc còn chỗ, đăng ký → Đang xử lý → Đã đăng ký; Môn của tôi; huỷ. |
| 11 | Demo: phòng đào tạo | 0:35 | Web, tab `admin` | Đợt đăng ký (mở/đóng), Quản lý lớp, xuất CSV. |
| 12 | Demo Lab: Stage 1 | 0:40 | Demo Lab, Stage 1 | Mô phỏng 5.000 sinh viên → các lớp vượt sĩ số, tô đỏ. |
| 13 | Demo Lab: Stage 2 | 0:40 | Demo Lab, Stage 2; dashboard | Mô phỏng → nhiều Failed; dashboard thấy DynamoDB throttle. |
| 14 | Demo Lab: Stage 3 | 0:50 | Demo Lab, Stage 3; trang Theo dõi; dashboard | Mô phỏng → hàng đợi phình rồi rút; mọi lớp đúng 50/50; dashboard thấy worker giới hạn N. |
| 15 | Bảng so sánh | 0:25 | Demo Lab, bảng so sánh | Tóm tắt ba stage trong một khung hình. |
| 16 | Kết quả demo | 0:15 | Slide 11 | Số vừa chạy (ghi rõ đây là số mô phỏng). |
| 17 | Kết quả đo: lỗi | 0:25 | Slide 12 | 17 lần đo trên AWS: ở 10k, Stage 2 lỗi 61,6%, Stage 3 ≤ 0,01%. |
| 18 | Kết quả đo: sĩ số | 0:25 | Slide 13 | Stage 1 vượt 6.662 chỗ ở 10k; Stage 2, 3 luôn 0. |
| 19 | Cái giá | 0:25 | Slide 14 | Stage 3 phải chờ: p95 103 s (5k); chọn N = 5. |
| 20 | Công suất và chi phí | 0:25 | Slide 15 | On-demand thì Stage 2 hết lỗi ở 5k; hàng đợi cần nhất khi phía sau không co giãn kịp. |
| 21 | Kết luận | 0:25 | Slide 16 | Ba bài học ứng với ba vấn đề. |
| 22 | Kết thúc | 0:05 | Slide 17 | Cảm ơn. |

Tổng: khoảng 11:30. Slide 10 (ảnh app) không cần chiếu khi quay, vì đoạn 10–15 đã demo trực tiếp.
