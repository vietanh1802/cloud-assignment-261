# Mini-project: đăng ký môn học co giãn

Web app đăng ký môn học trên AWS, chạy ba thiết kế (Stage 1, 2, 3) để thấy vì sao thiết kế chính phải dùng hàng đợi. Thuật ngữ: [GLOSSARY.md](GLOSSARY.md).

```
project/
  app/
    infra/      CDK app: ProjectStage1/2/3, ProjectWeb, ProjectApi, ProjectWebFiles
    services/   Lambda: common/, stage1/, stage2/, stage3/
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

## Test

```powershell
cd project
pytest app/tests                     # tự bật server ở máy
$env:BASE_URL = "<ApiUrl>"; $env:WEB_URL = "<WebUrl>"; pytest app/tests   # chạy trên link thật
```

## Deploy

Cần Node.js và AWS CLI đã đăng nhập, region `us-east-1`.

```powershell
cd project/app/infra
npx aws-cdk@2 synth
npx aws-cdk@2 deploy --all      # in ra ApiUrl (ProjectApi) và WebUrl (ProjectWeb, link CloudFront)
npx aws-cdk@2 destroy --all
```
