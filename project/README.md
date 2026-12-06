# Mini-project: đăng ký môn học co giãn

Web app đăng ký môn học trên AWS. Sinh viên đăng nhập, xem danh mục lớp, đăng ký và huỷ; phòng đào tạo mở/đóng đợt, theo dõi, sửa sĩ số, xử lý yêu cầu lỗi. Trang **Demo Lab** chạy ba thiết kế (Stage 1, 2, 3) cạnh nhau để thấy vì sao thiết kế chính phải dùng hàng đợi. Thuật ngữ: [GLOSSARY.md](GLOSSARY.md).

## Ba vấn đề, ba stage

Lúc mở đăng ký, hàng nghìn sinh viên bấm trong vài giây (burst). Muốn app co giãn được phải giải ba vấn đề:

| Vấn đề | Stage lộ ra | Cách giải |
|---|---|---|
| 1. Tự thêm, bớt tài nguyên theo tải | (cả ba stage đã giải) | Serverless: API Gateway, Lambda, DynamoDB, SQS |
| 2. Burst dồn vào tầng không co giãn kịp → **Failed** | Stage 2 | Stage 3: SQS giữ yêu cầu, chỉ N worker ghi vào bảng |
| 3. Chạy song song mà vẫn đúng sĩ số (không **Overbooking**) | Stage 1 | Stage 2, 3: transaction có điều kiện |

| Stage | Thiết kế | Kết quả khi burst | Code |
|---|---|---|---|
| Stage 1 – Naive | Lambda đọc số chỗ rồi ghi, hai thao tác rời | Overbooking | [`stage1/register.py`](app/services/stage1/register.py) |
| Stage 2 – Atomic | Transaction 2 thao tác (`enrolled < capacity`, Registration chưa có) ghi thẳng vào bảng provisioned 25 WCU | Bảng bị throttle, nhiều Failed | [`stage2/register.py`](app/services/stage2/register.py) |
| **Stage 3 – Buffered** (thiết kế chính) | Receiver ghi Request, đẩy vào SQS, trả `202` (Accepted) → worker (tối đa N = 5) chạy transaction, idempotent theo `requestId` | Đúng sĩ số, không Failed; đổi lại phải chờ kết quả (Time to result) | [`stage3/receiver.py`](app/services/stage3/receiver.py), [`stage3/worker.py`](app/services/stage3/worker.py) |

Hạ tầng của từng stage: [`infra/stages.py`](app/infra/stages.py). Stage 1, 2 dùng bảng riêng và chỉ đi qua route kiểm thử, nên dữ liệu demo không lẫn vào trang sinh viên và admin (đọc bảng Stage 3).

## Kiến trúc

```
Trình duyệt ─► CloudFront + S3 (HTML tĩnh, Alpine.js, Tailwind)
            ─► Cognito Hosted UI (đăng nhập, id token)
            ─► API Gateway HTTP API (JWT authorizer)
                 ├─ /courses, /register, /status, /me/*  ─► receiver ─► SQS ─► worker (N) ─► DynamoDB Stage 3
                 │                                                     └─► DLQ (lỗi 5 lần)
                 ├─ /admin/*  (group admin)               ─► Lambda admin ─► bảng Stage 3, SQS
                 ├─ /lab/*    (group admin)               ─► Demo Lab ─► 20 Lambda sinh viên ảo ─► /test/<stage>/register
                 └─ /test/<stage>/register (x-test-key)   ─► Stage 1 / Stage 2 / Stage 3
CloudWatch dashboard project-261: Lambda concurrency, độ dài hàng đợi, DynamoDB throttle, lỗi
```

| Stage 1 | Stage 2 | Stage 3 |
|---|---|---|
| ![Stage 1](app/web/img/stage1.png) | ![Stage 2](app/web/img/stage2.png) | ![Stage 3](app/web/img/stage3.png) |

```
project/
  app/
    infra/      CDK app (Python): ProjectWeb, ProjectAuth, ProjectStage1/2/3, ProjectLab, ProjectApi,
                ProjectWebFiles, ProjectDashboard. Route và Lambda khai báo một chỗ: infra/routes.py
    services/   code Lambda: common/, stage1/, stage2/, stage3/, lab/
    web/        trang sinh viên (index, my), admin (admin-*), Demo Lab (lab.html)
    local/      server ở máy: chạy chính các handler với DynamoDB, SQS giả lập (moto)
    tests/      api/ (pytest gọi BASE_URL), e2e/ (Playwright)
  tools/loadtest/   k6, seed, verify (kế thừa pre-work)
```

## Cài đặt

Cần Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 18+ (chạy CDK CLI bằng `npx`), AWS CLI. Lệnh viết cho PowerShell.

```powershell
git clone https://github.com/vietanh1802/cloud-assignment-261.git
cd cloud-assignment-261/project
uv venv -p 3.12 .venv; .venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
python -m playwright install chromium
```

## Chạy ở máy (không cần AWS)

```powershell
python app/local/server.py           # API http://127.0.0.1:8000, web http://127.0.0.1:8001
```

Ở máy không có Cognito: trang đăng nhập giả lập cho nhập MSSV bất kỳ hoặc chọn tài khoản demo (`admin` có quyền admin). Dữ liệu nằm trong bộ nhớ, tắt server là mất.

## Deploy

AWS CLI đã đăng nhập (`aws sts get-caller-identity`), region `us-east-1`. Account cần giới hạn Lambda concurrency từ 100 trở lên (Lambda sinh viên ảo đặt reserved concurrency 20).

```powershell
cd app/infra
npx -y aws-cdk@2 bootstrap aws://<account>/us-east-1      # lần đầu trên account
npx -y aws-cdk@2 deploy --all --require-approval never     # khoảng 15 phút
```

Output cần dùng:

| Stack | Output | Dùng để |
|---|---|---|
| ProjectWeb | `WebUrl` | Link web (CloudFront) |
| ProjectApi | `ApiUrl` | Link API, `BASE_URL` của test |
| ProjectAuth | `ClientId`, `TestKeyCommand` | Test trên AWS; lệnh in mã kiểm thử |
| ProjectDashboard | `DashboardUrl` | CloudWatch dashboard |

Deploy lần đầu tự seed 20 lớp C01–C20 × 50 chỗ cho cả ba stage (gọi Lambda `project-lab-reset`), mở `WebUrl` là đăng ký được ngay; đợt đăng ký mặc định đang mở. Tham số: `-c n=10` (số worker Stage 3), `-c wcu=50 -c rcu=50` (bảng Stage 1/2).

## Tài khoản demo và đăng nhập

Cognito tắt tự đăng ký. Deploy xong có sẵn 4 tài khoản (đặt trong [`infra/auth.py`](app/infra/auth.py)). Mở `WebUrl`, web chuyển sang Hosted UI của Cognito, đăng nhập xong quay về danh mục lớp.

| Tài khoản | Mật khẩu | Vai trò |
|---|---|---|
| `sv001`, `sv002`, `sv003` | `Demo@2026` | Sinh viên (MSSV = tên tài khoản) |
| `admin` | `Admin@2026` | Phòng đào tạo (group `admin`): thêm menu Đợt đăng ký, Theo dõi, Quản lý lớp, Yêu cầu lỗi, Demo Lab |

Mọi route `/admin/*`, `/lab/*` trả 403 nếu token không thuộc group `admin`.

## Chức năng

| Trang | Route | Code |
|---|---|---|
| Danh mục lớp: tìm, lọc còn chỗ, đăng ký, trạng thái, tự cập nhật | `GET /courses`, `POST /register` → `202`, `GET /status/{requestId}` | [`stage3/receiver.py`](app/services/stage3/receiver.py) |
| Môn của tôi, huỷ (transaction đồng bộ) | `GET /me/registrations`, `DELETE /me/registrations/{courseId}` | [`stage3/me.py`](app/services/stage3/me.py) |
| Đợt đăng ký: mở/đóng, receiver cache cờ 5 giây | `GET·PUT /admin/round` | [`common/round.py`](app/services/common/round.py) |
| Theo dõi: lấp đầy từng lớp, hàng đợi, thời gian ước tính, Registered/Rejected/Failed/Overbooking | `GET /admin/monitor` | [`stage3/admin_monitor.py`](app/services/stage3/admin_monitor.py) |
| Quản lý lớp: sửa sĩ số, thêm lớp, danh sách sinh viên, CSV | `GET·POST·PATCH /admin/courses`, `GET /admin/courses/{id}/students` | [`stage3/admin_courses.py`](app/services/stage3/admin_courses.py) |
| Yêu cầu lỗi: message trong DLQ, Xử lý lại | `GET /admin/failed`, `POST /admin/failed/redrive` | [`stage3/admin_failed.py`](app/services/stage3/admin_failed.py) |
| Demo Lab | `/lab/state`, `/lab/reset`, `/lab/compare`, `/lab/simulate` | [`services/lab/`](app/services/lab/) |

Số chỗ và Overbooking luôn đếm bản ghi `Registration` thật, không tin bộ đếm `enrolled`. Đóng đợt có hiệu lực chậm tối đa 5 giây; route kiểm thử không kiểm cờ đợt.

## Demo Lab

Đăng nhập `admin` → menu **Demo Lab**.

1. Chọn Stage 1, 2 hoặc 3: hiện sơ đồ (chỗ hỏng tô đỏ) và số liệu trực tiếp của stage đó.
2. Bấm **Reset to 20 classes × 50 seats**. Reset chạy nền (Lambda `project-lab-reset`), vì sau burst 5.000 bảng 25 WCU phải xoá hàng nghìn bản ghi, lâu hơn 30 giây của HTTP API. Trang hiện "Resetting…" và khoá nút tới khi xong.
3. Nhập số sinh viên ảo (tối đa 5.000), bấm **Simulate round opening**: 20 Lambda `project-lab-student` (reserved concurrency 20) gửi yêu cầu vào `POST /test/<stage>/register` qua chính HTTP API trong 10 giây, khoảng 10% bấm đúp. Sinh viên ảo dồn vào C01–C20 (khoảng 100 người mỗi lớp 50 chỗ; từ 2.000 sinh viên thì đủ 20 lớp).
4. Xem kết quả: số bản ghi / sĩ số từng lớp, Registered, Rejected, Failed, Overbooking, hàng đợi (Stage 3). Bảng **Stage comparison** ở cuối trang.

Stage 1/2 không lưu kết quả từng yêu cầu, nên Rejected/Failed của hai stage này lấy từ phản hồi HTTP mà sinh viên ảo nhận (bản ghi `lab-<stage>` trong bảng Config). Mô phỏng chỉ để trình diễn; số đo trong report lấy từ k6.

## Bắn burst bằng k6

k6 bắn vào route kiểm thử `/test/<stage>/register` (nhận `studentId` trong body, không cần đăng nhập, phải có header `x-test-key`). Tham số: [`tools/loadtest/README.md`](tools/loadtest/README.md). Ví dụ 5.000 sinh viên vào Stage 3, k6 chạy bằng Docker:

```powershell
cd tools/loadtest
$env:TEST_KEY = Invoke-Expression (aws cloudformation describe-stacks --stack-name ProjectAuth `
  --query "Stacks[0].Outputs[?OutputKey=='TestKeyCommand'].OutputValue" --output text)
$api = aws cloudformation describe-stacks --stack-name ProjectApi `
  --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text
python seed.py --stack ProjectStage3
docker run --rm -v "${PWD}:/w" -w /w grafana/k6 run -e BASE_URL="${api}test/stage3" -e TEST_KEY=$env:TEST_KEY `
  -e STUDENTS=5000 k6/register.js
python verify.py --stack ProjectStage3 --settle 120 --k6-summary k6-summary.json
```

`verify.py` in Registered, Overbooking và số đăng ký trùng (đếm bản ghi thật). Đổi stage bằng `test/stage1`, `test/stage2` và `--stack ProjectStage1|2`. Có k6 cài trên máy thì thay `docker run ... grafana/k6` bằng `k6`. Stage 3 cần khoảng 1,8 GB RAM cho 5.000 VU.

## Test

Một bộ test chạy được cả ở máy và trên link thật: `tests/api` gọi HTTP API, `tests/e2e` mở trình duyệt (Playwright) và đọc theo `data-testid`.

```powershell
pytest app/tests                     # ở máy: tự bật server (moto), khoảng 5 phút
```

Trên AWS (sau deploy; test đăng nhập bằng tài khoản demo, cần `CLIENT_ID` và mã kiểm thử):

```powershell
$o = aws cloudformation describe-stacks --query "Stacks[].Outputs[]" --output json | ConvertFrom-Json
$get = { param($k) ($o | Where-Object OutputKey -eq $k).OutputValue }
$env:BASE_URL = (& $get ApiUrl).TrimEnd('/'); $env:WEB_URL = & $get WebUrl; $env:CLIENT_ID = & $get ClientId
$env:TEST_KEY = Invoke-Expression (& $get TestKeyCommand)
pytest app/tests
```

Trên AWS chỉ có 3 sinh viên demo, test tự huỷ đăng ký của sv001–sv003 trước mỗi test. Test Demo Lab reset dữ liệu các stage của link đó, đừng chạy lúc đang trình diễn.

## Dọn tài nguyên

```powershell
cd app/infra
npx -y aws-cdk@2 destroy --all --force
```

Bảng DynamoDB, bucket S3 (tự xoá file), user pool, secret, log group của các Lambda `project-*` đều đặt `RemovalPolicy.DESTROY`, nên không còn bảng hay bucket sót lại. Chỉ còn log group do Lambda của custom resource CDK tự tạo (tên bắt đầu `/aws/lambda/Project`), xoá tay nếu muốn. Stack `CDKToolkit` do `cdk bootstrap` tạo thì giữ lại (dùng chung cho các CDK app khác).
