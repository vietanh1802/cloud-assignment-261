# Mini-project: Elastic Course Registration

An elastic course registration web app on AWS. Students sign in, browse the course catalog, register, and drop courses; Academic Affairs opens/closes registration rounds, monitors load, adjusts class capacities, and handles failed requests. The **Demo Lab** page runs three designs (Stages 1, 2, and 3) side by side to show why the main design relies on a queue. Terminology: [GLOSSARY.md](GLOSSARY.md).

## Three problems, three stages

When a registration round opens, thousands of students click within seconds (a burst). Making the app elastic requires solving three problems:

| Problem | Stage where it surfaces | Solution |
|---|---|---|
| 1. Automatically scale resources with load | (solved by all three stages) | Serverless: API Gateway, Lambda, DynamoDB, SQS |
| 2. Burst hits a tier that cannot scale fast enough → **Failed** | Stage 2 | Stage 3: SQS buffers requests; only N workers write to the table |
| 3. Enforce seat limits under concurrency (no **Overbooking**) | Stage 1 | Stages 2, 3: conditional transaction |

| Stage | Design | Outcome under burst | Code |
|---|---|---|---|
| Stage 1 – Naive | Lambda reads seat count and then writes—two separate operations | Overbooking | [`stage1/register.py`](app/services/stage1/register.py) |
| Stage 2 – Atomic | 2-item transaction (`enrolled < capacity`, `Registration` does not exist) written directly to a provisioned 25 WCU table | Table throttled, many Failed | [`stage2/register.py`](app/services/stage2/register.py) |
| **Stage 3 – Buffered** (main design) | Receiver writes `Request`, pushes to SQS, returns `202` (Accepted) → workers (max N = 5) execute the transaction, idempotent by `requestId` | Exact seat counts, zero Failed; trade-off is waiting for outcome (Time to result) | [`stage3/receiver.py`](app/services/stage3/receiver.py), [`stage3/worker.py`](app/services/stage3/worker.py) |

Infrastructure for each stage: [`infra/stages.py`](app/infra/stages.py). Stages 1 and 2 use separate tables and are only reachable through test routes, so demo traffic never pollutes the student and admin pages (which read Stage 3 tables).

## Architecture

```
Browser ─► CloudFront + S3 (static HTML, Alpine.js, Tailwind)
        ─► Cognito Hosted UI (sign-in, ID token)
        ─► API Gateway HTTP API (JWT authorizer)
             ├─ /courses, /register, /status, /me/*  ─► receiver ─► SQS ─► worker (N) ─► DynamoDB Stage 3
             │                                                     └─► DLQ (5 failed attempts)
             ├─ /admin/*  (group admin)               ─► Admin Lambda ─► Stage 3 tables, SQS
             ├─ /lab/*    (group admin)               ─► Demo Lab ─► 20 virtual-student Lambdas ─► /test/<stage>/register
             └─ /test/<stage>/register (x-test-key)   ─► Stage 1 / Stage 2 / Stage 3
CloudWatch dashboard project-261: Lambda concurrency, queue depth, DynamoDB throttles, errors
```

| Stage 1 | Stage 2 | Stage 3 |
|---|---|---|
| ![Stage 1](app/web/img/stage1.png) | ![Stage 2](app/web/img/stage2.png) | ![Stage 3](app/web/img/stage3.png) |

```
mini-project-code/
  app/
    infra/      CDK app (Python): ProjectWeb, ProjectAuth, ProjectStage1/2/3, ProjectLab, ProjectApi,
                ProjectWebFiles, ProjectDashboard. Routes and Lambdas declared in one place: infra/routes.py
    services/   Lambda code: common/, stage1/, stage2/, stage3/, lab/
    web/        student pages (index, my), admin pages (admin-*), Demo Lab (lab.html)
    local/      local server: runs the exact same handlers against mocked DynamoDB and SQS (moto)
    tests/      api/ (pytest against BASE_URL), e2e/ (Playwright)
  tools/loadtest/   k6, seed, verify (carried over from pre-work)
```

## Setup

Requires Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 18+ (to run the CDK CLI via `npx`), and AWS CLI. Commands are written for PowerShell.

```powershell
git clone https://github.com/vietanh1802/cloud-assignment-261.git
cd cloud-assignment-261/mini-project-code
uv venv -p 3.12 .venv; .venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
python -m playwright install chromium
```

## Run locally (no AWS required)

```powershell
python app/local/server.py           # API http://127.0.0.1:8000, web http://127.0.0.1:8001
```

Locally there is no Cognito: the mock sign-in page lets you enter any student ID or pick a demo account (`admin` has admin privileges). Data lives in memory and is cleared when the server stops.

## Deploy

Make sure the AWS CLI is signed in (`aws sts get-caller-identity`) in region `us-east-1`. The account needs a Lambda concurrency limit of at least 100 (the virtual-student Lambda reserves concurrency 20).

```powershell
cd app/infra
npx -y aws-cdk@2 bootstrap aws://<account>/us-east-1      # first time on this account
npx -y aws-cdk@2 deploy --all --require-approval never     # ~15 minutes
```

Key stack outputs:

| Stack | Output | Purpose |
|---|---|---|
| ProjectWeb | `WebUrl` | Web app URL (CloudFront) |
| ProjectApi | `ApiUrl` | API URL, `BASE_URL` for tests |
| ProjectAuth | `ClientId`, `TestKeyCommand` | Testing on AWS; command to print the test key |
| ProjectDashboard | `DashboardUrl` | CloudWatch dashboard |

The initial deployment automatically seeds 20 classes C01–C20 × 50 seats across all three stages (by invoking Lambda `project-lab-reset`), so opening `WebUrl` lets you register right away; the registration round is open by default. Context parameters: `-c n=10` (Stage 3 worker count), `-c wcu=50 -c rcu=50` (Stage 1/2 tables).

## Demo accounts and sign-in

Cognito self-signup is disabled. Deployment creates 4 pre-configured accounts (defined in [`infra/auth.py`](app/infra/auth.py)). Opening `WebUrl` redirects to the Cognito Hosted UI, and after signing in returns to the course catalog.

| Username | Password | Role |
|---|---|---|
| `sv001`, `sv002`, `sv003` | `Demo@2026` | Student (student ID = username) |
| `admin` | `Admin@2026` | Academic Affairs (group `admin`): adds Registration Round, Monitor, Manage Courses, Failed Requests, and Demo Lab menus |

All `/admin/*` and `/lab/*` routes return `403` if the token does not belong to the `admin` group.

## Features

| Page | Routes | Code |
|---|---|---|
| Course catalog: search, filter available seats, register, live status polling | `GET /courses`, `POST /register` → `202`, `GET /status/{requestId}` | [`stage3/receiver.py`](app/services/stage3/receiver.py) |
| My courses, drop (synchronous transaction) | `GET /me/registrations`, `DELETE /me/registrations/{courseId}` | [`stage3/me.py`](app/services/stage3/me.py) |
| Registration round: open/close, receiver caches flag for 5 seconds | `GET·PUT /admin/round` | [`common/round.py`](app/services/common/round.py) |
| Monitor: per-class fill rate, queue depth, estimated wait time, Registered/Rejected/Failed/Overbooking | `GET /admin/monitor` | [`stage3/admin_monitor.py`](app/services/stage3/admin_monitor.py) |
| Manage courses: edit capacity, add course, student roster, CSV export | `GET·POST·PATCH /admin/courses`, `GET /admin/courses/{id}/students` | [`stage3/admin_courses.py`](app/services/stage3/admin_courses.py) |
| Failed requests: messages in DLQ, Redrive | `GET /admin/failed`, `POST /admin/failed/redrive` | [`stage3/admin_failed.py`](app/services/stage3/admin_failed.py) |
| Demo Lab | `/lab/state`, `/lab/reset`, `/lab/compare`, `/lab/simulate` | [`services/lab/`](app/services/lab/) |

Seat counts and Overbooking are always computed from actual `Registration` records rather than trusting the `enrolled` counter. Closing a round takes effect within at most 5 seconds; test routes do not check the round flag.

## Demo Lab

Sign in as `admin` → open the **Demo Lab** menu.

1. Pick Stage 1, 2, or 3: displays the architecture diagram (with bottlenecks highlighted in red) and live metrics for that stage.
2. Click **Reset to 20 classes × 50 seats**. Reset runs asynchronously (Lambda `project-lab-reset`) because clearing thousands of records from a 25 WCU table after a 5,000-student burst exceeds the 30-second HTTP API timeout. The page shows "Resetting…" and disables the button until finished.
3. Enter the number of virtual students (up to 5,000) and click **Simulate round opening**: 20 `project-lab-student` Lambdas (reserved concurrency 20) send requests to `POST /test/<stage>/register` through the HTTP API over 10 seconds, with roughly 10% double-clicking. Virtual students target C01–C20 (~100 students per 50-seat class; at 2,000+ students all 20 classes are covered).
4. Inspect the results: records / capacity per class, Registered, Rejected, Failed, Overbooking, and queue depth (Stage 3). A **Stage comparison** table appears at the bottom of the page.

Stages 1 and 2 do not persist per-request outcomes, so their Rejected/Failed counts come from the HTTP responses received by the virtual students (stored in the `lab-<stage>` record in the Config table). The simulator is for live demonstration only; report measurements come from k6.

## Running bursts with k6

k6 hits the test route `/test/<stage>/register` (accepts `studentId` in the body, requires no sign-in, authenticated with the `x-test-key` header). Parameters: [`tools/loadtest/README.md`](tools/loadtest/README.md). Example of 5,000 students hitting Stage 3 with k6 in Docker:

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

`verify.py` prints Registered, Overbooking, and duplicate counts (by scanning actual records). Switch stages using `test/stage1` or `test/stage2` and `--stack ProjectStage1|2`. If k6 is installed locally, replace `docker run ... grafana/k6` with `k6`. Stage 3 needs around 1.8 GB of RAM for 5,000 VUs.

## Tests

A single test suite runs both locally and against a live deployment: `tests/api` exercises the HTTP API, and `tests/e2e` drives a browser (Playwright) via `data-testid` attributes.

```powershell
pytest app/tests                     # local: starts the server (moto) automatically, ~5 minutes
```

Against AWS (after deployment; signs in with demo accounts, requires `CLIENT_ID` and the test key):

```powershell
$o = aws cloudformation describe-stacks --query "Stacks[].Outputs[]" --output json | ConvertFrom-Json
$get = { param($k) ($o | Where-Object OutputKey -eq $k).OutputValue }
$env:BASE_URL = (& $get ApiUrl).TrimEnd('/'); $env:WEB_URL = & $get WebUrl; $env:CLIENT_ID = & $get ClientId
$env:TEST_KEY = Invoke-Expression (& $get TestKeyCommand)
pytest app/tests
```

Only 3 demo students exist on AWS, so the tests clear registrations for `sv001`–`sv003` before each run. The Demo Lab test resets stage data on the target deployment—do not run it during a live demo.

## Tear down resources

```powershell
cd app/infra
npx -y aws-cdk@2 destroy --all --force
```

All DynamoDB tables, S3 buckets (auto-emptied), user pool, secrets, and `project-*` Lambda log groups are configured with `RemovalPolicy.DESTROY`, leaving no stray tables or buckets. Only log groups automatically created by CDK custom-resource Lambdas (prefixed with `/aws/lambda/Project`) remain and can be deleted manually if desired. Keep the `CDKToolkit` stack created by `cdk bootstrap` (shared across other CDK apps).
