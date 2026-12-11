# CO3141 Cloud Computing - Semester 261

Group repository for the **Mini-Project** and **Seminar** of **CO3141 Cloud Computing** (Ho Chi Minh City University of Technology - HCMUT, Semester 261, Class `CC01`, Instructor: **Thoai Nam**). Both components run on **Amazon Web Services (AWS)**.

| Member | Student ID | GitHub |
|---|---|---|
| Vũ Đức Việt Anh | `2352074` | [@vietanh1802](https://github.com/vietanh1802) |
| Trần Đăng Khoa | `2352590` | [@Tehma123](https://github.com/Tehma123) |
| Nguyễn Hoài Nam | `2352776` | [@R1kk4-213](https://github.com/R1kk4-213) |

> **Status:** Complete and reproducible with a single command (`cdk deploy --all`). Full setup, local run, Demo Lab, load testing, and automated test instructions are in [mini-project-code/README.md](mini-project-code/README.md). Reports, slide decks, and presentation videos are submitted on the course LMS.

---

## 1. Mini-Project: Designing an Elastic Course Registration System on AWS

When a course registration round opens, thousands of students click *Register* within a few seconds, while traffic stays near zero for the rest of the semester. We built and benchmarked the same registration backend across **three progressive stages** inside one AWS web application (Student Portal, Admin Monitor, and Live Demo Lab) to answer a core architectural question:

> **Is cloud elasticity alone enough to ensure both availability (Never Crash) and correctness (Never Overbook) under a sudden burst?**

### End-to-End AWS Architecture (Stage 3)

![End-to-End AWS Architecture](mini-project-code/docs/img/end-to-end-aws-architecture.png)

- **Frontend & Auth:** Static MyBK-inspired web app hosted on **Amazon S3 + CloudFront**, authenticated by **Amazon Cognito** (`student` and `admin` roles).
- **Async Registration Pipeline:** **API Gateway** -> **Receiver Lambda** (`202 Accepted` in `< 1 s`) -> **Amazon SQS** (with **DLQ** after 5 failed attempts) -> **Bounded Workers (`N = 5`)** -> **Amazon DynamoDB** (`TransactWriteItems`).
- **Observability & IaC:** Live **Status Lambda** polling, **CloudWatch** dashboard (`project-261`), and **9 AWS CDK (Python) stacks** deploying all three stages side by side in isolation.

### Web Application Preview (Student Portal)

![MyBK-Style Student Portal](mini-project-code/docs/img/app-student.png)

### Iterative Stages & Measured AWS Results (k6 Benchmarks)

Measured across 17 controlled runs on AWS `us-east-1` (20 classes x 50 seats = 1,000 seats; 1k / 5k / 10k concurrent students in 10 seconds; DynamoDB provisioned at 25 WCU):

| Stage | Core Design | Overbooking (1k / 5k / 10k) | HTTP 5xx (5k / 10k) | p95 Result (5k) | Cost / 10k (5k) |
|---|---|---:|---:|---:|---:|
| **Stage 1 - Naive** | Read seat count, then write in a separate call | **25 / 632 / 6,662** | 0% / 0.29% | ~1 s | $0.014 |
| **Stage 2 - Atomic** | Single DynamoDB `TransactWriteItems` call | **0 / 0 / 0** | **4.45% / 61.6%** | 966 ms | $0.026 |
| **Stage 3 - Buffered (`N = 5`)** | SQS queue buffer + bounded workers + atomic writes + DLQ | **0 / 0 / 0** | **0% / <=0.01%** | 103 s | $0.247 |

**Key findings:**
- **Only Stage 3 passes both rules:** Atomic conditional writes eliminate overbooking (`0` across all runs), while SQS load leveling eliminates cascading HTTP 5xx collapses (`61.6%` -> `<=0.01%`).
- **Worker concurrency must match DB capacity:** At 5k users against 25 WCU, median wait was `65 s` (`N = 2`), dropped to **`24 s` (`N = 5`, optimal)**, and rose back to `49 s` (`N = 10`, due to `1,744` vs. `478` DB throttles).
- **Trade-off:** Stage 3 trades synchronous confirmation for async wait time and ~10x API cost (`$0.247` per 10k registrations, 61% from browser `/status` polling). Switching DynamoDB to On-Demand halves Stage 3 p95 wait (`103 s` -> `53 s`).

### Quick Start

```powershell
# 1. Install dependencies
cd mini-project-code
uv venv -p 3.12 .venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt

# 2. Run locally without AWS (moto mocks DynamoDB & SQS)
python app/local/server.py
# API: http://127.0.0.1:8000 | Web: http://127.0.0.1:8001

# 3. Run all 78 automated API & Playwright tests
pytest app/tests

# 4. Deploy all 9 stacks to AWS (and tear down afterwards)
cd app/infra
npx -y aws-cdk@2 deploy --all --require-approval never
npx -y aws-cdk@2 destroy --all --force
```

See [mini-project-code/README.md](mini-project-code/README.md) for full instructions, demo accounts, and load-testing commands.

---

## 2. Seminar: Observability on AWS (CloudWatch, X-Ray & OpenTelemetry)

**Central question:** When a distributed cloud application degrades or fails, how can operators detect user impact immediately, pinpoint the root cause across services, control telemetry costs, and avoid vendor lock-in?

- **Core pillars & standards:** Metrics, Logs, and Traces correlated via `trace_id` and timestamps; SLI/SLO/SLA and burn-rate alerting; vendor-neutral instrumentation with **OpenTelemetry** & **ADOT**.
- **Live Incident Demo:** Built on the official AWS sample microservices application **PetAdoptions** ([aws-samples/one-observability-demo](https://github.com/aws-samples/one-observability-demo), rev. `0ec6e5f`), where the team configured a 99% availability SLO + burn-rate alarm in CloudWatch Application Signals, injected a payment fault via SSM Parameter Store (`/petstore/errormode1`), isolated the root cause across Application Signals metrics, X-Ray traces, CloudWatch Logs Insights, and AWS CloudTrail, and verified live SLI recovery after rollback.

---

## Repository Structure

```text
mini-project-code/
├── app/
│   ├── infra/       # 9 AWS CDK stacks (Python) + central routes.py
│   ├── services/    # Lambda handlers (Stages 1-3, Demo Lab, common)
│   ├── web/         # MyBK-style static SPA (Student Portal, Admin Monitor, Demo Lab)
│   ├── local/       # Local moto server for offline development & testing
│   └── tests/       # 78 automated pytest & Playwright E2E tests
├── tools/           # k6 load tests, table seeder, record verifier, EC2 runner
├── analysis/        # Benchmark analysis scripts and chart generators
├── docs/img/        # Architecture diagram and UI preview used in README
└── README.md        # Detailed deployment, testing, and benchmarking guide
```
