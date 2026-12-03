# Mini-project: đăng ký môn học co giãn

Web app đăng ký môn học trên AWS, chạy ba thiết kế (Stage 1, 2, 3) để thấy vì sao thiết kế chính phải dùng hàng đợi. Thuật ngữ: [GLOSSARY.md](GLOSSARY.md).

```
project/
  app/
    infra/      CDK app: ProjectWeb, ProjectAuth, ProjectStage1/2/3, ProjectLab, ProjectApi, ProjectWebFiles
    services/   Lambda: common/, stage1/, stage2/, stage3/, lab/
    web/        HTML tĩnh + Alpine.js + Tailwind (CDN)
    local/      server ở máy: chạy chính các handler với moto
    tests/      api/ (pytest gọi BASE_URL), e2e/ (Playwright)
  tools/loadtest/   k6, seed, verify
```

## Ba stage

| Stage | Thiết kế | Vấn đề lộ ra | Code |
|---|---|---|---|
| Stage 1 – Naive | Đọc số chỗ rồi ghi | Overbooking | [`stage1/register.py`](app/services/stage1/register.py) |
| Stage 2 – Atomic | Transaction có điều kiện, ghi thẳng vào bảng provisioned | Failed khi burst | [`stage2/register.py`](app/services/stage2/register.py) |
| Stage 3 – Buffered | Receiver → SQS → worker (tối đa N) → transaction | Phải chờ kết quả | [`stage3/`](app/services/stage3/) |

## Chạy ở máy

Cần Python 3.12 và [uv](https://docs.astral.sh/uv/).

```powershell
cd project
uv venv -p 3.12 .venv; .venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
python -m playwright install chromium
python app/local/server.py           # API http://127.0.0.1:8000, web http://127.0.0.1:8001
```

Ở máy không có Cognito: trang đăng nhập giả lập cho nhập MSSV bất kỳ hoặc chọn tài khoản demo (`admin` có quyền admin).

## Test

```powershell
cd project
pytest app/tests                     # tự bật server ở máy
```

Chạy trên link thật: lấy `ApiUrl`, `WebUrl`, `ClientId` và mã kiểm thử từ output deploy.

```powershell
$env:BASE_URL = "<ApiUrl>"; $env:WEB_URL = "<WebUrl>"; $env:CLIENT_ID = "<ClientId>"
$env:TEST_KEY = <chạy lệnh TestKeyCommand trong output của ProjectAuth>
pytest app/tests
```

## Deploy

Cần Node.js và AWS CLI đã đăng nhập, region `us-east-1`.

```powershell
cd project/app/infra
npx aws-cdk@2 synth
npx aws-cdk@2 deploy --all      # in ra WebUrl (link CloudFront), ApiUrl, ClientId, TestKeyCommand
npx aws-cdk@2 destroy --all
```

## Tài khoản demo

Cognito tắt tự đăng ký. Deploy xong có sẵn 4 tài khoản, đăng nhập ở `WebUrl` (Hosted UI):

| Tài khoản | Mật khẩu | Vai trò |
|---|---|---|
| `sv001`, `sv002`, `sv003` | `Demo@2026` | Sinh viên (MSSV = tên tài khoản) |
| `admin` | `Admin@2026` | Phòng đào tạo, group `admin` |

Mật khẩu đặt trong [`infra/auth.py`](app/infra/auth.py).

## Đợt đăng ký

Admin mở hoặc đóng đợt ở trang **Đợt đăng ký** (`GET·PUT /admin/round`, lưu trong bảng `Config` của Stage 3). Mới deploy chưa có bản ghi thì đợt coi như **đang mở**, để demo và test chạy ngay. Receiver của route sinh viên đọc cờ và cache 5 giây ([`common/round.py`](app/services/common/round.py)), nên đóng đợt có hiệu lực chậm tối đa 5 giây; đợt đóng thì `POST /register` trả `409 ROUND_CLOSED`. Worker không kiểm cờ. Route kiểm thử không kiểm cờ, để k6 và mô phỏng chạy được bất kể đợt thật đang mở hay đóng. Mọi route `/admin/*` trả 403 nếu token không thuộc group `admin`.

## Theo dõi đợt mở

Trang **Theo dõi** (`GET /admin/monitor`, tự tải lại mỗi 2 giây) hiện tỉ lệ lấp đầy từng lớp, số yêu cầu đang chờ (đọc trực tiếp hàng đợi bằng `GetQueueAttributes`), thời gian ước tính = số đang chờ ÷ tốc độ xử lý trong khoảng 10 giây gần nhất, tổng Registered / Rejected / Failed (Failed = message trong DLQ) và Overbooking. Số chỗ và Overbooking đếm bản ghi `Registration` thật, không dùng bộ đếm `enrolled` ([`common/metrics.py`](app/services/common/metrics.py)). Trang có link sang CloudWatch dashboard `project-261` (stack ProjectDashboard, output `DashboardUrl`): Lambda concurrency, độ dài hàng đợi, DynamoDB throttle, lỗi.

## Yêu cầu lỗi

Message worker xử lý thất bại 5 lần bị SQS chuyển sang DLQ `project-stage3-dlq`. Trang **Yêu cầu lỗi** (`GET /admin/failed`) liệt kê các message đó; nút **Xử lý lại** (`POST /admin/failed/redrive`) nhận từng message trong DLQ, gửi lại vào hàng đợi chính rồi xoá khỏi DLQ ([`stage3/admin_failed.py`](app/services/stage3/admin_failed.py)). Không dùng `StartMessageMoveTask` vì moto chưa hỗ trợ, cách nhận → gửi → xoá chạy giống nhau ở máy và trên AWS. Worker idempotent theo `requestId`, nên xử lý lại không tạo đăng ký trùng. Để thử, `POST /test/stage3/failed {requestId, studentId, courseId}` (cần `x-test-key`) tạo yêu cầu lỗi có chủ đích: ghi Request rồi gửi thẳng vào DLQ.

## Route kiểm thử

`POST /test/<stage>/register {requestId, studentId, courseId}` với `<stage>` là `stage1`, `stage2`, `stage3`: cho k6 và mô phỏng gửi `studentId` tuỳ ý mà không cần đăng nhập. Phải có header `x-test-key` đúng mã bí mật (sinh khi deploy, lưu trong Secrets Manager; lệnh lấy mã là output `TestKeyCommand` của ProjectAuth). Kèm `GET /test/<stage>/courses` và `GET /test/stage3/status/{requestId}`. Stage 3 dùng cùng hàm `accept()` với route sinh viên.

## Demo Lab

Trang **Demo Lab** (chỉ admin, stack `ProjectLab`, code [`services/lab/`](app/services/lab/)): chọn Stage 1/2/3 để xem sơ đồ kiến trúc và số liệu trực tiếp của stage đó, reset một stage, và bảng so sánh ba stage.

- `GET /lab/state?stage=stage1|stage2|stage3`: số bản ghi đăng ký / sĩ số từng lớp, Registered, Rejected, Failed, Overbooking, độ dài hàng đợi (Stage 3). Registered và Overbooking đếm bản ghi `Registration` thật, không tin bộ đếm `enrolled`. Stage 3: Rejected đếm `Request` full/duplicate, Failed là số message trong DLQ. Bảng của Stage 1/2 không lưu kết quả từng yêu cầu, nên Rejected/Failed của hai stage này lấy từ kết quả mô phỏng (bản ghi `lab-<stage>` trong bảng `Config`).
- `POST /lab/reset {stage}`: về 20 lớp × 50 chỗ, xoá đăng ký, request và kết quả mô phỏng của stage đó (Stage 3 xoá luôn lớp admin thêm và message trong hàng đợi). Không đụng đợt đăng ký.
- `GET /lab/compare`: số liệu của cả ba stage.
- `POST /lab/simulate {stage, students}` (nút **Mô phỏng mở đăng ký**, tối đa 5.000 sinh viên ảo): khởi chạy 20 Lambda `project-lab-student` (reserved concurrency 20, [`lab/student.py`](app/services/lab/student.py)). Mỗi Lambda gửi phần của mình vào `POST /test/<stage>/register` qua chính HTTP API trong 10 giây, mỗi giây một đợt, khoảng 10% bấm đúp (cùng `requestId` gửi 2 lần). Sinh viên ảo dồn vào C01–C20 (khoảng 100 người mỗi lớp 50 chỗ, đủ 20 lớp khi từ 2.000 sinh viên). Route trả về ngay, số liệu tăng dần trên trang. Bấm Reset trước mỗi lần để so sánh từ đầu.

Stage 1 và Stage 2 có bảng riêng, chỉ đi qua route kiểm thử, nên dữ liệu demo không hiện ở trang sinh viên và các trang admin (đọc bảng Stage 3).
