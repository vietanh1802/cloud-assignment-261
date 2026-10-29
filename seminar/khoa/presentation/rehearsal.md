# Diễn tập phần của Khoa (S13)

- **Deck:** https://claude.ai/artifact/XG48fqVPA4RsDJHx3fZwLu (8 slide, 16:9, Arial; tải PDF/PPTX từ menu Share › Export)
- **PDF:** `presentation/seminar-khoa.pdf`
- **Clip demo (~2 phút):** _link_
- **Mục tiêu thời lượng:** 4 phút lý thuyết + 2 phút demo = 6 phút

## Kịch bản demo 2 phút

| Thời điểm | Làm gì | Nói gì |
|---|---|---|
| 0:00 | Mở dashboard `SeminarKhoa`, traffic đang chạy (`python traffic.py --duration 300`) | Hệ thống bình thường, tỉ lệ lỗi 0 |
| 0:15 | `python fault.py --error-rate 1` | Giả lập sự cố: mọi request đều lỗi |
| 0:30–1:00 | Chờ, chỉ vào biểu đồ Errors / error rate | Metric tăng, alarm đánh giá mỗi phút |
| ~1:00 | Mở email ALARM | Đây là lúc phát hiện (TTD) |
| 1:10 | `python reset.py` | Khắc phục |
| ~1:40 | Email OK, alarm về OK | Khôi phục (TTR) |
| 1:50 | CloudTrail: sự kiện `UpdateFunctionConfiguration` | Ai đã đổi cấu hình, lúc nào |

## Ghi nhận thời lượng

| Lần | Ngày giờ | Lý thuyết | Demo | Tổng | Cần sửa |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |

> Chi phí trên slide: phân biệt **ước tính** (tính từ số request × giá) với **đã ghi nhận** (Cost Explorer, tag `Project=cloud-261-seminar`).
