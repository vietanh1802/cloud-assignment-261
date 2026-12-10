# Seminar: theory and one PetAdoptions demo

Slide tiếng Anh, LaTeX Beamer 16:9. Giữ theme Madrid, màu xanh, font và ảnh nền HCMUT. Lý thuyết dựa trên bài L16 của David Eyers, có ghi nguồn và giấy phép.

- PDF mới: `seminar-preview.pdf`.
- 37 trang trong bản build hiện tại (gồm bìa, 5 trang chuyển section và Q&A).
- Source: `main.tex`; thông tin nhóm và học kỳ: `info.tex`.

## Build

Windows PowerShell: `.\build.ps1`. Hoặc compile `main.tex` bằng XeLaTeX hai lần. Overleaf: nén cả thư mục `seminar-slides/` thành zip rồi upload, chọn compiler XeLaTeX và main document `main.tex`. Output build nằm trong `build-redesign/` và không đưa lên git.

## Các section

Trang Outline tổng ở slide 2. Mỗi section có trang chuyển riêng, sinh tự động bằng `\AtBeginSection` trong `main.tex`:

1. Introduction: trang chuyển 3.
2. Telemetry Signals: trang chuyển 8.
3. OpenTelemetry and Reliability: trang chuyển 17.
4. Demo: PetAdoptions on AWS: trang chuyển 22, nội dung 23–33.
5. Conclusion: trang chuyển 34.

Slide 4 dẫn dắt vấn đề: hệ thống đang chạy chưa bảo đảm kết quả đúng, phản hồi nhanh hoặc sử dụng tài nguyên hiệu quả. Slide 5 theo cấu trúc slide 4 của L16: định nghĩa Observability và luồng Telemetry → Observability → Action.

Slide 7 chỉ giới thiệu ba trụ cột. Phần 2 giải thích lần lượt: Metrics (9), Metric Types (10), Latency Distributions (11), Logs (12), Structured Logs (13), Traces and Spans (14), Reading a Trace (15), Trace Context (16). Slide 14 minh họa quan hệ giữa trace và span; slide 15 hướng dẫn đọc thời gian trên biểu đồ waterfall.

Ảnh và biểu đồ ở `images/part2/`: hai minh họa khái niệm được tạo bằng image_gen, ba biểu đồ được tạo bằng Matplotlib từ số liệu minh họa. Prompt gốc và script tạo biểu đồ được lưu cùng thư mục. Đây không phải bằng chứng từ demo.

## Điền sau demo

- `results.tex`: các macro để trống cho kết quả thật (SLO 99%, cửa sổ 1 giờ đã điền sẵn).
- `images/demo/`: đặt 7 ảnh đúng tên để tự thay khung ADD AFTER DEMO.
- `DEMO_FILL_INS.md`: ảnh và cách đo từng chỉ số.
- `DEMO_RUNBOOK.md`: kịch bản, chuẩn bị revision, phân vai và thời lượng.
- `SPEAKER_NOTES.md`: lời dẫn tiếng Anh từng trang, sinh lại từ `\note{}` trong source bằng lệnh `python gen_notes.py .` (chạy trong thư mục này).
- `SOURCES.md`: nguồn L16, giấy phép và source PetAdoptions ghim commit.

## Sửa nội dung

Sửa các file `content/00-...`, `01-...` được input trong `main.tex`. Các bản cũ, file nháp và bản backup chỉ lưu trên máy Việt Anh, không đưa lên GitHub.

Kịch bản demo: bật error mode của `payforadoption-go` bằng SSM `/petstore/errormode1`. Không sửa code, không deploy lại. Điều tra theo chuỗi alarm SLO → metrics → trace → logs → CloudTrail, sau đó tắt công tắc và kiểm chứng SLI hồi phục.

Trước khi nộp: thay ảnh và số liệu bằng kết quả thật. Các tỉ lệ 20/20/30/30 và 70% là xác suất trong code, không phải kết quả đo.
