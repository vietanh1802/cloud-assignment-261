# Phân tích kết quả đo (P37)

Notebook [analysis.ipynb](analysis.ipynb) đọc kết quả do [`loadtest/run.py`](../loadtest/README.md) tạo, vẽ biểu đồ so sánh 3 phiên bản và các mức N, và tính chi phí cho mỗi 10.000 lượt đăng ký.

| File | Việc |
|---|---|
| `analysis.ipynb` | Notebook chính: lỗi 5xx, vượt sĩ số/trùng, thời gian chờ, chọn N, hàng đợi theo thời gian, provisioned vs on-demand, chi phí |
| `results.py` | Đọc thư mục kết quả thành bảng pandas; bảng giá và công thức chi phí (`PRICES`, `cost_per_10k`) |
| `fetch_cloudwatch.py` | Lấy số Lambda, API Gateway, SQS, DynamoDB trong khung giờ mỗi lần đo, ghi `cloudwatch.json`; tên tài nguyên đọc từ output của stack |
| `make_fake_data.py` | Sinh 17 lần đo **giả** vào `data/fake/`, cùng định dạng thật |

## Cài đặt

```powershell
cd project/analysis
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Mở `analysis.ipynb` trong VS Code, chọn kernel `.venv`, bấm **Run All**.

## Đổi sang số liệu thật (P39)

1. Đo bằng `loadtest/run.py`, kết quả nằm trong `project/loadtest/results/`.
2. Sau khi đo ít nhất 3–5 phút và **trước khi destroy các stack**, lấy số CloudWatch (Lambda, HTTP API, SQS, bảng
   DynamoDB được đọc từ output của stack ghi trong `meta.json` của từng lần đo):
   ```powershell
   python fetch_cloudwatch.py "../loadtest/results/*"
   ```
3. Trong ô cấu hình đầu notebook, đặt `RESULTS_DIR = Path("../loadtest/results")` (hoặc biến môi trường `RESULTS_DIR`), kiểm tra `API_TYPE`, rồi **Run All**. Capacity của bảng lấy từ `meta.json`/`cloudwatch.json` của từng lần đo.

Thiếu `cloudwatch.json` thì notebook vẫn chạy, chỉ phần throttle và chi phí bị trống. Lần đo có `dropped_iterations > 0` (k6 thiếu VU) bị loại và được liệt kê ở đầu notebook.

Ảnh biểu đồ được lưu vào `figures/` (không đưa lên GitHub) để dùng cho báo cáo và slide.

## Lưu ý

- **`data/fake/` là số liệu giả**, chỉ để kiểm tra notebook. Notebook in cảnh báo khi đang dùng số liệu giả.
- Giá trong `results.PRICES` là giá niêm yết us-east-1, **không trừ free tier**, không tính EC2 chạy k6. Kiểm tra lại trên trang giá AWS trước khi nộp.
- Chi phí "mỗi 10.000 lượt" = quy đổi về 10.000 request `POST /register` (không phải 10.000 người được nhận).
