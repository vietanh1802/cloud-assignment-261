# Load test

Công cụ đo kế thừa từ pre-work: k6 giả lập "mở đăng ký", `seed.py` đưa bảng về 20 lớp × 50 chỗ, `verify.py` đếm bản ghi đăng ký thật để tìm Overbooking.

| File | Việc |
|---|---|
| `k6/register.js` | `STUDENTS` sinh viên ảo bấm trong 10 giây, `requestId` ngẫu nhiên, khoảng 10% bấm đúp; Stage 3 hỏi `/status` |
| `seed.py` | Reset bảng của một stage (tên bảng lấy từ output stack) |
| `verify.py` | Đếm Registered, chỗ vượt sĩ số (Overbooking), đăng ký trùng; đối chiếu với k6 |
| `store.py` | Đọc/ghi bảng DynamoDB cho seed và verify |

Cần Python 3.12, `boto3`, AWS CLI đã đăng nhập, và [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/).

```powershell
cd project/tools/loadtest
python seed.py --stack ProjectStage1
k6 run -e BASE_URL=<ApiUrl>stage1 -e STUDENTS=1000 k6/register.js
python verify.py --stack ProjectStage1 --k6-summary k6-summary.json
```

k6 gửi `studentId` trong body nên chỉ chạy được với route nhận `studentId` từ body (Stage 1, 2 hiện tại; route kiểm thử khi có).

## Tham số k6 (`-e TÊN=giá trị`)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `BASE_URL` | `http://127.0.0.1:8000` | Địa chỉ API của stage |
| `STUDENTS` | `1000` | Số sinh viên ảo |
| `DURATION` | `10s` | Khoảng thời gian sinh viên bấm |
| `DOUBLE_CLICK` | `0.1` | Tỉ lệ bấm 2 lần cùng lúc (cùng `requestId`) |
| `POLL_INTERVAL` / `POLL_TIMEOUT` | `1` / `60` giây | Stage 3: chu kỳ hỏi `/status` và thời gian chờ tối đa |
| `PRE_VUS` | `= STUDENTS` | Số VU cấp sẵn |
| `SUMMARY_PATH` | `k6-summary.json` | File JSON kết quả |

Stage 3 cần khoảng 1,8 GB RAM cho 5.000 VU. Báo cáo có "bị bỏ (thiếu VU)" lớn hơn 0 thì lần đo đó không hợp lệ.
